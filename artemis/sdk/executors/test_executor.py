# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Test Executor for ARTEMIS Test Automation Pipeline.

Executes test specifications via ARTEMIS MCP or direct device control.
"""

import asyncio
import uuid
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import importlib.util

# Import types directly from file to avoid upstream artemis package conflict
sdk_types_path = Path(__file__).parent.parent / "types" / "__init__.py"
spec = importlib.util.spec_from_file_location("types", sdk_types_path)
types_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(types_module)

ActionType = types_module.ActionType
AssertionType = types_module.AssertionType
LocatorStrategy = types_module.LocatorStrategy
DevicePlatform = types_module.DevicePlatform
ExecutionStatus = types_module.ExecutionStatus
ElementLocator = types_module.ElementLocator
ActionParams = types_module.ActionParams
Assertion = types_module.Assertion
TestStep = types_module.TestStep
DeviceConfig = types_module.DeviceConfig
ExecutionConfig = types_module.ExecutionConfig
TestSpec = types_module.TestSpec
TestExecutionResult = types_module.TestExecutionResult
StepResult = types_module.StepResult
DashboardConfig = types_module.DashboardConfig


class TestExecutor:
    """Executes test specifications."""

    def __init__(
        self,
        test_spec: TestSpec,
        output_dir: Optional[Path] = None,
        device_serial: Optional[str] = None,
    ):
        self.test_spec = test_spec
        self.output_dir = output_dir or Path("test_results") / test_spec.id
        self.device_serial = device_serial or test_spec.device_config.device_serial
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Execution state
        self.step_results: List[StepResult] = []
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self._driver = None
        self._page = None
        self._context = None
        self._browser = None

    async def execute(self) -> TestExecutionResult:
        """Execute the test specification."""
        self.started_at = datetime.now()
        start_time = time.time()

        try:
            # Initialize driver based on platform
            await self._initialize_driver()

            # Execute each step
            for i, step in enumerate(self.test_spec.steps):
                step_result = await self._execute_step(step, i)
                self.step_results.append(step_result)

                # Check if we should continue on failure
                if step_result.status == ExecutionStatus.FAILED:
                    if not self.test_spec.execution_config.continue_on_failure and not step.continue_on_failure:
                        break

            # Calculate overall result
            self.completed_at = datetime.now()
            duration_ms = (time.time() - start_time) * 1000

            return self._create_result(duration_ms)

        except Exception as e:
            self.completed_at = datetime.now()
            duration_ms = (time.time() - start_time) * 1000
            return self._create_result(duration_ms, error=str(e))

        finally:
            await self._cleanup_driver()

    async def _initialize_driver(self):
        """Initialize the appropriate driver based on platform."""
        platform = self.test_spec.device_config.platform

        if platform == DevicePlatform.ANDROID:
            await self._init_appium_driver()
        elif platform == DevicePlatform.WEB:
            await self._init_playwright_driver()
        elif platform == DevicePlatform.IOS:
            # iOS would use Appium with XCUITest
            await self._init_appium_driver()
        else:
            raise ValueError(f"Unsupported platform: {platform}")

    async def _init_appium_driver(self):
        """Initialize Appium driver for Android/iOS."""
        try:
            from appium import webdriver
            from appium.options.android import UiAutomator2Options
            from appium.options.ios import XCUITestOptions

            if self.test_spec.device_config.platform == DevicePlatform.ANDROID:
                options = UiAutomator2Options()
            else:
                options = XCUITestOptions()

            options.platform_name = self.test_spec.device_config.platform.value
            options.device_name = self.test_spec.device_config.device_name

            if self.device_serial:
                options.udid = self.device_serial

            if self.test_spec.device_config.app_package:
                options.app_package = self.test_spec.device_config.app_package

            if self.test_spec.device_config.app_activity:
                options.app_activity = self.test_spec.device_config.app_activity

            options.automation_name = "UiAutomator2" if self.test_spec.device_config.platform == DevicePlatform.ANDROID else "XCUITest"
            options.new_command_timeout = 300

            self._driver = webdriver.Remote(
                command_executor="http://localhost:4723",
                options=options,
            )

        except ImportError:
            raise RuntimeError("Appium Python client not installed. Run: pip install appium-python-client")
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Appium driver: {e}")

    async def _init_playwright_driver(self):
        """Initialize Playwright driver for web testing."""
        try:
            from playwright.async_api import async_playwright

            self._playwright = await async_playwright().start()

            browser_type = self.test_spec.device_config.browser or "chromium"
            headless = self.test_spec.device_config.headless

            browser_launcher = getattr(self._playwright, browser_type)
            self._browser = await browser_launcher.launch(headless=headless)

            self._context = await self._browser.new_context(
                viewport={
                    "width": self.test_spec.device_config.viewport_width,
                    "height": self.test_spec.device_config.viewport_height,
                },
                base_url=self.test_spec.device_config.base_url,
            )

            self._page = await self._context.new_page()

        except ImportError:
            raise RuntimeError("Playwright not installed. Run: pip install playwright && playwright install")
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Playwright driver: {e}")

    async def _execute_step(self, step: TestStep, step_index: int) -> StepResult:
        """Execute a single test step."""
        step_start = time.time()
        started_at = datetime.now()

        result = StepResult(
            step_id=step.id,
            step_description=step.description,
            action=step.action.value,
            status=ExecutionStatus.RUNNING,
            started_at=started_at.isoformat(),
        )

        try:
            # Execute action
            if self.test_spec.device_config.platform == DevicePlatform.ANDROID:
                await self._execute_mobile_action(step, result)
            elif self.test_spec.device_config.platform == DevicePlatform.WEB:
                await self._execute_web_action(step, result)
            else:
                result.status = ExecutionStatus.SKIPPED
                result.error = f"Platform {self.test_spec.device_config.platform} not implemented"

            # Execute assertions
            if result.status != ExecutionStatus.FAILED:
                await self._execute_assertions(step, result)

            if result.status == ExecutionStatus.RUNNING:
                result.status = ExecutionStatus.PASSED

        except Exception as e:
            result.status = ExecutionStatus.FAILED
            result.error = str(e)

        finally:
            completed_at = datetime.now()
            result.duration_ms = (time.time() - step_start) * 1000
            result.completed_at = completed_at.isoformat()

            # Capture screenshot if configured
            if self.test_spec.execution_config.screenshot_on_step or (
                self.test_spec.execution_config.screenshot_on_failure and result.status == ExecutionStatus.FAILED
            ):
                result.screenshot_path = await self._capture_screenshot(step_index)

        return result

    async def _execute_mobile_action(self, step: TestStep, result: StepResult):
        """Execute mobile action via Appium."""
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from appium.webdriver.common.appiumby import AppiumBy
        from selenium.common.exceptions import TimeoutException

        action = step.action
        params = step.params

        if not self._driver:
            raise RuntimeError("Driver not initialized")

        wait = WebDriverWait(self._driver, self.test_spec.execution_config.step_timeout)

        if action == ActionType.TAP:
            if params.locator:
                locator = self._get_appium_locator(params.locator)
                element = wait.until(EC.element_to_be_clickable(locator))
                element.click()
                result.output = f"Tapped element: {params.locator.value}"
            else:
                raise ValueError("No locator provided for tap action")

        elif action == ActionType.INPUT_TEXT:
            if params.locator and params.text:
                locator = self._get_appium_locator(params.locator)
                element = wait.until(EC.presence_of_element_located(locator))
                element.clear()
                element.send_keys(params.text)
                result.output = f"Input text: {params.text}"
            else:
                raise ValueError("Locator and text required for input_text")

        elif action == ActionType.CLEAR_TEXT:
            if params.locator:
                locator = self._get_appium_locator(params.locator)
                element = wait.until(EC.presence_of_element_located(locator))
                element.clear()
                result.output = "Cleared text field"

        elif action == ActionType.SWIPE:
            if params.direction:
                direction_map = {
                    "cima": "up", "up": "up",
                    "baixo": "down", "down": "down",
                    "esquerda": "left", "left": "left",
                    "direita": "right", "right": "right",
                }
                dir_en = direction_map.get(params.direction.lower(), "up")
                distance = params.distance or 500
                # Get screen size
                size = self._driver.get_window_size()
                width, height = size['width'], size['height']

                if dir_en == "up":
                    self._driver.swipe(width//2, height//2 + distance//2, width//2, height//2 - distance//2, 500)
                elif dir_en == "down":
                    self._driver.swipe(width//2, height//2 - distance//2, width//2, height//2 + distance//2, 500)
                elif dir_en == "left":
                    self._driver.swipe(width//2 + distance//2, height//2, width//2 - distance//2, height//2, 500)
                elif dir_en == "right":
                    self._driver.swipe(width//2 - distance//2, height//2, width//2 + distance//2, height//2, 500)
                result.output = f"Swiped {dir_en}"

        elif action == ActionType.SCROLL:
            if params.direction:
                direction_map = {"cima": "up", "up": "up", "baixo": "down", "down": "down"}
                dir_en = direction_map.get(params.direction.lower(), "down")
                self._driver.execute_script("mobile: scroll", {"direction": dir_en})
                result.output = f"Scrolled {dir_en}"

        elif action == ActionType.PRESS_KEY:
            if params.keycode:
                self._driver.press_keycode(params.keycode)
                result.output = f"Pressed key: {params.keycode}"

        elif action == ActionType.LAUNCH_APP:
            if params.package:
                self._driver.activate_app(params.package)
                result.output = f"Launched app: {params.package}"

        elif action == ActionType.CLOSE_APP:
            if params.package:
                self._driver.terminate_app(params.package)
                result.output = f"Closed app: {params.package}"

        elif action == ActionType.WAIT:
            duration = params.duration or 2000
            await asyncio.sleep(duration / 1000)
            result.output = f"Waited {duration}ms"

        elif action == ActionType.TAKE_SCREENSHOT:
            name = params.name or f"step_{step.order + 1}"
            self._driver.save_screenshot(f"{self.output_dir}/{name}.png")
            result.output = f"Screenshot saved: {name}.png"

        elif action == ActionType.BACK:
            self._driver.back()
            result.output = "Pressed back button"

        elif action == ActionType.HOME:
            self._driver.press_keycode(3)
            result.output = "Pressed home button"

        else:
            result.output = f"Action {action.value} executed (stub)"

    async def _execute_web_action(self, step: TestStep, result: StepResult):
        """Execute web action via Playwright."""
        action = step.action
        params = step.params

        if not self._page:
            raise RuntimeError("Playwright page not initialized")

        if action == ActionType.NAVIGATE:
            if params.url:
                await self._page.goto(params.url)
                result.output = f"Navigated to: {params.url}"
            elif params.locator and params.locator.value.startswith("http"):
                await self._page.goto(params.locator.value)
                result.output = f"Navigated to: {params.locator.value}"
            else:
                raise ValueError("URL required for navigate action")

        elif action == ActionType.TAP:
            if params.locator:
                selector = self._get_playwright_selector(params.locator)
                # Wait for navigation if click causes page change
                try:
                    async with self._page.expect_navigation(timeout=10000):
                        await self._page.click(selector)
                except Exception:
                    # If no navigation occurs (e.g., click on button that doesn't navigate), just click
                    await self._page.click(selector)
                result.output = f"Clicked element: {params.locator.value}"
            else:
                raise ValueError("Locator required for tap action")

        elif action == ActionType.INPUT_TEXT:
            if params.locator and params.text:
                selector = self._get_playwright_selector(params.locator)
                await self._page.fill(selector, params.text)
                result.output = f"Input text: {params.text}"
            else:
                raise ValueError("Locator and text required for input_text")

        elif action == ActionType.HOVER:
            if params.locator:
                selector = self._get_playwright_selector(params.locator)
                await self._page.hover(selector)
                result.output = f"Hovered element: {params.locator.value}"

        elif action == ActionType.SELECT:
            if params.locator and params.value:
                selector = self._get_playwright_selector(params.locator)
                await self._page.select_option(selector, params.value)
                result.output = f"Selected option: {params.value}"

        elif action == ActionType.CHECK:
            if params.locator:
                selector = self._get_playwright_selector(params.locator)
                await self._page.check(selector)
                result.output = f"Checked element: {params.locator.value}"

        elif action == ActionType.UNCHECK:
            if params.locator:
                selector = self._get_playwright_selector(params.locator)
                await self._page.uncheck(selector)
                result.output = f"Unchecked element: {params.locator.value}"

        elif action == ActionType.RELOAD:
            await self._page.reload()
            result.output = "Page reloaded"

        elif action == ActionType.GO_BACK:
            await self._page.go_back()
            result.output = "Navigated back"

        elif action == ActionType.GO_FORWARD:
            await self._page.go_forward()
            result.output = "Navigated forward"

        elif action == ActionType.WAIT:
            duration = params.duration or 2000
            await self._page.wait_for_timeout(duration)
            result.output = f"Waited {duration}ms"

        elif action == ActionType.TAKE_SCREENSHOT:
            name = params.name or f"step_{step.order + 1}"
            await self._page.screenshot(path=f"{self.output_dir}/{name}.png")
            result.output = f"Screenshot saved: {name}.png"

        elif action in [ActionType.HTTP_GET, ActionType.HTTP_POST, ActionType.HTTP_PUT, ActionType.HTTP_PATCH, ActionType.HTTP_DELETE]:
            method_map = {
                ActionType.HTTP_GET: "GET",
                ActionType.HTTP_POST: "POST",
                ActionType.HTTP_PUT: "PUT",
                ActionType.HTTP_PATCH: "PATCH",
                ActionType.HTTP_DELETE: "DELETE",
            }
            method = method_map.get(action, "GET")
            endpoint = params.endpoint or ""
            base_url = params.locator.value if params.locator and params.locator.value.startswith("http") else self.test_spec.device_config.base_url or "https://api.example.com"
            url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}" if endpoint else base_url

            request_kwargs = {}
            if params.headers:
                request_kwargs["headers"] = params.headers
            if params.body:
                request_kwargs["data"] = params.body
            if params.query_params:
                request_kwargs["params"] = params.query_params

            response = await self._page.request.request(method, url, **request_kwargs)
            # Store response for assertions
            self._last_response = response
            result.output = f"{method} {url} -> {response.status}"

        else:
            result.output = f"Action {action.value} executed (stub)"

    async def _execute_assertions(self, step: TestStep, result: StepResult):
        """Execute assertions for a step."""
        for assertion in step.assertions:
            try:
                await self._execute_single_assertion(assertion)
                assertion.passed = True
            except AssertionError as e:
                assertion.passed = False
                assertion.error = str(e)
                if result.status != ExecutionStatus.FAILED:
                    result.status = ExecutionStatus.FAILED
                    result.error = str(e)
            except Exception as e:
                assertion.passed = False
                assertion.error = f"Assertion error: {e}"
                if result.status != ExecutionStatus.FAILED:
                    result.status = ExecutionStatus.FAILED
                    result.error = f"Assertion error: {e}"

            result.assertions.append(assertion)

    async def _execute_single_assertion(self, assertion: Assertion):
        """Execute a single assertion."""
        if self.test_spec.device_config.platform == DevicePlatform.ANDROID:
            await self._execute_mobile_assertion(assertion)
        elif self.test_spec.device_config.platform == DevicePlatform.WEB:
            await self._execute_web_assertion(assertion)
        else:
            raise NotImplementedError(f"Assertions not implemented for platform: {self.test_spec.device_config.platform}")

    async def _execute_mobile_assertion(self, assertion: Assertion):
        """Execute mobile assertion via Appium."""
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from appium.webdriver.common.appiumby import AppiumBy
        from selenium.common.exceptions import TimeoutException

        if not self._driver or not assertion.locator:
            raise AssertionError("Driver or locator not available")

        wait = WebDriverWait(self._driver, self.test_spec.execution_config.step_timeout)
        locator = self._get_appium_locator(assertion.locator)
        expected = assertion.expected or ""

        if assertion.type == AssertionType.ELEMENT_EXISTS:
            wait.until(EC.presence_of_element_located(locator))

        elif assertion.type == AssertionType.ELEMENT_NOT_EXISTS:
            try:
                wait.until(EC.presence_of_element_located(locator))
                raise AssertionError("Element should not exist")
            except TimeoutException:
                pass  # Expected

        elif assertion.type == AssertionType.ELEMENT_VISIBLE:
            element = wait.until(EC.visibility_of_element_located(locator))
            if not element.is_displayed():
                raise AssertionError("Element is not visible")

        elif assertion.type == AssertionType.ELEMENT_TEXT_EQUALS:
            element = wait.until(EC.visibility_of_element_located(locator))
            if element.text != expected:
                raise AssertionError(f"Text mismatch: expected '{expected}', got '{element.text}'")

        elif assertion.type == AssertionType.ELEMENT_TEXT_CONTAINS:
            element = wait.until(EC.visibility_of_element_located(locator))
            if expected not in element.text:
                raise AssertionError(f"Text does not contain '{expected}': '{element.text}'")

        else:
            raise NotImplementedError(f"Assertion {assertion.type.value} not implemented for mobile")

    async def _execute_web_assertion(self, assertion: Assertion):
        """Execute web assertion via Playwright."""
        from playwright.async_api import expect

        if not self._page:
            raise AssertionError("Page not initialized")

        if assertion.type in [AssertionType.STATUS_CODE_EQUALS, AssertionType.STATUS_CODE_IN_RANGE]:
            # API assertions
            if not hasattr(self, '_last_response') or not self._last_response:
                raise AssertionError("No response available for API assertion")

            if assertion.type == AssertionType.STATUS_CODE_EQUALS:
                expected = int(assertion.expected or "200")
                if self._last_response.status != expected:
                    raise AssertionError(f"Status code mismatch: expected {expected}, got {self._last_response.status}")

            return

        # Page-level assertions don't require a locator
        page_level_assertions = [
            AssertionType.PAGE_URL_EQUALS,
            AssertionType.PAGE_URL_CONTAINS,
            AssertionType.PAGE_TITLE_EQUALS,
        ]

        if assertion.type not in page_level_assertions:
            if not assertion.locator:
                raise AssertionError("Locator required for assertion")
            selector = self._get_playwright_selector(assertion.locator)
        else:
            selector = None

        expected = assertion.expected or ""

        if assertion.type == AssertionType.ELEMENT_EXISTS:
            await expect(self._page.locator(selector)).to_be_visible()

        elif assertion.type == AssertionType.ELEMENT_NOT_EXISTS:
            await expect(self._page.locator(selector)).to_be_hidden()

        elif assertion.type == AssertionType.ELEMENT_TEXT_EQUALS:
            await expect(self._page.locator(selector)).to_have_text(expected)

        elif assertion.type == AssertionType.ELEMENT_TEXT_CONTAINS:
            await expect(self._page.locator(selector)).to_contain_text(expected)

        elif assertion.type == AssertionType.PAGE_URL_EQUALS:
            await expect(self._page).to_have_url(expected)

        elif assertion.type == AssertionType.PAGE_URL_CONTAINS:
            import re
            await expect(self._page).to_have_url(re.compile(f".*{re.escape(expected)}.*"))

        elif assertion.type == AssertionType.PAGE_TITLE_EQUALS:
            await expect(self._page).to_have_title(expected)

        else:
            raise NotImplementedError(f"Assertion {assertion.type.value} not implemented for web")

    def _get_appium_locator(self, locator: ElementLocator):
        """Convert ElementLocator to Appium locator tuple."""
        from appium.webdriver.common.appiumby import AppiumBy

        strategy_map = {
            LocatorStrategy.RESOURCE_ID: (AppiumBy.ID, locator.value),
            LocatorStrategy.TEXT: (AppiumBy.XPATH, f'//*[@text="{locator.value}"]'),
            LocatorStrategy.CONTENT_DESC: (AppiumBy.ACCESSIBILITY_ID, locator.value),
            LocatorStrategy.CLASS_NAME: (AppiumBy.CLASS_NAME, locator.value),
            LocatorStrategy.XPATH: (AppiumBy.XPATH, locator.value),
        }
        return strategy_map.get(locator.strategy, (AppiumBy.XPATH, f'//*[@text="{locator.value}"]'))

    def _get_playwright_selector(self, locator: ElementLocator) -> str:
        """Convert ElementLocator to Playwright selector."""
        strategy_map = {
            LocatorStrategy.RESOURCE_ID: f'#{locator.value}',
            LocatorStrategy.TEXT: f'text="{locator.value}"',
            LocatorStrategy.CONTENT_DESC: f'[aria-label="{locator.value}"]',
            LocatorStrategy.CLASS_NAME: f'.{locator.value}',
            LocatorStrategy.XPATH: f'xpath={locator.value}',
            LocatorStrategy.CSS_SELECTOR: locator.value,
            LocatorStrategy.TEST_ID: f'[data-testid="{locator.value}"]',
            LocatorStrategy.ROLE: f'role={locator.value}',
        }
        return strategy_map.get(locator.strategy, f'text="{locator.value}"')

    async def _capture_screenshot(self, step_index: int) -> Optional[str]:
        """Capture screenshot."""
        try:
            name = f"step_{step_index}_{int(time.time())}.png"
            path = self.output_dir / name

            if self.test_spec.device_config.platform == DevicePlatform.ANDROID and self._driver:
                self._driver.save_screenshot(str(path))
            elif self.test_spec.device_config.platform == DevicePlatform.WEB and self._page:
                await self._page.screenshot(path=str(path))

            return str(path)
        except Exception:
            return None

    async def _cleanup_driver(self):
        """Clean up driver resources."""
        try:
            if self._driver:
                self._driver.quit()
        except Exception:
            pass

        try:
            if self._context:
                await self._context.close()
        except Exception:
            pass

        try:
            if self._browser:
                await self._browser.close()
        except Exception:
            pass

        try:
            if hasattr(self, '_playwright') and self._playwright:
                await self._playwright.stop()
        except Exception:
            pass

    def _create_result(self, duration_ms: float, error: Optional[str] = None) -> TestExecutionResult:
        """Create final test execution result."""
        passed_steps = sum(1 for r in self.step_results if r.status == ExecutionStatus.PASSED)
        failed_steps = sum(1 for r in self.step_results if r.status == ExecutionStatus.FAILED)
        skipped_steps = sum(1 for r in self.step_results if r.status == ExecutionStatus.SKIPPED)
        total_steps = len(self.step_results)

        if error:
            status = ExecutionStatus.ERROR
        elif failed_steps > 0:
            status = ExecutionStatus.FAILED
        elif passed_steps == total_steps and total_steps > 0:
            status = ExecutionStatus.PASSED
        else:
            status = ExecutionStatus.SKIPPED

        success_rate = passed_steps / total_steps if total_steps > 0 else 0.0

        return TestExecutionResult(
            test_spec_id=self.test_spec.id,
            test_name=self.test_spec.name,
            status=status,
            duration_ms=duration_ms,
            total_steps=total_steps,
            passed_steps=passed_steps,
            failed_steps=failed_steps,
            skipped_steps=skipped_steps,
            success_rate=success_rate,
            step_results=self.step_results,
            error=error,
            started_at=self.started_at.isoformat() if self.started_at else None,
            completed_at=self.completed_at.isoformat() if self.completed_at else None,
            device_serial=self.device_serial,
        )


class TestExecutorSync:
    """Synchronous wrapper for TestExecutor."""

    def __init__(
        self,
        test_spec: TestSpec,
        output_dir: Optional[Path] = None,
        device_serial: Optional[str] = None,
    ):
        self.executor = TestExecutor(test_spec, output_dir, device_serial)

    def execute(self) -> TestExecutionResult:
        """Execute test synchronously."""
        return asyncio.run(self.executor.execute())