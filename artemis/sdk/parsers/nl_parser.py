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

"""Natural Language Parser for ARTEMIS Test Automation Pipeline.

Parses Gherkin-like natural language scenarios into TestSpec objects.
Supports Portuguese, English, and Gherkin syntax.
"""

import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import sys
from pathlib import Path

# Import types directly from file to avoid upstream artemis package conflict
sdk_types_path = Path(__file__).parent.parent / "types" / "__init__.py"
import importlib.util
spec = importlib.util.spec_from_file_location("types", sdk_types_path)
types_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(types_module)

ActionType = types_module.ActionType
AssertionType = types_module.AssertionType
LocatorStrategy = types_module.LocatorStrategy
DevicePlatform = types_module.DevicePlatform
ElementLocator = types_module.ElementLocator
ActionParams = types_module.ActionParams
Assertion = types_module.Assertion
TestStep = types_module.TestStep
DeviceConfig = types_module.DeviceConfig
ExecutionConfig = types_module.ExecutionConfig
TestSpec = types_module.TestSpec


class ParseResult:
    """Result of NL parsing."""

    def __init__(self, success: bool, test_spec: Optional[TestSpec] = None, errors: Optional[List[str]] = None):
        self.success = success
        self.test_spec = test_spec
        self.errors = errors or []


class NLParser:
    """Parses natural language scenarios into TestSpec objects."""

    # Action keywords in Portuguese and English
    ACTION_KEYWORDS = {
        # Mobile actions
        "tocar": ActionType.TAP,
        "clicar": ActionType.TAP,
        "tap": ActionType.TAP,
        "click": ActionType.TAP,
        "pressionar": ActionType.LONG_PRESS,
        "long_press": ActionType.LONG_PRESS,
        "long press": ActionType.LONG_PRESS,
        "deslizar": ActionType.SWIPE,
        "swipe": ActionType.SWIPE,
        "rolar": ActionType.SCROLL,
        "scroll": ActionType.SCROLL,
        "digitar": ActionType.INPUT_TEXT,
        "preencher": ActionType.INPUT_TEXT,
        "input_text": ActionType.INPUT_TEXT,
        "input text": ActionType.INPUT_TEXT,
        "type": ActionType.INPUT_TEXT,
        "limpar": ActionType.CLEAR_TEXT,
        "clear_text": ActionType.CLEAR_TEXT,
        "clear text": ActionType.CLEAR_TEXT,
        "tecla": ActionType.PRESS_KEY,
        "press_key": ActionType.PRESS_KEY,
        "press key": ActionType.PRESS_KEY,
        "abrir": ActionType.LAUNCH_APP,
        "launch_app": ActionType.LAUNCH_APP,
        "launch app": ActionType.LAUNCH_APP,
        "open": ActionType.LAUNCH_APP,
        "fechar": ActionType.CLOSE_APP,
        "close_app": ActionType.CLOSE_APP,
        "close app": ActionType.CLOSE_APP,
        "esperar": ActionType.WAIT,
        "wait": ActionType.WAIT,
        "validar": ActionType.ASSERT,
        "assert": ActionType.ASSERT,
        "verificar": ActionType.ASSERT,
        "verification": ActionType.ASSERT,
        "screenshot": ActionType.TAKE_SCREENSHOT,
        "take_screenshot": ActionType.TAKE_SCREENSHOT,
        "capturar": ActionType.TAKE_SCREENSHOT,
        "voltar": ActionType.BACK,
        "back": ActionType.BACK,
        "home": ActionType.HOME,
        "inicio": ActionType.HOME,
        "recentes": ActionType.RECENTS,
        "recents": ActionType.RECENTS,
        "rotacionar": ActionType.ROTATE,
        "rotate": ActionType.ROTATE,
        "notificacoes": ActionType.OPEN_NOTIFICATIONS,
        "notifications": ActionType.OPEN_NOTIFICATIONS,
        "configuracoes": ActionType.OPEN_QUICK_SETTINGS,
        "quick_settings": ActionType.OPEN_QUICK_SETTINGS,
        # Web actions
        "navegar": ActionType.NAVIGATE,
        "navigate": ActionType.NAVIGATE,
        "ir para": ActionType.NAVIGATE,
        "go to": ActionType.NAVIGATE,
        "recarregar": ActionType.RELOAD,
        "reload": ActionType.RELOAD,
        "voltar navegador": ActionType.GO_BACK,
        "go back": ActionType.GO_BACK,
        "avancar navegador": ActionType.GO_FORWARD,
        "go forward": ActionType.GO_FORWARD,
        "hover": ActionType.HOVER,
        "selecionar": ActionType.SELECT,
        "select": ActionType.SELECT,
        "marcar": ActionType.CHECK,
        "check": ActionType.CHECK,
        "desmarcar": ActionType.UNCHECK,
        "uncheck": ActionType.UNCHECK,
        "duplo clique": ActionType.DOUBLE_CLICK,
        "double_click": ActionType.DOUBLE_CLICK,
        "double click": ActionType.DOUBLE_CLICK,
        "clique direito": ActionType.RIGHT_CLICK,
        "right_click": ActionType.RIGHT_CLICK,
        "right click": ActionType.RIGHT_CLICK,
        # API actions
        "get": ActionType.HTTP_GET,
        "http_get": ActionType.HTTP_GET,
        "post": ActionType.HTTP_POST,
        "http_post": ActionType.HTTP_POST,
        "put": ActionType.HTTP_PUT,
        "http_put": ActionType.HTTP_PUT,
        "patch": ActionType.HTTP_PATCH,
        "http_patch": ActionType.HTTP_PATCH,
        "delete": ActionType.HTTP_DELETE,
        "http_delete": ActionType.HTTP_DELETE,
        "definir header": ActionType.SET_HEADER,
        "set_header": ActionType.SET_HEADER,
        "set header": ActionType.SET_HEADER,
        "definir query": ActionType.SET_QUERY_PARAM,
        "set_query_param": ActionType.SET_QUERY_PARAM,
        "set query": ActionType.SET_QUERY_PARAM,
        "definir auth": ActionType.SET_AUTH,
        "set_auth": ActionType.SET_AUTH,
        "set auth": ActionType.SET_AUTH,
    }

    # Assertion keywords
    ASSERTION_KEYWORDS = {
        "existir": AssertionType.ELEMENT_EXISTS,
        "exists": AssertionType.ELEMENT_EXISTS,
        "não existir": AssertionType.ELEMENT_NOT_EXISTS,
        "not exist": AssertionType.ELEMENT_NOT_EXISTS,
        "visível": AssertionType.ELEMENT_VISIBLE,
        "visible": AssertionType.ELEMENT_VISIBLE,
        "não visível": AssertionType.ELEMENT_NOT_VISIBLE,
        "not visible": AssertionType.ELEMENT_NOT_VISIBLE,
        "habilitado": AssertionType.ELEMENT_ENABLED,
        "enabled": AssertionType.ELEMENT_ENABLED,
        "desabilitado": AssertionType.ELEMENT_DISABLED,
        "disabled": AssertionType.ELEMENT_DISABLED,
        "texto igual": AssertionType.ELEMENT_TEXT_EQUALS,
        "text equals": AssertionType.ELEMENT_TEXT_EQUALS,
        "contém": AssertionType.ELEMENT_TEXT_CONTAINS,
        "contains": AssertionType.ELEMENT_TEXT_CONTAINS,
        "corresponde": AssertionType.ELEMENT_TEXT_MATCHES,
        "matches": AssertionType.ELEMENT_TEXT_MATCHES,
        "marcado": AssertionType.ELEMENT_CHECKED,
        "checked": AssertionType.ELEMENT_CHECKED,
        "não marcado": AssertionType.ELEMENT_NOT_CHECKED,
        "not checked": AssertionType.ELEMENT_NOT_CHECKED,
        "focado": AssertionType.ELEMENT_FOCUSED,
        "focused": AssertionType.ELEMENT_FOCUSED,
        "selecionado": AssertionType.ELEMENT_SELECTED,
        "selected": AssertionType.ELEMENT_SELECTED,
        "tem atributo": AssertionType.ELEMENT_HAS_ATTRIBUTE,
        "has attribute": AssertionType.ELEMENT_HAS_ATTRIBUTE,
        "toast": AssertionType.TOAST_SHOWN,
        "toast shown": AssertionType.TOAST_SHOWN,
        "toast não": AssertionType.TOAST_NOT_SHOWN,
        "toast not": AssertionType.TOAST_NOT_SHOWN,
        "activity": AssertionType.ACTIVITY_LAUNCHED,
        "app em foreground": AssertionType.APP_IN_FOREGROUND,
        "app in foreground": AssertionType.APP_IN_FOREGROUND,
        "app não foreground": AssertionType.APP_NOT_IN_FOREGROUND,
        "app not in foreground": AssertionType.APP_NOT_IN_FOREGROUND,
        "tela corresponde": AssertionType.SCREEN_MATCHES,
        "screen matches": AssertionType.SCREEN_MATCHES,
        "url igual": AssertionType.PAGE_URL_EQUALS,
        "url equals": AssertionType.PAGE_URL_EQUALS,
        "url contém": AssertionType.PAGE_URL_CONTAINS,
        "url contains": AssertionType.PAGE_URL_CONTAINS,
        "título": AssertionType.PAGE_TITLE_EQUALS,
        "title equals": AssertionType.PAGE_TITLE_EQUALS,
        "status code": AssertionType.STATUS_CODE_EQUALS,
        "status code in range": AssertionType.STATUS_CODE_IN_RANGE,
        "body igual": AssertionType.RESPONSE_BODY_EQUALS,
        "body contains": AssertionType.RESPONSE_BODY_CONTAINS,
        "json path": AssertionType.JSON_PATH_EQUALS,
        "json path exists": AssertionType.JSON_PATH_EXISTS,
        "json path não": AssertionType.JSON_PATH_NOT_EXISTS,
        "header existe": AssertionType.HEADER_EXISTS,
        "header equals": AssertionType.HEADER_EQUALS,
        "tempo resposta": AssertionType.RESPONSE_TIME_LESS_THAN,
        "content type": AssertionType.CONTENT_TYPE_EQUALS,
    }

    # Gherkin keywords
    GHERKIN_KEYWORDS = {
        "pt": ["dado", "quando", "então", "e", "mas", "cenário", "funcionalidade", "cenario", "funcionalidade"],
        "en": ["given", "when", "then", "and", "but", "scenario", "feature", "background"],
    }

    def __init__(self):
        self._compile_patterns()

    def _compile_patterns(self):
        """Compile regex patterns for parsing."""
        # Pattern to extract quoted strings
        self.quoted_pattern = re.compile(r'"([^"]*)"')

        # Pattern for key-value pairs in actions
        self.kv_pattern = re.compile(r'(\w+)\s*[=:]\s*"([^"]*)"')

        # Pattern for coordinates
        self.coord_pattern = re.compile(r'(\d+)\s*[,:]\s*(\d+)')

        # Pattern for duration
        self.duration_pattern = re.compile(r'(\d+)\s*(segundos?|seconds?|ms|milissegundos?)')

    def parse(self, text: str) -> ParseResult:
        """Parse natural language text into TestSpec."""
        try:
            # Normalize text
            text = text.strip()

            # Try to parse as Gherkin first
            if self._is_gherkin(text):
                return self._parse_gherkin(text)

            # Otherwise parse as free-form natural language
            return self._parse_natural_language(text)

        except Exception as e:
            return ParseResult(success=False, errors=[f"Parse error: {str(e)}"])

    def _is_gherkin(self, text: str) -> bool:
        """Check if text is in Gherkin format."""
        text_lower = text.lower()
        for lang_keywords in self.GHERKIN_KEYWORDS.values():
            for kw in lang_keywords:
                if kw in text_lower:
                    return True
        return False

    def _parse_gherkin(self, text: str) -> ParseResult:
        """Parse Gherkin-formatted scenario."""
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        # Extract feature/scenario info
        feature_name = "Test"
        scenario_name = "Scenario"
        description = ""
        steps_text = []

        in_scenario = False
        for line in lines:
            line_lower = line.lower()

            if any(line_lower.startswith(kw) for kw in ["funcionalidade:", "feature:"]):
                feature_name = line.split(":", 1)[1].strip()
            elif any(line_lower.startswith(kw) for kw in ["cenário:", "cenario:", "scenario:"]):
                in_scenario = True
                scenario_name = line.split(":", 1)[1].strip() if ":" in line else "Scenario"
            elif in_scenario:
                if any(line_lower.startswith(kw) for kw in ["dado", "given", "quando", "when", "então", "entao", "then", "e ", "and ", "mas ", "but "]):
                    steps_text.append(line)
                elif line_lower.startswith(("cenário:", "cenario:", "scenario:", "funcionalidade:", "feature:")):
                    in_scenario = False

        # Parse steps
        steps = []
        order = 0
        for step_text in steps_text:
            step = self._parse_step(step_text, order)
            if step:
                steps.append(step)
                order += 1

        if not steps:
            return ParseResult(success=False, errors=["No valid steps found in Gherkin"])

        # Create TestSpec
        test_spec = TestSpec(
            id=str(uuid.uuid4())[:8],
            name=scenario_name,
            description=description or f"Feature: {feature_name}",
            steps=steps,
            device_config=DeviceConfig(),
            execution_config=ExecutionConfig(),
            tags=["gherkin"],
            metadata={"feature": feature_name},
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
        )

        return ParseResult(success=True, test_spec=test_spec)

    def _parse_natural_language(self, text: str) -> ParseResult:
        """Parse free-form natural language."""
        # Split into sentences/lines
        lines = [line.strip() for line in text.split('\n') if line.strip()]

        steps = []
        order = 0
        for line in lines:
            step = self._parse_step(line, order)
            if step:
                steps.append(step)
                order += 1

        if not steps:
            return ParseResult(success=False, errors=["No valid steps found in text"])

        test_spec = TestSpec(
            id=str(uuid.uuid4())[:8],
            name="Natural Language Test",
            description=text[:200],
            steps=steps,
            device_config=DeviceConfig(),
            execution_config=ExecutionConfig(),
            tags=["natural_language"],
            metadata={},
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
        )

        return ParseResult(success=True, test_spec=test_spec)

    def _parse_step(self, text: str, order: int) -> Optional[TestStep]:
        """Parse a single step from text."""
        text_lower = text.lower()

        # Remove Gherkin prefixes
        for kw in ["dado ", "given ", "quando ", "when ", "então ", "entao ", "then ", "e ", "and ", "mas ", "but "]:
            if text_lower.startswith(kw):
                text = text[len(kw):]
                text_lower = text.lower()
                break

        text = text.strip()
        if not text:
            return None

        # Identify action
        action = None
        action_text = ""
        remaining = text

        # Sort keywords by length (longest first) for better matching
        sorted_actions = sorted(self.ACTION_KEYWORDS.items(), key=lambda x: -len(x[0]))

        for keyword, act_type in sorted_actions:
            if text_lower.startswith(keyword + " ") or text_lower == keyword:
                action = act_type
                action_text = keyword
                remaining = text[len(keyword):].strip()
                break

        if not action:
            # Default to AI description based tap
            action = ActionType.TAP
            action_text = "tocar"
            remaining = text

        # Parse parameters based on action
        params = self._parse_params(action, remaining)
        assertions = self._parse_assertions(text, remaining)

        # If no action keyword matched but assertions were found, treat as ASSERT action
        if action == ActionType.TAP and action_text == "tocar" and assertions:
            action = ActionType.ASSERT
            # Clear locator from params since this is a pure assertion
            params.locator = None

        step = TestStep(
            id=str(uuid.uuid4())[:8],
            description=text,
            action=action,
            params=params,
            assertions=assertions,
            order=order,
        )

        return step

    def _parse_params(self, action: ActionType, text: str) -> ActionParams:
        """Parse action parameters from text."""
        params = ActionParams()
        text_lower = text.lower()

        # Extract quoted strings
        quoted = self.quoted_pattern.findall(text)

        # Try to extract locator
        locator = self._extract_locator(text)
        if locator:
            params.locator = locator

        # Action-specific parameter parsing
        if action in [ActionType.INPUT_TEXT, ActionType.SELECT]:
            if quoted:
                params.text = quoted[0]
                params.value = quoted[0]
            elif "com " in text_lower:
                # Extract text after "com "
                match = re.search(r'com\s+"([^"]+)"', text)
                if match:
                    params.text = match.group(1)
                    params.value = match.group(1)

        elif action == ActionType.PRESS_KEY:
            if quoted:
                params.keycode = quoted[0]
            else:
                # Extract keycode from text
                keycodes = ["HOME", "BACK", "ENTER", "POWER", "MENU", "VOLUME_UP", "VOLUME_DOWN", "CAMERA", "APP_SWITCH", "NOTIFICATION"]
                for kc in keycodes:
                    if kc.lower() in text_lower:
                        params.keycode = kc
                        break

        elif action in [ActionType.SWIPE, ActionType.SCROLL]:
            # Extract direction
            directions = ["cima", "up", "baixo", "down", "esquerda", "left", "direita", "right"]
            for d in directions:
                if d in text_lower:
                    params.direction = d
                    break

            # Extract distance
            coord_match = self.coord_pattern.search(text)
            if coord_match:
                params.distance = int(coord_match.group(1))

        elif action == ActionType.LONG_PRESS:
            dur_match = self.duration_pattern.search(text)
            if dur_match:
                params.duration = int(dur_match.group(1))
            else:
                params.duration = 1000  # Default 1 second

        elif action == ActionType.WAIT:
            dur_match = self.duration_pattern.search(text)
            if dur_match:
                params.duration = int(dur_match.group(1)) * 1000  # Convert to ms
            else:
                params.duration = 2000  # Default 2 seconds

        elif action == ActionType.NAVIGATE:
            # Extract URL
            url_match = re.search(r'(https?://[^\s"]+)', text)
            if url_match:
                params.url = url_match.group(1)
            elif quoted:
                params.url = quoted[0]

        elif action == ActionType.LAUNCH_APP:
            if quoted:
                params.package = quoted[0]

        elif action in [ActionType.HTTP_GET, ActionType.HTTP_POST, ActionType.HTTP_PUT, ActionType.HTTP_PATCH, ActionType.HTTP_DELETE]:
            if quoted:
                params.endpoint = quoted[0]
            # Extract body for POST/PUT/PATCH
            if action in [ActionType.HTTP_POST, ActionType.HTTP_PUT, ActionType.HTTP_PATCH]:
                body_match = re.search(r'body\s*[=:]\s*(\{.*\})', text)
                if body_match:
                    import json
                    try:
                        params.body = json.loads(body_match.group(1))
                    except:
                        pass

        elif action == ActionType.SET_HEADER:
            headers = {}
            for match in self.kv_pattern.finditer(text):
                headers[match.group(1)] = match.group(2)
            if headers:
                params.headers = headers

        elif action == ActionType.SET_QUERY_PARAM:
            query_params = {}
            for match in self.kv_pattern.finditer(text):
                query_params[match.group(1)] = match.group(2)
            if query_params:
                params.query_params = query_params

        elif action == ActionType.SET_AUTH:
            if "bearer" in text_lower or "token" in text_lower:
                params.auth_type = "bearer"
                token_match = re.search(r'(token|bearer)\s*[=:]\s*"([^"]+)"', text_lower)
                if token_match:
                    params.token = token_match.group(2)
            elif "basic" in text_lower:
                params.auth_type = "basic"
                user_match = re.search(r'usuario\s*[=:]\s*"([^"]+)"', text_lower)
                pass_match = re.search(r'senha\s*[=:]\s*"([^"]+)"', text_lower)
                if user_match:
                    params.username = user_match.group(1)
                if pass_match:
                    params.password = pass_match.group(1)

        return params

    def _extract_locator(self, text: str) -> Optional[ElementLocator]:
        """Extract element locator from text."""
        # Try to find quoted text that might be a locator
        quoted = self.quoted_pattern.findall(text)

        if not quoted:
            return None

        # Heuristics to determine locator strategy
        for q in quoted:
            # Check if it looks like a resource ID
            if q.startswith("com.") or q.startswith("android.") or "/id/" in q:
                return ElementLocator(strategy=LocatorStrategy.RESOURCE_ID, value=q)

            # Check if it looks like an XPath
            if q.startswith("//") or q.startswith("./"):
                return ElementLocator(strategy=LocatorStrategy.XPATH, value=q)

            # Check if it looks like coordinates
            if self.coord_pattern.match(q):
                return ElementLocator(strategy=LocatorStrategy.COORDINATES, value=q)

            # Check if it looks like a CSS selector
            if q.startswith("#") or q.startswith(".") or ">" in q or "+" in q:
                return ElementLocator(strategy=LocatorStrategy.CSS_SELECTOR, value=q)

            # Check if it looks like a test ID
            if q.startswith("test-") or q.startswith("data-test"):
                return ElementLocator(strategy=LocatorStrategy.TEST_ID, value=q)

        # Default to text-based locator for the first quoted string
        return ElementLocator(strategy=LocatorStrategy.TEXT, value=quoted[0])

    def _parse_assertions(self, full_text: str, remaining: str) -> List[Assertion]:
        """Parse assertions from text."""
        assertions = []
        text_lower = full_text.lower()

        # Check for "então devo ver" / "then I should see" patterns
        assertion_patterns = [
            r'(então|then)\s+(devo|should)\s+(ver|see)\s+"([^"]+)"',
            r'(então|then)\s+(o|the)\s+elemento\s+"([^"]+)"\s+(deve|must|should)\s+(\w+)',
            r'(então|then)\s+(\w+)\s+(deve|must|should)\s+(\w+)',
        ]

        for pattern in assertion_patterns:
            matches = re.finditer(pattern, text_lower)
            for match in matches:
                # Extract assertion details
                if len(match.groups()) >= 3:
                    assertion_text = match.group(0)
                    assertion = self._parse_single_assertion(assertion_text)
                    if assertion:
                        assertions.append(assertion)

        # Also check for explicit assertion keywords in remaining text
        # Sort keywords by length (longest first) to prioritize more specific matches
        # e.g., "url contém" should match before "contém"
        sorted_keywords = sorted(self.ASSERTION_KEYWORDS.items(), key=lambda x: -len(x[0]))

        matched_keywords = set()
        for keyword, assert_type in sorted_keywords:
            if keyword in remaining.lower():
                # Check if a longer keyword already matched (skip shorter substrings)
                if any(keyword in k for k in matched_keywords if k != keyword):
                    continue
                matched_keywords.add(keyword)

                # Try to extract expected value
                expected = None
                quoted = self.quoted_pattern.findall(remaining)
                if quoted:
                    expected = quoted[0]

                assertion = Assertion(
                    type=assert_type,
                    locator=params.locator if 'params' in locals() else None,
                    expected=expected,
                )
                assertions.append(assertion)

        return assertions

    def _parse_single_assertion(self, text: str) -> Optional[Assertion]:
        """Parse a single assertion from text."""
        text_lower = text.lower()

        # Find assertion type
        for keyword, assert_type in self.ASSERTION_KEYWORDS.items():
            if keyword in text_lower:
                # Extract expected value
                quoted = self.quoted_pattern.findall(text)
                expected = quoted[0] if quoted else None

                # Extract locator
                locator = self._extract_locator(text)

                return Assertion(
                    type=assert_type,
                    locator=locator,
                    expected=expected,
                )

        return None


def parse_natural_language(text: str) -> ParseResult:
    """Convenience function to parse natural language."""
    parser = NLParser()
    return parser.parse(text)