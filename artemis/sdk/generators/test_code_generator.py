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

"""Test Code Generators for ARTEMIS Test Automation Pipeline.

Generates test code for multiple frameworks:
- Appium Python
- Robot Framework
- Espresso Kotlin
- Pytest-BDD (Gherkin)
- Playwright Python
- REST Assured Java
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
import importlib.util
from pathlib import Path

# Import types directly from file to avoid upstream artemis package conflict
sdk_types_path = Path(__file__).parent.parent / "types" / "__init__.py"
spec = importlib.util.spec_from_file_location("types", sdk_types_path)
types_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(types_module)

ActionType = types_module.ActionType
AssertionType = types_module.AssertionType
LocatorStrategy = types_module.LocatorStrategy
DevicePlatform = types_module.DevicePlatform
TargetFramework = types_module.TargetFramework
ElementLocator = types_module.ElementLocator
ActionParams = types_module.ActionParams
Assertion = types_module.Assertion
TestStep = types_module.TestStep
DeviceConfig = types_module.DeviceConfig
ExecutionConfig = types_module.ExecutionConfig
TestSpec = types_module.TestSpec


class TestCodeGenerator:
    """Generates test code from TestSpec for various frameworks."""

    # Framework templates
    TEMPLATES = {
        TargetFramework.APPIUM_PYTHON: "appium_python",
        TargetFramework.ROBOT_FRAMEWORK: "robot_framework",
        TargetFramework.ESPRESSO_KOTLIN: "espresso_kotlin",
        TargetFramework.PYTEST_BDD: "pytest_bdd",
        TargetFramework.PLAYWRIGHT_PYTHON: "playwright_python",
        TargetFramework.REST_ASSURED_JAVA: "rest_assured_java",
    }

    @classmethod
    def generate(cls, test_spec: TestSpec, framework: TargetFramework) -> str:
        """Generate test code for the given framework."""
        generator_method = getattr(cls, f"_generate_{cls.TEMPLATES[framework]}", None)
        if not generator_method:
            raise ValueError(f"No generator for framework: {framework}")
        return generator_method(test_spec)

    @classmethod
    def _generate_appium_python(cls, test_spec: TestSpec) -> str:
        """Generate Appium Python test code."""
        lines = [
            '"""',
            f'Auto-generated Appium Python test: {test_spec.name}',
            f'Generated at: {datetime.now().isoformat()}',
            f'TestSpec ID: {test_spec.id}',
            '"""',
            '',
            'import time',
            'import unittest',
            'from appium import webdriver',
            'from appium.options.android import UiAutomator2Options',
            'from appium.webdriver.common.appiumby import AppiumBy',
            'from selenium.webdriver.support.ui import WebDriverWait',
            'from selenium.webdriver.support import expected_conditions as EC',
            'from selenium.common.exceptions import TimeoutException',
            '',
            '',
            f'class Test{cls._sanitize_name(test_spec.name)}(unittest.TestCase):',
            f'    """{test_spec.description}"""',
            '',
            '    @classmethod',
            '    def setUpClass(cls):',
            '        """Set up Appium driver."""',
            '        options = UiAutomator2Options()',
            f'        options.platform_name = "{test_spec.device_config.platform.value}"',
            f'        options.device_name = "{test_spec.device_config.device_name}"',
        ]

        if test_spec.device_config.device_serial:
            lines.append(f'        options.udid = "{test_spec.device_config.device_serial}"')

        if test_spec.device_config.app_package:
            lines.append(f'        options.app_package = "{test_spec.device_config.app_package}"')

        if test_spec.device_config.app_activity:
            lines.append(f'        options.app_activity = "{test_spec.device_config.app_activity}"')

        lines.extend([
            '        options.automation_name = "UiAutomator2"',
            '        options.new_command_timeout = 300',
            '',
            '        cls.driver = webdriver.Remote(',
            '            command_executor="http://localhost:4723",',
            '            options=options',
            '        )',
            '        cls.wait = WebDriverWait(cls.driver, 30)',
            '',
            '    @classmethod',
            '    def tearDownClass(cls):',
            '        """Clean up driver."""',
            '        if cls.driver:',
            '            cls.driver.quit()',
            '',
        ])

        # Generate test method
        lines.append(f'    def test_{cls._sanitize_name(test_spec.name).lower()}(self):')
        lines.append(f'        """{test_spec.description}"""')

        for step in test_spec.steps:
            lines.extend(cls._generate_appium_step(step))

        lines.extend([
            '',
            '',
            'if __name__ == "__main__":',
            '    unittest.main()',
        ])

        return '\n'.join(lines)

    @classmethod
    def _generate_appium_step(cls, step: TestStep) -> List[str]:
        """Generate Appium code for a single step."""
        lines = []
        indent = '        '

        # Comment with step description
        lines.append(f'{indent}# Step {step.order + 1}: {step.description}')

        action = step.action
        params = step.params

        if action == ActionType.TAP:
            if params.locator:
                locator_code = cls._get_appium_locator(params.locator)
                lines.append(f'{indent}element = self.wait.until(EC.element_to_be_clickable(({locator_code})))')
                lines.append(f'{indent}element.click()')
            else:
                lines.append(f'{indent}# TODO: Add locator for tap action')

        elif action == ActionType.INPUT_TEXT:
            if params.locator and params.text:
                locator_code = cls._get_appium_locator(params.locator)
                lines.append(f'{indent}element = self.wait.until(EC.presence_of_element_located(({locator_code})))')
                lines.append(f'{indent}element.clear()')
                lines.append(f'{indent}element.send_keys("{cls._escape_string(params.text)}")')

        elif action == ActionType.CLEAR_TEXT:
            if params.locator:
                locator_code = cls._get_appium_locator(params.locator)
                lines.append(f'{indent}element = self.wait.until(EC.presence_of_element_located(({locator_code})))')
                lines.append(f'{indent}element.clear()')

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
                lines.append(f'{indent}# Swipe {dir_en}')
                lines.append(f'{indent}self.driver.swipe(500, 1000, 500, {1000 - distance if dir_en == "up" else 1000 + distance}, 500)')

        elif action == ActionType.SCROLL:
            if params.direction:
                direction_map = {
                    "cima": "up", "up": "up",
                    "baixo": "down", "down": "down",
                }
                dir_en = direction_map.get(params.direction.lower(), "down")
                lines.append(f'{indent}# Scroll {dir_en}')
                lines.append(f'{indent}self.driver.execute_script("mobile: scroll", {{"direction": "{dir_en}"}})')

        elif action == ActionType.PRESS_KEY:
            if params.keycode:
                lines.append(f'{indent}self.driver.press_keycode({params.keycode})')

        elif action == ActionType.LAUNCH_APP:
            if params.package:
                lines.append(f'{indent}self.driver.activate_app("{params.package}")')

        elif action == ActionType.CLOSE_APP:
            if params.package:
                lines.append(f'{indent}self.driver.terminate_app("{params.package}")')

        elif action == ActionType.WAIT:
            duration = params.duration or 2000
            lines.append(f'{indent}time.sleep({duration / 1000})')

        elif action == ActionType.TAKE_SCREENSHOT:
            name = params.name or f"step_{step.order + 1}"
            lines.append(f'{indent}self.driver.save_screenshot("{name}.png")')

        elif action == ActionType.BACK:
            lines.append(f'{indent}self.driver.back()')

        elif action == ActionType.HOME:
            lines.append(f'{indent}self.driver.press_keycode(3)  # KEYCODE_HOME')

        elif action == ActionType.ASSERT:
            for assertion in step.assertions:
                lines.extend(cls._generate_appium_assertion(assertion, indent))

        # Small delay between steps
        lines.append(f'{indent}time.sleep(0.5)')
        lines.append('')

        return lines

    @classmethod
    def _get_appium_locator(cls, locator: ElementLocator) -> str:
        """Convert ElementLocator to Appium locator tuple."""
        strategy_map = {
            LocatorStrategy.RESOURCE_ID: f'AppiumBy.ID, "{locator.value}"',
            LocatorStrategy.TEXT: f'AppiumBy.XPATH, \'//*[@text="{cls._escape_string(locator.value)}"]\'',
            LocatorStrategy.CONTENT_DESC: f'AppiumBy.ACCESSIBILITY_ID, "{locator.value}"',
            LocatorStrategy.CLASS_NAME: f'AppiumBy.CLASS_NAME, "{locator.value}"',
            LocatorStrategy.XPATH: f'AppiumBy.XPATH, "{cls._escape_string(locator.value)}"',
            LocatorStrategy.COORDINATES: f'# Coordinates: {locator.value}',
        }
        return strategy_map.get(locator.strategy, f'AppiumBy.XPATH, \'//*[@text="{cls._escape_string(locator.value)}"]\'')

    @classmethod
    def _generate_appium_assertion(cls, assertion: Assertion, indent: str) -> List[str]:
        """Generate Appium assertion code."""
        lines = []

        if not assertion.locator:
            lines.append(f'{indent}# TODO: Add locator for assertion')
            return lines

        locator_code = cls._get_appium_locator(assertion.locator)
        expected = assertion.expected or ""

        if assertion.type == AssertionType.ELEMENT_EXISTS:
            lines.append(f'{indent}element = self.wait.until(EC.presence_of_element_located(({locator_code})))')
            lines.append(f'{indent}self.assertIsNotNone(element, "Element should exist")')

        elif assertion.type == AssertionType.ELEMENT_NOT_EXISTS:
            lines.append(f'{indent}try:')
            lines.append(f'{indent}    self.wait.until(EC.presence_of_element_located(({locator_code})))')
            lines.append(f'{indent}    self.fail("Element should not exist")')
            lines.append(f'{indent}except TimeoutException:')
            lines.append(f'{indent}    pass  # Expected')

        elif assertion.type == AssertionType.ELEMENT_VISIBLE:
            lines.append(f'{indent}element = self.wait.until(EC.visibility_of_element_located(({locator_code})))')
            lines.append(f'{indent}self.assertTrue(element.is_displayed(), "Element should be visible")')

        elif assertion.type == AssertionType.ELEMENT_TEXT_EQUALS:
            lines.append(f'{indent}element = self.wait.until(EC.visibility_of_element_located(({locator_code})))')
            lines.append(f'{indent}self.assertEqual(element.text, "{cls._escape_string(expected)}")')

        elif assertion.type == AssertionType.ELEMENT_TEXT_CONTAINS:
            lines.append(f'{indent}element = self.wait.until(EC.visibility_of_element_located(({locator_code})))')
            lines.append(f'{indent}self.assertIn("{cls._escape_string(expected)}", element.text)')

        else:
            lines.append(f'{indent}# TODO: Implement assertion {assertion.type.value}')

        return lines

    @classmethod
    def _generate_robot_framework(cls, test_spec: TestSpec) -> str:
        """Generate Robot Framework test code."""
        lines = [
            '*** Settings ***',
            f'Documentation    {test_spec.description}',
            f'...    TestSpec ID: {test_spec.id}',
            f'...    Generated at: {datetime.now().isoformat()}',
            '',
            'Library    AppiumLibrary',
            'Library    Collections',
            'Library    String',
            '',
            '*** Variables ***',
            f'${{PLATFORM}}    {test_spec.device_config.platform.value}',
            f'${{DEVICE_NAME}}    {test_spec.device_config.device_name}',
        ]

        if test_spec.device_config.device_serial:
            lines.append(f'${{UDID}}    {test_spec.device_config.device_serial}')

        if test_spec.device_config.app_package:
            lines.append(f'${{APP_PACKAGE}}    {test_spec.device_config.app_package}')

        if test_spec.device_config.app_activity:
            lines.append(f'${{APP_ACTIVITY}}    {test_spec.device_config.app_activity}')

        lines.extend([
            '',
            '*** Test Cases ***',
            f'{cls._sanitize_name(test_spec.name)}',
            f'    [Documentation]    {test_spec.description}',
            '    [Tags]    artemis    generated',
        ])

        # Setup
        lines.append('    Open Application    http://localhost:4723/wd/hub')
        lines.append('    ...    platformName=${PLATFORM}')
        lines.append('    ...    deviceName=${DEVICE_NAME}')
        lines.append('    ...    automationName=UiAutomator2')
        if test_spec.device_config.device_serial:
            lines.append('    ...    udid=${UDID}')
        if test_spec.device_config.app_package:
            lines.append('    ...    appPackage=${APP_PACKAGE}')
        if test_spec.device_config.app_activity:
            lines.append('    ...    appActivity=${APP_ACTIVITY}')

        # Steps
        for step in test_spec.steps:
            lines.append(f'    # Step {step.order + 1}: {step.description}')
            lines.extend(cls._generate_robot_step(step))

        # Teardown
        lines.append('    Close Application')
        lines.append('')

        return '\n'.join(lines)

    @classmethod
    def _generate_robot_step(cls, step: TestStep) -> List[str]:
        """Generate Robot Framework step."""
        lines = []
        action = step.action
        params = step.params

        if action == ActionType.TAP:
            if params.locator:
                locator = cls._get_robot_locator(params.locator)
                lines.append(f'    Wait Until Element Is Visible    {locator}')
                lines.append(f'    Click Element    {locator}')

        elif action == ActionType.INPUT_TEXT:
            if params.locator and params.text:
                locator = cls._get_robot_locator(params.locator)
                lines.append(f'    Wait Until Element Is Visible    {locator}')
                lines.append(f'    Clear Element Text    {locator}')
                lines.append(f'    Input Text    {locator}    {params.text}')

        elif action == ActionType.PRESS_KEY:
            if params.keycode:
                lines.append(f'    Press Keycode    {params.keycode}')

        elif action == ActionType.WAIT:
            duration = params.duration or 2000
            lines.append(f'    Sleep    {duration / 1000}s')

        elif action == ActionType.TAKE_SCREENSHOT:
            name = params.name or f"step_{step.order + 1}"
            lines.append(f'    Capture Page Screenshot    {name}.png')

        elif action == ActionType.ASSERT:
            for assertion in step.assertions:
                lines.extend(cls._generate_robot_assertion(assertion))

        lines.append('')
        return lines

    @classmethod
    def _get_robot_locator(cls, locator: ElementLocator) -> str:
        """Convert ElementLocator to Robot Framework locator."""
        strategy_map = {
            LocatorStrategy.RESOURCE_ID: f'id={locator.value}',
            LocatorStrategy.TEXT: f'xpath=//*[@text="{cls._escape_string(locator.value)}"]',
            LocatorStrategy.CONTENT_DESC: f'accessibility_id={locator.value}',
            LocatorStrategy.CLASS_NAME: f'class={locator.value}',
            LocatorStrategy.XPATH: f'xpath={cls._escape_string(locator.value)}',
        }
        return strategy_map.get(locator.strategy, f'xpath=//*[@text="{cls._escape_string(locator.value)}"]')

    @classmethod
    def _generate_robot_assertion(cls, assertion: Assertion) -> List[str]:
        """Generate Robot Framework assertion."""
        lines = []

        if not assertion.locator:
            lines.append('    # TODO: Add locator for assertion')
            return lines

        locator = cls._get_robot_locator(assertion.locator)
        expected = assertion.expected or ""

        if assertion.type == AssertionType.ELEMENT_EXISTS:
            lines.append(f'    Element Should Be Visible    {locator}')

        elif assertion.type == AssertionType.ELEMENT_NOT_EXISTS:
            lines.append(f'    Element Should Not Be Visible    {locator}')

        elif assertion.type == AssertionType.ELEMENT_TEXT_EQUALS:
            lines.append(f'    Element Text Should Be    {locator}    {expected}')

        elif assertion.type == AssertionType.ELEMENT_TEXT_CONTAINS:
            lines.append(f'    Element Text Should Contain    {locator}    {expected}')

        else:
            lines.append(f'    # TODO: Implement assertion {assertion.type.value}')

        return lines

    @classmethod
    def _generate_espresso_kotlin(cls, test_spec: TestSpec) -> str:
        """Generate Espresso Kotlin test code."""
        package = "com.example.test"
        class_name = cls._sanitize_name(test_spec.name)

        lines = [
            '// Copyright 2026 Google LLC',
            '//',
            '// Licensed under the Apache License, Version 2.0 (the "License");',
            '// you may not use this file except in compliance with the License.',
            '// You may obtain a copy of the License at',
            '//',
            '//     http://www.apache.org/licenses/LICENSE-2.0',
            '//',
            '// Unless required by applicable law or agreed to in writing, software',
            '// distributed under the License is distributed on an "AS IS" BASIS,',
            '// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.',
            '// See the License for the specific language governing permissions and',
            '// limitations under the License.',
            '',
            f'package {package}',
            '',
            'import android.content.Context',
            'import android.content.Intent',
            'import androidx.test.core.app.ApplicationProvider',
            'import androidx.test.espresso.Espresso',
            'import androidx.test.espresso.action.ViewActions',
            'import androidx.test.espresso.assertion.ViewAssertions',
            'import androidx.test.espresso.matcher.ViewMatchers',
            'import androidx.test.ext.junit.runners.AndroidJUnit4',
            'import androidx.test.uiautomator.By',
            'import androidx.test.uiautomator.UiDevice',
            'import androidx.test.uiautomator.Until',
            'import org.hamcrest.Matchers',
            'import org.junit.Before',
            'import org.junit.Test',
            'import org.junit.runner.RunWith',
            '',
            f'@RunWith(AndroidJUnit4::class)',
            f'class {class_name}Test {{',
            '',
            '    private lateinit var device: UiDevice',
            '    private val context: Context = ApplicationProvider.getApplicationContext<Context>()',
            '',
            '    @Before',
            '    fun setUp() {',
            '        device = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())',
        ]

        if test_spec.device_config.app_package:
            lines.append(f'        device.executeShellCommand("am start -n {test_spec.device_config.app_package}/{test_spec.device_config.app_activity or "MainActivity"}").waitFor()')

        lines.extend([
            '    }',
            '',
            f'    @Test',
            f'    fun {cls._sanitize_name(test_spec.name).lower()}Test() {{',
        ])

        for step in test_spec.steps:
            lines.extend(cls._generate_espresso_step(step))

        lines.extend([
            '    }',
            '}',
        ])

        return '\n'.join(lines)

    @classmethod
    def _generate_espresso_step(cls, step: TestStep) -> List[str]:
        """Generate Espresso Kotlin step."""
        lines = []
        indent = '        '
        action = step.action
        params = step.params

        lines.append(f'{indent}// Step {step.order + 1}: {step.description}')

        if action == ActionType.TAP:
            if params.locator:
                matcher = cls._get_espresso_matcher(params.locator)
                lines.append(f'{indent}onView({matcher}).perform(ViewActions.click())')

        elif action == ActionType.INPUT_TEXT:
            if params.locator and params.text:
                matcher = cls._get_espresso_matcher(params.locator)
                lines.append(f'{indent}onView({matcher}).perform(ViewActions.replaceText("{cls._escape_string(params.text)}"))')

        elif action == ActionType.PRESS_KEY:
            if params.keycode:
                lines.append(f'{indent}device.pressKeyCode({params.keycode})')

        elif action == ActionType.WAIT:
            duration = params.duration or 2000
            lines.append(f'{indent}Thread.sleep({duration})')

        elif action == ActionType.TAKE_SCREENSHOT:
            name = params.name or f"step_{step.order + 1}"
            lines.append(f'{indent}device.takeScreenshot({name}.png)')

        elif action == ActionType.ASSERT:
            for assertion in step.assertions:
                lines.extend(cls._generate_espresso_assertion(assertion, indent))

        lines.append('')
        return lines

    @classmethod
    def _get_espresso_matcher(cls, locator: ElementLocator) -> str:
        """Convert ElementLocator to Espresso matcher."""
        strategy_map = {
            LocatorStrategy.RESOURCE_ID: f'ViewMatchers.withId({locator.value})',
            LocatorStrategy.TEXT: f'ViewMatchers.withText("{cls._escape_string(locator.value)}")',
            LocatorStrategy.CONTENT_DESC: f'ViewMatchers.withContentDescription("{cls._escape_string(locator.value)}")',
            LocatorStrategy.CLASS_NAME: f'ViewMatchers.withClassName(Matchers.equalTo("{locator.value}"))',
        }
        return strategy_map.get(locator.strategy, f'ViewMatchers.withText("{cls._escape_string(locator.value)}")')

    @classmethod
    def _generate_espresso_assertion(cls, assertion: Assertion, indent: str) -> List[str]:
        """Generate Espresso assertion."""
        lines = []

        if not assertion.locator:
            lines.append(f'{indent}// TODO: Add locator for assertion')
            return lines

        matcher = cls._get_espresso_matcher(assertion.locator)
        expected = assertion.expected or ""

        if assertion.type == AssertionType.ELEMENT_EXISTS:
            lines.append(f'{indent}onView({matcher}).check(ViewAssertions.matches(ViewMatchers.isDisplayed()))')

        elif assertion.type == AssertionType.ELEMENT_TEXT_EQUALS:
            lines.append(f'{indent}onView({matcher}).check(ViewAssertions.matches(ViewMatchers.withText("{cls._escape_string(expected)}")))')

        elif assertion.type == AssertionType.ELEMENT_TEXT_CONTAINS:
            lines.append(f'{indent}onView({matcher}).check(ViewAssertions.matches(ViewMatchers.withText(Matchers.containsString("{cls._escape_string(expected)}"))))')

        else:
            lines.append(f'{indent}// TODO: Implement assertion {assertion.type.value}')

        return lines

    @classmethod
    def _generate_pytest_bdd(cls, test_spec: TestSpec) -> str:
        """Generate Pytest-BDD (Gherkin) feature file."""
        lines = [
            f'# Auto-generated Pytest-BDD feature: {test_spec.name}',
            f'# Generated at: {datetime.now().isoformat()}',
            f'# TestSpec ID: {test_spec.id}',
            '',
            f'Feature: {test_spec.name}',
            f'  {test_spec.description}',
            '',
        ]

        # Group steps by Given/When/Then
        given_steps = []
        when_steps = []
        then_steps = []

        for step in test_spec.steps:
            desc = step.description.lower()
            if desc.startswith(("dado ", "given ")):
                given_steps.append(step)
            elif desc.startswith(("quando ", "when ")):
                when_steps.append(step)
            elif desc.startswith(("então ", "entao ", "then ")):
                then_steps.append(step)
            else:
                # Default to When for action steps
                when_steps.append(step)

        lines.append('  Scenario: Generated test scenario')

        for step in given_steps:
            lines.append(f'    Given {step.description}')

        for step in when_steps:
            lines.append(f'    When {step.description}')

        for step in then_steps:
            lines.append(f'    Then {step.description}')

        lines.extend([
            '',
            '# Step definitions would be implemented in a separate Python file',
            '# Example:',
            '# @given("the app is open")',
            '# def app_is_open():',
            '#     pass',
        ])

        return '\n'.join(lines)

    @classmethod
    def _generate_playwright_python(cls, test_spec: TestSpec) -> str:
        """Generate Playwright Python test code."""
        lines = [
            '"""',
            f'Auto-generated Playwright Python test: {test_spec.name}',
            f'Generated at: {datetime.now().isoformat()}',
            f'TestSpec ID: {test_spec.id}',
            '"""',
            '',
            'import asyncio',
            'import re',
            'from playwright.async_api import async_playwright, expect',
            '',
            '',
            f'async def test_{cls._sanitize_name(test_spec.name).lower()}():',
            f'    """{test_spec.description}"""',
            '    async with async_playwright() as p:',
        ]

        # Browser setup
        browser_type = test_spec.device_config.browser or "chromium"
        headless = test_spec.device_config.headless

        lines.append(f'        browser = await p.{browser_type}.launch(headless={str(headless)})')
        lines.append(f'        context = await browser.new_context(')
        lines.append(f'            viewport={{"width": {test_spec.device_config.viewport_width}, "height": {test_spec.device_config.viewport_height}}}')
        lines.append(f'        )')
        lines.append(f'        page = await context.new_page()')
        lines.append('')

        # Steps
        for step in test_spec.steps:
            lines.extend(cls._generate_playwright_step(step))

        # Cleanup
        lines.extend([
            '        await context.close()',
            '        await browser.close()',
            '',
            '',
            'if __name__ == "__main__":',
            f'    asyncio.run(test_{cls._sanitize_name(test_spec.name).lower()}())',
        ])

        return '\n'.join(lines)

    @classmethod
    def _generate_playwright_step(cls, step: TestStep) -> List[str]:
        """Generate Playwright step."""
        lines = []
        indent = '        '
        action = step.action
        params = step.params

        lines.append(f'{indent}# Step {step.order + 1}: {step.description}')

        if action == ActionType.NAVIGATE:
            if params.url:
                lines.append(f'{indent}await page.goto("{params.url}")')
            elif params.locator and params.locator.value.startswith("http"):
                lines.append(f'{indent}await page.goto("{params.locator.value}")')

        elif action == ActionType.TAP:
            if params.locator:
                selector = cls._get_playwright_selector(params.locator)
                lines.append(f"{indent}await page.click('{selector}')")

        elif action == ActionType.INPUT_TEXT:
            if params.locator and params.text:
                selector = cls._get_playwright_selector(params.locator)
                lines.append(f"{indent}await page.fill('{selector}', '{cls._escape_string(params.text)}')")

        elif action == ActionType.HOVER:
            if params.locator:
                selector = cls._get_playwright_selector(params.locator)
                lines.append(f"{indent}await page.hover('{selector}')")

        elif action == ActionType.SELECT:
            if params.locator and params.value:
                selector = cls._get_playwright_selector(params.locator)
                lines.append(f"{indent}await page.select_option('{selector}', '{params.value}')")

        elif action == ActionType.CHECK:
            if params.locator:
                selector = cls._get_playwright_selector(params.locator)
                lines.append(f"{indent}await page.check('{selector}')")

        elif action == ActionType.UNCHECK:
            if params.locator:
                selector = cls._get_playwright_selector(params.locator)
                lines.append(f"{indent}await page.uncheck('{selector}')")

        elif action == ActionType.RELOAD:
            lines.append(f'{indent}await page.reload()')

        elif action == ActionType.GO_BACK:
            lines.append(f'{indent}await page.go_back()')

        elif action == ActionType.GO_FORWARD:
            lines.append(f'{indent}await page.go_forward()')

        elif action == ActionType.WAIT:
            duration = params.duration or 2000
            lines.append(f'{indent}await page.wait_for_timeout({duration})')

        elif action == ActionType.TAKE_SCREENSHOT:
            name = params.name or f"step_{step.order + 1}"
            lines.append(f'{indent}await page.screenshot(path="{name}.png")')

        elif action in [ActionType.HTTP_GET, ActionType.HTTP_POST, ActionType.HTTP_PUT, ActionType.HTTP_PATCH, ActionType.HTTP_DELETE]:
            lines.extend(cls._generate_playwright_api_step(step, indent))

        elif action == ActionType.ASSERT:
            for assertion in step.assertions:
                lines.extend(cls._generate_playwright_assertion(assertion, indent))

        lines.append('')
        return lines

    @classmethod
    def _generate_playwright_api_step(cls, step: TestStep, indent: str) -> List[str]:
        """Generate Playwright API request step."""
        lines = []
        action = step.action
        params = step.params

        method_map = {
            ActionType.HTTP_GET: "GET",
            ActionType.HTTP_POST: "POST",
            ActionType.HTTP_PUT: "PUT",
            ActionType.HTTP_PATCH: "PATCH",
            ActionType.HTTP_DELETE: "DELETE",
        }

        method = method_map.get(action, "GET")
        endpoint = params.endpoint or ""
        base_url = params.locator.value if params.locator else ""

        if not base_url.startswith("http"):
            base_url = "https://api.example.com"

        url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}" if endpoint else base_url

        lines.append(f'{indent}response = await page.request.{method.lower()}("{url}"')

        if params.headers:
            lines.append(f'{indent}    headers={params.headers},')

        if params.body:
            import json
            lines.append(f'{indent}    data={json.dumps(params.body)},')

        if params.query_params:
            lines.append(f'{indent}    params={params.query_params},')

        lines.append(f'{indent})')

        # Store response for assertions
        lines.append(f'{indent}# Response available in "response" variable for assertions')

        return lines

    @classmethod
    def _get_playwright_selector(cls, locator: ElementLocator) -> str:
        """Convert ElementLocator to Playwright selector."""
        strategy_map = {
            LocatorStrategy.RESOURCE_ID: f'#{locator.value}',
            LocatorStrategy.TEXT: f'text="{cls._escape_string(locator.value)}"',
            LocatorStrategy.CONTENT_DESC: f'[aria-label="{cls._escape_string(locator.value)}"]',
            LocatorStrategy.CLASS_NAME: f'.{locator.value}',
            LocatorStrategy.XPATH: f'xpath={cls._escape_string(locator.value)}',
            LocatorStrategy.CSS_SELECTOR: locator.value,
            LocatorStrategy.TEST_ID: f'[data-testid="{locator.value}"]',
            LocatorStrategy.ROLE: f'role={locator.value}',
        }
        return strategy_map.get(locator.strategy, f'text="{cls._escape_string(locator.value)}"')

    @classmethod
    def _generate_playwright_assertion(cls, assertion: Assertion, indent: str) -> List[str]:
        """Generate Playwright assertion."""
        lines = []

        if assertion.type in [AssertionType.STATUS_CODE_EQUALS, AssertionType.STATUS_CODE_IN_RANGE]:
            # API assertions
            if assertion.type == AssertionType.STATUS_CODE_EQUALS:
                expected = assertion.expected or "200"
                lines.append(f'{indent}expect(response.status).to_be({expected})')
            elif assertion.type == AssertionType.STATUS_CODE_IN_RANGE:
                lines.append(f'{indent}# TODO: Implement status code range check')
            return lines

        # Page-level assertions don't require a locator
        page_level_assertions = [
            AssertionType.PAGE_URL_EQUALS,
            AssertionType.PAGE_URL_CONTAINS,
            AssertionType.PAGE_TITLE_EQUALS,
        ]

        if not assertion.locator and assertion.type not in page_level_assertions:
            lines.append(f'{indent}# TODO: Add locator for assertion')
            return lines

        expected = assertion.expected or ""

        if assertion.type in page_level_assertions:
            # Page-level assertions don't need a selector
            if assertion.type == AssertionType.PAGE_URL_EQUALS:
                lines.append(f'{indent}await expect(page).to_have_url("{cls._escape_string(expected)}")')
            elif assertion.type == AssertionType.PAGE_URL_CONTAINS:
                # Use regex for substring matching
                import re
                escaped = cls._escape_string(expected)
                lines.append(f'{indent}await expect(page).to_have_url(re.compile(r".*{escaped}.*"))')
            elif assertion.type == AssertionType.PAGE_TITLE_EQUALS:
                lines.append(f'{indent}await expect(page).to_have_title("{cls._escape_string(expected)}")')
        else:
            # Element-level assertions need a selector
            selector = cls._get_playwright_selector(assertion.locator)

            if assertion.type == AssertionType.ELEMENT_EXISTS:
                lines.append(f'{indent}await expect(page.locator(\'{selector}\')).to_be_visible()')

            elif assertion.type == AssertionType.ELEMENT_NOT_EXISTS:
                lines.append(f'{indent}await expect(page.locator(\'{selector}\')).to_be_hidden()')

            elif assertion.type == AssertionType.ELEMENT_TEXT_EQUALS:
                lines.append(f'{indent}await expect(page.locator(\'{selector}\')).to_have_text("{cls._escape_string(expected)}")')

            elif assertion.type == AssertionType.ELEMENT_TEXT_CONTAINS:
                lines.append(f'{indent}await expect(page.locator(\'{selector}\')).to_contain_text("{cls._escape_string(expected)}")')

            else:
                lines.append(f'{indent}# TODO: Implement assertion {assertion.type.value}')

        return lines

    @classmethod
    def _generate_rest_assured_java(cls, test_spec: TestSpec) -> str:
        """Generate REST Assured Java test code."""
        class_name = cls._sanitize_name(test_spec.name)

        lines = [
            '// Copyright 2026 Google LLC',
            '//',
            '// Licensed under the Apache License, Version 2.0 (the "License");',
            '// you may not use this file except in compliance with the License.',
            '// You may obtain a copy of the License at',
            '//',
            '//     http://www.apache.org/licenses/LICENSE-2.0',
            '//',
            '// Unless required by applicable law or agreed to in writing, software',
            '// distributed under the License is distributed on an "AS IS" BASIS,',
            '// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.',
            '// See the License for the specific language governing permissions and',
            '// limitations under the License.',
            '',
            'package com.example.test;',
            '',
            'import io.restassured.RestAssured;',
            'import io.restassured.http.ContentType;',
            'import io.restassured.response.Response;',
            'import org.junit.BeforeClass;',
            'import org.junit.Test;',
            'import static io.restassured.RestAssured.*;',
            'import static org.hamcrest.Matchers.*;',
            '',
            f'public class {class_name}Test {{',
            '',
            '    @BeforeClass',
            '    public static void setUp() {',
            '        RestAssured.baseURI = "https://api.example.com";',
            '        RestAssured.enableLoggingOfRequestAndResponseIfValidationFails();',
            '    }',
            '',
            f'    @Test',
            f'    public void {cls._sanitize_name(test_spec.name).lower()}Test() {{',
        ]

        for step in test_spec.steps:
            lines.extend(cls._generate_rest_assured_step(step))

        lines.extend([
            '    }',
            '}',
        ])

        return '\n'.join(lines)

    @classmethod
    def _generate_rest_assured_step(cls, step: TestStep) -> List[str]:
        """Generate REST Assured step."""
        lines = []
        indent = '        '
        action = step.action
        params = step.params

        lines.append(f'{indent}// Step {step.order + 1}: {step.description}')

        if action in [ActionType.HTTP_GET, ActionType.HTTP_POST, ActionType.HTTP_PUT, ActionType.HTTP_PATCH, ActionType.HTTP_DELETE]:
            method_map = {
                ActionType.HTTP_GET: "get",
                ActionType.HTTP_POST: "post",
                ActionType.HTTP_PUT: "put",
                ActionType.HTTP_PATCH: "patch",
                ActionType.HTTP_DELETE: "delete",
            }
            method = method_map.get(action, "get")
            endpoint = params.endpoint or "/"

            lines.append(f'{indent}Response response = given()')

            if params.headers:
                for k, v in params.headers.items():
                    lines.append(f'{indent}    .header("{k}", "{v}")')

            if params.query_params:
                for k, v in params.query_params.items():
                    lines.append(f'{indent}    .queryParam("{k}", "{v}")')

            if params.body:
                import json
                lines.append(f'{indent}    .body({json.dumps(params.body)})')

            if params.auth_type == "bearer" and params.token:
                lines.append(f'{indent}    .auth().oauth2("{params.token}")')
            elif params.auth_type == "basic" and params.username and params.password:
                lines.append(f'{indent}    .auth().basic("{params.username}", "{params.password}")')

            lines.append(f'{indent}    .when()')
            lines.append(f'{indent}    .{method}("{endpoint}")')
            lines.append(f'{indent}    .then()')
            lines.append(f'{indent}    .log().all()')
            lines.append(f'{indent}    .extract().response();')

        elif action == ActionType.SET_HEADER:
            if params.headers:
                for k, v in params.headers.items():
                    lines.append(f'{indent}// Default header: {k} = {v}')

        elif action == ActionType.SET_QUERY_PARAM:
            if params.query_params:
                for k, v in params.query_params.items():
                    lines.append(f'{indent}// Default query param: {k} = {v}')

        elif action == ActionType.ASSERT:
            for assertion in step.assertions:
                lines.extend(cls._generate_rest_assured_assertion(assertion, indent))

        lines.append('')
        return lines

    @classmethod
    def _generate_rest_assured_assertion(cls, assertion: Assertion, indent: str) -> List[str]:
        """Generate REST Assured assertion."""
        lines = []
        expected = assertion.expected or ""

        if assertion.type == AssertionType.STATUS_CODE_EQUALS:
            lines.append(f'{indent}response.then().statusCode({expected});')

        elif assertion.type == AssertionType.STATUS_CODE_IN_RANGE:
            lines.append(f'{indent}// TODO: Implement status code range check')

        elif assertion.type == AssertionType.RESPONSE_BODY_EQUALS:
            lines.append(f'{indent}response.then().body(equalTo("{cls._escape_string(expected)}"));')

        elif assertion.type == AssertionType.RESPONSE_BODY_CONTAINS:
            lines.append(f'{indent}response.then().body(containsString("{cls._escape_string(expected)}"));')

        elif assertion.type == AssertionType.JSON_PATH_EQUALS:
            lines.append(f'{indent}response.then().body("{assertion.locator.value if assertion.locator else "path"}", equalTo("{cls._escape_string(expected)}"));')

        elif assertion.type == AssertionType.JSON_PATH_EXISTS:
            lines.append(f'{indent}response.then().body("{assertion.locator.value if assertion.locator else "path"}", notNullValue());')

        elif assertion.type == AssertionType.HEADER_EXISTS:
            lines.append(f'{indent}response.then().header("{assertion.locator.value if assertion.locator else "header"}", notNullValue());')

        elif assertion.type == AssertionType.HEADER_EQUALS:
            lines.append(f'{indent}response.then().header("{assertion.locator.value if assertion.locator else "header"}", equalTo("{cls._escape_string(expected)}"));')

        elif assertion.type == AssertionType.RESPONSE_TIME_LESS_THAN:
            lines.append(f'{indent}response.then().time(lessThan({expected}));')

        elif assertion.type == AssertionType.CONTENT_TYPE_EQUALS:
            lines.append(f'{indent}response.then().contentType("{cls._escape_string(expected)}");')

        else:
            lines.append(f'{indent}// TODO: Implement assertion {assertion.type.value}')

        return lines

    @classmethod
    def _sanitize_name(cls, name: str) -> str:
        """Sanitize name for use as class/method name."""
        # Remove special characters and spaces
        sanitized = ''.join(c if c.isalnum() else '_' for c in name)
        # Remove consecutive underscores
        while '__' in sanitized:
            sanitized = sanitized.replace('__', '_')
        # Remove leading/trailing underscores
        sanitized = sanitized.strip('_')
        # Ensure starts with letter
        if sanitized and not sanitized[0].isalpha():
            sanitized = 'Test' + sanitized
        return sanitized or 'GeneratedTest'

    @classmethod
    def _escape_string(cls, text: str) -> str:
        """Escape string for code generation."""
        return text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')