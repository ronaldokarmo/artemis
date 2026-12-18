#!/usr/bin/env python3
"""
Complete Artemis Test Automation Pipeline Example

Usage:
    python run_pipeline.py

This script demonstrates the full pipeline:
1. Parse NL scenario → TestSpec
2. Generate test code (Appium Python)
3. Execute test via ARTEMIS
4. Generate dashboard
"""

import sys
import os
import json
import asyncio
import importlib.util
from pathlib import Path

# Add SDK path
sdk_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artemis", "sdk")
sys.path.insert(0, sdk_path)

def load_module(module_name, file_path):
    """Load module directly from file to avoid top-level package imports."""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

# Load all required modules
parsers_module = load_module("nl_parser", os.path.join(sdk_path, "parsers", "nl_parser.py"))
models_module = load_module("test_spec", os.path.join(sdk_path, "models", "test_spec.py"))
generators_module = load_module("test_code_generator", os.path.join(sdk_path, "generators", "test_code_generator.py"))
executors_module = load_module("test_executor", os.path.join(sdk_path, "executors", "test_executor.py"))
dashboard_module = load_module("dashboard", os.path.join(sdk_path, "dashboard", "dashboard.py"))

# Get classes
NLParser = parsers_module.NLParser
parse_natural_language = parsers_module.parse_natural_language

TestSpec = models_module.TestSpec
TestStep = models_module.TestStep
ActionType = models_module.ActionType
ActionParams = models_module.ActionParams
DeviceConfig = models_module.DeviceConfig
ExecutionConfig = models_module.ExecutionConfig
LocatorStrategy = models_module.LocatorStrategy
ElementLocator = models_module.ElementLocator
Assertion = models_module.Assertion
AssertionType = models_module.AssertionType

TestCodeGenerator = generators_module.TestCodeGenerator
TargetFramework = generators_module.TargetFramework

TestExecutor = executors_module.TestExecutor
TestExecutorSync = executors_module.TestExecutorSync

TestDashboard = dashboard_module.TestDashboard
DashboardConfig = dashboard_module.DashboardConfig
generate_dashboard = dashboard_module.generate_dashboard


# ============================================================
# SEU CENÁRIO EM PORTUGUÊS
# ============================================================
SCENARIO = """
Cenário: Login com credenciais válidas
Dados que Na tela de login do App BankingApp
Quando informar os dados de usuário com credenciais válidas
Então deve ser direcionado para Home da área Logada com o saldo "R$ 12.345,67"
"""

# Dispositivo alvo (seu emulator)
DEVICE_SERIAL = "emulator-5554"  # Ajuste se necessário

# Diretórios de saída
OUTPUT_DIR = Path("pipeline_output")
RESULTS_DIR = OUTPUT_DIR / "test_results"
REPORTS_DIR = OUTPUT_DIR / "reports"
DASHBOARD_DIR = OUTPUT_DIR / "dashboard"
CODE_DIR = OUTPUT_DIR / "generated_code"


async def main():
    print("=" * 70)
    print("ARTEMIS TEST AUTOMATION PIPELINE - Execucao Completa")
    print("=" * 70)

    # Criar diretorios
    for d in [OUTPUT_DIR, RESULTS_DIR, REPORTS_DIR, DASHBOARD_DIR, CODE_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------
    # PASSO 1: Parse NL -> TestSpec
    # ---------------------------------------------------------
    print("\n[1/5] Parseando linguagem natural -> TestSpec...")

    parser = NLParser()
    parse_result = parser.parse(SCENARIO)

    if not parse_result.success:
        print(f"  Erro no parse: {parse_result.errors}")
        return

    test_spec = parse_result.test_spec
    test_spec.name = "Login BankingApp - Credenciais Validas"
    test_spec.description = "Teste de login com credenciais validas no app BankingApp"

    # Configurar dispositivo
    test_spec.device_config = DeviceConfig(
        platform="android",
        device_name="Android Test Emulator",
        device_serial=DEVICE_SERIAL,
    )

    test_spec.execution_config = ExecutionConfig(
        timeout=120,
        screenshot_on_step=True,
        video_recording=True,
    )

    print(f"  TestSpec criado: {test_spec.id}")
    print(f"     Nome: {test_spec.name}")
    print(f"     Passos: {len(test_spec.steps)}")
    for i, step in enumerate(test_spec.steps, 1):
        print(f"     {i}. {step.description} [{step.action.value}]")

    # Salvar TestSpec para debug
    spec_file = REPORTS_DIR / f"{test_spec.id}_spec.json"
    spec_file.write_text(test_spec.model_dump_json(indent=2), encoding="utf-8")
    print(f"  TestSpec salvo em: {spec_file}")

    # ---------------------------------------------------------
    # PASSO 2: Gerar codigo de teste (múltiplos frameworks)
    # ---------------------------------------------------------
    print("\n[2/5] Gerando codigo de teste (múltiplos frameworks)...")

    # Gerar Appium Python
    appium_code = TestCodeGenerator.generate(
        test_spec=test_spec,
        framework=TargetFramework.APPIUM_PYTHON,
    )

    code_file = CODE_DIR / f"test_{test_spec.id}_appium.py"
    code_file.write_text(appium_code, encoding="utf-8")
    print(f"  Codigo Appium Python gerado: {code_file}")
    print(f"     Linhas: {len(appium_code.splitlines())}")

    # Gerar Robot Framework
    robot_code = TestCodeGenerator.generate(
        test_spec=test_spec,
        framework=TargetFramework.ROBOT_FRAMEWORK,
    )

    robot_file = CODE_DIR / f"test_{test_spec.id}_robot.robot"
    robot_file.write_text(robot_code, encoding="utf-8")
    print(f"  Codigo Robot Framework gerado: {robot_file}")

    # Gerar Espresso Kotlin
    espresso_code = TestCodeGenerator.generate(
        test_spec=test_spec,
        framework=TargetFramework.ESPRESSO_KOTLIN,
    )

    espresso_file = CODE_DIR / f"test_{test_spec.id}_espresso.kt"
    espresso_file.write_text(espresso_code, encoding="utf-8")
    print(f"  Codigo Espresso Kotlin gerado: {espresso_file}")

    # Gerar Pytest-BDD (Gherkin)
    bdd_code = TestCodeGenerator.generate(
        test_spec=test_spec,
        framework=TargetFramework.PYTEST_BDD,
    )

    bdd_file = CODE_DIR / f"test_{test_spec.id}_bdd.feature"
    bdd_file.write_text(bdd_code, encoding="utf-8")
    print(f"  Codigo Pytest-BDD (Gherkin) gerado: {bdd_file}")

    # ---------------------------------------------------------
    # PASSO 3: Executar teste via ARTEMIS
    # ---------------------------------------------------------
    print("\n[3/5] Executando teste via ARTEMIS...")
    print(f"     Dispositivo: {DEVICE_SERIAL}")
    print(f"     Isso pode levar alguns segundos...")

    executor = TestExecutor(
        test_spec=test_spec,
        output_dir=RESULTS_DIR / test_spec.id,
    )

    try:
        result = await executor.execute()

        print(f"  Execucao concluida!")
        print(f"     Status: {result.status.value.upper()}")
        print(f"     Duracao: {result.duration_ms:.0f}ms")
        print(f"     Passos: {result.passed_steps}/{result.total_steps} passaram")
        print(f"     Taxa sucesso: {result.success_rate:.1%}")

        if result.error:
            print(f"     Erro: {result.error}")

        if result.report_path:
            print(f"  Relatorio HTML: {result.report_path}")

    except Exception as e:
        print(f"  Erro na execucao: {e}")
        print(f"     Verifique se o emulator esta rodando: adb devices")
        return

    # ---------------------------------------------------------
    # PASSO 4: Gerar Dashboard
    # ---------------------------------------------------------
    print("\n[4/5] Gerando dashboard web...")

    dashboard_config = DashboardConfig(
        title="ARTEMIS - BankingApp Test Results",
        results_dir=RESULTS_DIR,
        output_dir=DASHBOARD_DIR,
        trend_days=30,
    )

    dashboard = TestDashboard(dashboard_config)
    dashboard.load_results()
    dashboard_file = dashboard.save_dashboard()

    print(f"  Dashboard gerado: {dashboard_file}")
    print(f"     Abra no navegador: file://{dashboard_file.absolute()}")

    # ---------------------------------------------------------
    # PASSO 5: Resumo final
    # ---------------------------------------------------------
    print("\n[5/5] Resumo da Pipeline")
    print("-" * 50)
    print(f"Teste: {test_spec.name}")
    print(f"ID: {test_spec.id}")
    print(f"Status Final: {result.status.value.upper()}")
    print(f"")
    print(f"Arquivos gerados:")
    print(f"  TestSpec:     {spec_file}")
    print(f"  Appium Code:  {code_file}")
    print(f"  Robot Code:   {robot_file}")
    print(f"  Relatorio:    {result.report_path}")
    print(f"  Dashboard:    {dashboard_file}")
    print(f"")
    print(f"Para ver o dashboard, abra no navegador:")
    print(f"  file://{dashboard_file.absolute()}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())