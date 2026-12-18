#!/usr/bin/env python3
"""
Web Server for Artemis Test Automation Pipeline - ARTEMIS

Provides a web UI for:
- Creating and managing test scenarios
- Executing tests with live logs
- Viewing dashboard with test results
- Managing devices
"""

import asyncio
import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

sdk_path = Path(__file__).parent
sys.path.insert(0, str(sdk_path))

from parsers.nl_parser import NLParser, parse_natural_language
from models.test_spec import (
    ActionType, Assertion, AssertionType, DeviceConfig, ElementLocator,
    ExecutionConfig, LocatorStrategy, TestSpec, TestStep, ActionParams,
)
from generators.test_code_generator import TestCodeGenerator, TargetFramework
from executors.test_executor import TestExecutor, TestExecutionResult
from dashboard.dashboard import TestDashboard, DashboardConfig

app = FastAPI(title="Artemis Test Automation Pipeline - ARTEMIS Web UI")

scenarios_db: Dict[str, Dict] = {}
execution_results: Dict[str, TestExecutionResult] = {}

BASE_DIR = Path(__file__).parent.parent.parent
OUTPUT_DIR = BASE_DIR / "pipeline_output"
SCENARIOS_DIR = OUTPUT_DIR / "scenarios"
RESULTS_DIR = OUTPUT_DIR / "test_results"
DASHBOARD_DIR = OUTPUT_DIR / "dashboard"
CODE_DIR = OUTPUT_DIR / "generated_code"

for d in [OUTPUT_DIR, SCENARIOS_DIR, RESULTS_DIR, DASHBOARD_DIR, CODE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Mount static directories for serving reports, screenshots, and dashboard
app.mount("/static/reports", StaticFiles(directory=RESULTS_DIR), name="reports")
app.mount("/static/dashboard", StaticFiles(directory=DASHBOARD_DIR), name="dashboard")
app.mount("/static/code", StaticFiles(directory=CODE_DIR), name="code")


class ScenarioCreate(BaseModel):
    name: str
    description: str = ""
    gherkin: str
    target: str = "mobile"
    framework: str = "appium"
    language: str = "pt-BR"


class ScenarioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    gherkin: Optional[str] = None
    target: Optional[str] = None
    framework: Optional[str] = None


class ExecuteRequest(BaseModel):
    scenario_id: str
    device_serial: Optional[str] = None
    screenshot_on_step: bool = True
    video_recording: bool = False
    timeout: int = 120


class DeviceInfo(BaseModel):
    serial: str
    model: str
    android_version: str
    status: str
    battery: Optional[int] = None


def load_scenarios():
    global scenarios_db
    scenarios_db = {}
    for scenario_file in SCENARIOS_DIR.glob("*.json"):
        try:
            with open(scenario_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                scenarios_db[data["id"]] = data
        except Exception as e:
            print(f"Error loading scenario {scenario_file}: {e}")


def save_scenario(scenario: Dict):
    scenario_file = SCENARIOS_DIR / f"{scenario['id']}.json"
    with open(scenario_file, "w", encoding="utf-8") as f:
        json.dump(scenario, f, indent=2, ensure_ascii=False)
    scenarios_db[scenario["id"]] = scenario


def get_devices() -> List[DeviceInfo]:
    import subprocess
    devices = []
    try:
        result = subprocess.run(["adb", "devices", "-l"], capture_output=True, text=True, timeout=5)
        lines = result.stdout.strip().split("\n")[1:]
        for line in lines:
            if line.strip() and "device" in line:
                parts = line.split()
                serial = parts[0]
                try:
                    model_result = subprocess.run(
                        ["adb", "-s", serial, "shell", "getprop", "ro.product.model"],
                        capture_output=True, text=True, timeout=3
                    )
                    model = model_result.stdout.strip() or "Unknown"
                    version_result = subprocess.run(
                        ["adb", "-s", serial, "shell", "getprop", "ro.build.version.release"],
                        capture_output=True, text=True, timeout=3
                    )
                    version = version_result.stdout.strip() or "Unknown"
                    battery_result = subprocess.run(
                        ["adb", "-s", serial, "shell", "dumpsys", "battery"],
                        capture_output=True, text=True, timeout=3
                    )
                    battery = None
                    for b_line in battery_result.stdout.split("\n"):
                        if "level:" in b_line:
                            battery = int(b_line.split(":")[1].strip())
                            break
                    devices.append(DeviceInfo(
                        serial=serial, model=model, android_version=version,
                        status="online", battery=battery
                    ))
                except Exception:
                    devices.append(DeviceInfo(
                        serial=serial, model="Unknown", android_version="Unknown",
                        status="online"
                    ))
    except Exception as e:
        print(f"Error getting devices: {e}")
    return devices


async def run_pipeline_async(scenario_id: str, device_serial: Optional[str] = None,
                             screenshot_on_step: bool = True, video_recording: bool = False,
                             timeout: int = 120) -> TestExecutionResult:
    scenario = scenarios_db.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    parser = NLParser()
    parse_result = parser.parse(scenario["gherkin"])
    if not parse_result.success:
        raise HTTPException(status_code=400, detail=f"Parse failed: {parse_result.errors}")

    test_spec = parse_result.test_spec
    test_spec.name = scenario["name"]
    test_spec.description = scenario["description"]

    test_spec.device_config = DeviceConfig(
        platform="android", device_name="Android Device", device_serial=device_serial,
    )
    test_spec.execution_config = ExecutionConfig(
        timeout=timeout, screenshot_on_step=screenshot_on_step, video_recording=video_recording,
    )

    frameworks = [
        TargetFramework.APPIUM_PYTHON, TargetFramework.ROBOT_FRAMEWORK,
        TargetFramework.ESPRESSO_KOTLIN, TargetFramework.PYTEST_BDD,
    ]
    for fw in frameworks:
        code = TestCodeGenerator.generate(test_spec=test_spec, framework=fw)
        ext_map = {
            TargetFramework.APPIUM_PYTHON: ".py", TargetFramework.ROBOT_FRAMEWORK: ".robot",
            TargetFramework.ESPRESSO_KOTLIN: ".kt", TargetFramework.PYTEST_BDD: ".feature",
        }
        code_file = CODE_DIR / f"test_{test_spec.id}_{fw.value}{ext_map[fw]}"
        code_file.write_text(code, encoding="utf-8")

    executor = TestExecutor(test_spec=test_spec, output_dir=RESULTS_DIR / test_spec.id)
    result = await executor.execute()
    execution_results[test_spec.id] = result

    dashboard_config = DashboardConfig(
        title="ARTEMIS - Test Results", results_dir=RESULTS_DIR,
        output_dir=DASHBOARD_DIR, trend_days=30,
    )
    dashboard = TestDashboard(dashboard_config)
    dashboard.load_results()
    dashboard.save_dashboard()

    return result


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/api/scenarios")
async def list_scenarios():
    load_scenarios()
    return list(scenarios_db.values())


@app.post("/api/scenarios")
async def create_scenario(scenario: ScenarioCreate):
    scenario_id = str(uuid.uuid4())[:8]
    new_scenario = {
        "id": scenario_id, "name": scenario.name, "description": scenario.description,
        "gherkin": scenario.gherkin, "target": scenario.target,
        "framework": scenario.framework, "language": scenario.language,
        "created_at": datetime.now().isoformat(), "updated_at": datetime.now().isoformat(),
        "last_run": None, "last_status": None,
    }
    save_scenario(new_scenario)
    return new_scenario


@app.get("/api/scenarios/{scenario_id}")
async def get_scenario(scenario_id: str):
    load_scenarios()
    scenario = scenarios_db.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return scenario


@app.put("/api/scenarios/{scenario_id}")
async def update_scenario(scenario_id: str, update: ScenarioUpdate):
    load_scenarios()
    scenario = scenarios_db.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    if update.name is not None: scenario["name"] = update.name
    if update.description is not None: scenario["description"] = update.description
    if update.gherkin is not None: scenario["gherkin"] = update.gherkin
    if update.target is not None: scenario["target"] = update.target
    if update.framework is not None: scenario["framework"] = update.framework
    scenario["updated_at"] = datetime.now().isoformat()
    save_scenario(scenario)
    return scenario


@app.delete("/api/scenarios/{scenario_id}")
async def delete_scenario(scenario_id: str):
    load_scenarios()
    scenario = scenarios_db.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    scenario_file = SCENARIOS_DIR / f"{scenario_id}.json"
    scenario_file.unlink(missing_ok=True)
    del scenarios_db[scenario_id]
    return {"success": True}


@app.post("/api/execute")
async def execute_test(request: ExecuteRequest):
    try:
        result = await run_pipeline_async(
            scenario_id=request.scenario_id, device_serial=request.device_serial,
            screenshot_on_step=request.screenshot_on_step, video_recording=request.video_recording,
            timeout=request.timeout,
        )
        load_scenarios()
        scenario = scenarios_db.get(request.scenario_id)
        if scenario:
            scenario["last_run"] = datetime.now().isoformat()
            scenario["last_status"] = result.status.value
            save_scenario(scenario)
        return {
            "success": result.status.value == "passed", "test_spec_id": result.test_spec_id,
            "test_name": result.test_name, "status": result.status.value,
            "duration_ms": result.duration_ms, "total_steps": result.total_steps,
            "passed_steps": result.passed_steps, "failed_steps": result.failed_steps,
            "success_rate": result.success_rate, "report_path": result.report_path,
            "step_results": [s.to_dict() for s in result.step_results],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/execution/{test_spec_id}")
async def get_execution_result(test_spec_id: str):
    result = execution_results.get(test_spec_id)
    if not result:
        result_dir = RESULTS_DIR / test_spec_id
        json_report = result_dir / "report.json"
        if json_report.exists():
            with open(json_report, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data
        raise HTTPException(status_code=404, detail="Execution result not found")
    return result.to_dict()


@app.get("/api/execution/{test_spec_id}/report")
async def get_execution_report(test_spec_id: str):
    result_dir = RESULTS_DIR / test_spec_id
    report_file = result_dir / "report.html"
    if not report_file.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(report_file, media_type="text/html")


@app.get("/api/execution/{test_spec_id}/screenshots")
async def get_execution_screenshots(test_spec_id: str):
    """List all screenshots for a test execution."""
    result_dir = RESULTS_DIR / test_spec_id
    traces_dir = result_dir / "traces"
    if not traces_dir.exists():
        return {"screenshots": []}

    screenshots = []
    for img_file in sorted(traces_dir.glob("*.png")):
        screenshots.append({
            "name": img_file.name,
            "url": f"/static/reports/{test_spec_id}/traces/{img_file.name}",
            "path": str(img_file)
        })
    return {"test_spec_id": test_spec_id, "screenshots": screenshots}


@app.get("/api/dashboard/stats")
async def get_dashboard_stats():
    dashboard_config = DashboardConfig(results_dir=RESULTS_DIR, output_dir=DASHBOARD_DIR)
    dashboard = TestDashboard(dashboard_config)
    dashboard.load_results()
    return dashboard.get_overall_stats()


@app.get("/api/dashboard/trend")
async def get_dashboard_trend(days: int = 30):
    dashboard_config = DashboardConfig(results_dir=RESULTS_DIR, output_dir=DASHBOARD_DIR, trend_days=days)
    dashboard = TestDashboard(dashboard_config)
    dashboard.load_results()
    trend = dashboard.get_trend_data(days)
    return trend.to_dict()


@app.get("/api/dashboard/breakdown")
async def get_dashboard_breakdown():
    dashboard_config = DashboardConfig(results_dir=RESULTS_DIR, output_dir=DASHBOARD_DIR)
    dashboard = TestDashboard(dashboard_config)
    dashboard.load_results()
    breakdown = dashboard.get_test_breakdown()
    for name, data in breakdown.items():
        data["last_run"] = data["last_run"].isoformat()
    return breakdown


@app.get("/api/dashboard/runs")
async def get_dashboard_runs(limit: int = 20):
    dashboard_config = DashboardConfig(results_dir=RESULTS_DIR, output_dir=DASHBOARD_DIR)
    dashboard = TestDashboard(dashboard_config)
    dashboard.load_results()
    runs = [r.to_dict() for r in dashboard.runs[:limit]]
    return runs


@app.get("/api/devices")
async def list_devices():
    devices = get_devices()
    return [d.dict() for d in devices]


@app.post("/api/devices/refresh")
async def refresh_devices():
    devices = get_devices()
    return [d.dict() for d in devices]


@app.get("/", response_class=HTMLResponse)
async def serve_web_ui():
    web_ui_path = BASE_DIR / "web_ui_mockup.html"
    if web_ui_path.exists():
        return HTMLResponse(web_ui_path.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>Web UI not found</h1><p>web_ui_mockup.html not found</p>")


def main():
    import uvicorn
    load_scenarios()
    print("=" * 60)
    print("Artemis Test Automation Pipeline - ARTEMIS Web UI")
    print("=" * 60)
    print(f"Scenarios dir: {SCENARIOS_DIR}")
    print(f"Results dir:   {RESULTS_DIR}")
    print(f"Dashboard dir: {DASHBOARD_DIR}")
    print(f"Code dir:      {CODE_DIR}")
    print("")
    print("Starting server at http://localhost:8080")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8080)


if __name__ == "__main__":
    main()
