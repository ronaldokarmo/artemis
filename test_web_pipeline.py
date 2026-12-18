#!/usr/bin/env python3
"""
Test the web pipeline with Playwright.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add SDK path
sdk_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artemis", "sdk")
sys.path.insert(0, sdk_path)

import importlib.util

def load_module(module_name, file_path):
    """Load module directly from file to avoid top-level package imports."""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load all required modules directly from file paths
# This avoids the upstream 'artemis' package conflict
types_module = load_module("types", os.path.join(sdk_path, "types", "__init__.py"))
parsers_module = load_module("parsers", os.path.join(sdk_path, "parsers", "nl_parser.py"))
models_module = load_module("models", os.path.join(sdk_path, "models", "test_spec.py"))
generators_module = load_module("generators", os.path.join(sdk_path, "generators", "test_code_generator.py"))
executors_module = load_module("executors", os.path.join(sdk_path, "executors", "test_executor.py"))

# Get classes from types module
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

# Get classes from other modules
NLParser = parsers_module.NLParser
parse_natural_language = parsers_module.parse_natural_language

TestCodeGenerator = generators_module.TestCodeGenerator

TestExecutor = executors_module.TestExecutor
TestExecutorSync = executors_module.TestExecutorSync


# Simple web test scenario
WEB_SCENARIO = """
Cenário: Acessar página de login
Dado navegar para "https://example.com"
Quando clicar no link "Learn more"
Então url contém "iana.org"
"""

async def main():
    print("=" * 70)
    print("ARTEMIS WEB PIPELINE TEST - Playwright Python")
    print("=" * 70)

    # Parse NL to TestSpec
    print("\n[1/3] Parseando linguagem natural -> TestSpec...")
    parser = NLParser()
    parse_result = parser.parse(WEB_SCENARIO)

    if not parse_result.success:
        print(f"  Erro no parse: {parse_result.errors}")
        return

    test_spec = parse_result.test_spec
    test_spec.name = "Web Test - Example.com Login"
    test_spec.description = "Teste web simples com Playwright"

    # Configure for web platform
    test_spec.device_config = DeviceConfig(
        platform=DevicePlatform.WEB,
        device_name="Playwright Browser",
        browser="chromium",
        headless=True,
        base_url="https://example.com",
        viewport_width=1280,
        viewport_height=720,
    )

    test_spec.execution_config = ExecutionConfig(
        timeout=60,
        step_timeout=30,
        screenshot_on_step=True,
        video_recording=False,
    )

    print(f"  TestSpec criado: {test_spec.id}")
    print(f"     Nome: {test_spec.name}")
    print(f"     Plataforma: {test_spec.device_config.platform.value}")
    print(f"     Browser: {test_spec.device_config.browser}")
    print(f"     Passos: {len(test_spec.steps)}")
    for i, step in enumerate(test_spec.steps, 1):
        print(f"     {i}. {step.description} [{step.action.value}]")

    # Generate Playwright Python code
    print("\n[2/3] Gerando código Playwright Python...")
    playwright_code = TestCodeGenerator.generate(
        test_spec=test_spec,
        framework=TargetFramework.PLAYWRIGHT_PYTHON,
    )

    code_file = Path("pipeline_output") / "generated_code" / f"test_{test_spec.id}_playwright.py"
    code_file.parent.mkdir(parents=True, exist_ok=True)
    code_file.write_text(playwright_code, encoding="utf-8")
    print(f"  Código Playwright gerado: {code_file}")
    print(f"     Linhas: {len(playwright_code.splitlines())}")

    # Execute test via Playwright
    print("\n[3/3] Executando teste via Playwright...")
    output_dir = Path("pipeline_output") / "test_results" / test_spec.id
    executor = TestExecutor(
        test_spec=test_spec,
        output_dir=output_dir,
    )

    try:
        result = await executor.execute()

        print(f"  Execução concluída!")
        print(f"     Status: {result.status.value.upper()}")
        print(f"     Duração: {result.duration_ms:.0f}ms")
        print(f"     Passos: {result.passed_steps}/{result.total_steps} passaram")
        print(f"     Taxa sucesso: {result.success_rate:.1%}")

        if result.error:
            print(f"     Erro: {result.error}")

        if result.report_path:
            print(f"  Relatório HTML: {result.report_path}")

    except Exception as e:
        print(f"  Erro na execução: {e}")
        import traceback
        traceback.print_exc()
        return

    print("\n" + "=" * 70)
    print("TESTE WEB CONCLUÍDO COM SUCESSO!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())