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

"""Data models for ARTEMIS Test Automation Pipeline.

This module re-exports all core types and adds pipeline-specific models.
"""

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

__all__ = [
    "ActionType",
    "AssertionType",
    "LocatorStrategy",
    "DevicePlatform",
    "TargetFramework",
    "ExecutionStatus",
    "ElementLocator",
    "ActionParams",
    "Assertion",
    "TestStep",
    "DeviceConfig",
    "ExecutionConfig",
    "TestSpec",
    "TestExecutionResult",
    "StepResult",
    "DashboardConfig",
]