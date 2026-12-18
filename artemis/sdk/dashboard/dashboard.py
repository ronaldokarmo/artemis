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

"""Dashboard Generator for ARTEMIS Test Automation Pipeline.

Generates interactive HTML dashboard with test results, trends, and statistics.
"""

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict
import importlib.util

# Import types directly from file to avoid upstream artemis package conflict
sdk_types_path = Path(__file__).parent.parent / "types" / "__init__.py"
spec = importlib.util.spec_from_file_location("types", sdk_types_path)
types_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(types_module)

TestExecutionResult = types_module.TestExecutionResult
ExecutionStatus = types_module.ExecutionStatus
DashboardConfig = types_module.DashboardConfig


@dataclass
class DashboardStats:
    """Overall dashboard statistics."""
    total_runs: int = 0
    passed_runs: int = 0
    failed_runs: int = 0
    skipped_runs: int = 0
    success_rate: float = 0.0
    avg_duration_ms: float = 0.0
    total_steps: int = 0
    passed_steps: int = 0
    failed_steps: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TrendDataPoint:
    """Single data point for trend chart."""
    date: str
    runs: int
    passed: int
    failed: int
    success_rate: float
    avg_duration_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TestBreakdown:
    """Breakdown of a single test."""
    test_name: str
    test_spec_id: str
    runs: int
    passed: int
    failed: int
    success_rate: float
    avg_duration_ms: float
    last_run: Optional[datetime]
    last_status: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RunSummary:
    """Summary of a single test run."""
    test_spec_id: str
    test_name: str
    status: str
    duration_ms: float
    total_steps: int
    passed_steps: int
    failed_steps: int
    success_rate: float
    started_at: str
    device_serial: Optional[str]
    report_path: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TestDashboard:
    """Generates interactive HTML dashboard from test results."""

    def __init__(self, config: DashboardConfig):
        self.config = config
        self.results_dir = Path(config.results_dir)
        self.output_dir = Path(config.output_dir)
        self.runs: List[RunSummary] = []
        self.test_breakdown: Dict[str, TestBreakdown] = {}
        self.trend_data: List[TrendDataPoint] = []
        self.overall_stats = DashboardStats()

    def load_results(self) -> None:
        """Load all test results from results directory."""
        self.runs = []
        self.test_breakdown = {}

        if not self.results_dir.exists():
            return

        # Find all result directories
        for result_dir in self.results_dir.iterdir():
            if not result_dir.is_dir():
                continue

            report_file = result_dir / "report.json"
            if not report_file.exists():
                continue

            try:
                with open(report_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                run = RunSummary(
                    test_spec_id=data.get("test_spec_id", ""),
                    test_name=data.get("test_name", "Unknown"),
                    status=data.get("status", "unknown"),
                    duration_ms=data.get("duration_ms", 0),
                    total_steps=data.get("total_steps", 0),
                    passed_steps=data.get("passed_steps", 0),
                    failed_steps=data.get("failed_steps", 0),
                    success_rate=data.get("success_rate", 0),
                    started_at=data.get("started_at", ""),
                    device_serial=data.get("device_serial"),
                    report_path=str(result_dir / "report.html"),
                )
                self.runs.append(run)

                # Update test breakdown
                self._update_breakdown(run)

            except Exception as e:
                print(f"Error loading {report_file}: {e}")

        # Sort runs by start time (newest first)
        self.runs.sort(key=lambda r: r.started_at, reverse=True)

        # Calculate overall stats
        self._calculate_overall_stats()

        # Generate trend data
        self._generate_trend_data()

    def _update_breakdown(self, run: RunSummary):
        """Update test breakdown with a run."""
        key = run.test_spec_id

        if key not in self.test_breakdown:
            self.test_breakdown[key] = TestBreakdown(
                test_name=run.test_name,
                test_spec_id=key,
                runs=0,
                passed=0,
                failed=0,
                success_rate=0.0,
                avg_duration_ms=0.0,
                last_run=None,
                last_status=None,
            )

        breakdown = self.test_breakdown[key]
        breakdown.runs += 1

        if run.status == "passed":
            breakdown.passed += 1
        elif run.status == "failed":
            breakdown.failed += 1

        breakdown.success_rate = breakdown.passed / breakdown.runs if breakdown.runs > 0 else 0

        # Update average duration
        total_duration = breakdown.avg_duration_ms * (breakdown.runs - 1) + run.duration_ms
        breakdown.avg_duration_ms = total_duration / breakdown.runs

        # Update last run
        try:
            run_date = datetime.fromisoformat(run.started_at.replace('Z', '+00:00'))
            if breakdown.last_run is None or run_date > breakdown.last_run:
                breakdown.last_run = run_date
                breakdown.last_status = run.status
        except Exception:
            pass

    def _calculate_overall_stats(self):
        """Calculate overall dashboard statistics."""
        self.overall_stats = DashboardStats()

        if not self.runs:
            return

        self.overall_stats.total_runs = len(self.runs)
        self.overall_stats.passed_runs = sum(1 for r in self.runs if r.status == "passed")
        self.overall_stats.failed_runs = sum(1 for r in self.runs if r.status == "failed")
        self.overall_stats.skipped_runs = sum(1 for r in self.runs if r.status == "skipped")

        if self.overall_stats.total_runs > 0:
            self.overall_stats.success_rate = self.overall_stats.passed_runs / self.overall_stats.total_runs

        total_duration = sum(r.duration_ms for r in self.runs)
        self.overall_stats.avg_duration_ms = total_duration / len(self.runs)

        self.overall_stats.total_steps = sum(r.total_steps for r in self.runs)
        self.overall_stats.passed_steps = sum(r.passed_steps for r in self.runs)
        self.overall_stats.failed_steps = sum(r.failed_steps for r in self.runs)

    def _generate_trend_data(self):
        """Generate trend data for the last N days."""
        self.trend_data = []

        if not self.runs:
            return

        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=self.config.trend_days)

        # Group runs by date
        runs_by_date: Dict[str, List[RunSummary]] = {}

        for run in self.runs:
            try:
                run_date = datetime.fromisoformat(run.started_at.replace('Z', '+00:00')).date()
                date_str = run_date.isoformat()
                if date_str not in runs_by_date:
                    runs_by_date[date_str] = []
                runs_by_date[date_str].append(run)
            except Exception:
                continue

        # Generate data points for each day
        current_date = start_date
        while current_date <= end_date:
            date_str = current_date.isoformat()
            day_runs = runs_by_date.get(date_str, [])

            if day_runs:
                passed = sum(1 for r in day_runs if r.status == "passed")
                failed = sum(1 for r in day_runs if r.status == "failed")
                total = len(day_runs)
                success_rate = passed / total if total > 0 else 0
                avg_duration = sum(r.duration_ms for r in day_runs) / total
            else:
                passed = failed = total = 0
                success_rate = 0
                avg_duration = 0

            self.trend_data.append(TrendDataPoint(
                date=date_str,
                runs=total,
                passed=passed,
                failed=failed,
                success_rate=success_rate,
                avg_duration_ms=avg_duration,
            ))

            current_date += timedelta(days=1)

    def get_overall_stats(self) -> Dict[str, Any]:
        """Get overall statistics as dictionary."""
        return self.overall_stats.to_dict()

    def get_trend_data(self, days: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get trend data as list of dictionaries."""
        days = days or self.config.trend_days
        return [d.to_dict() for d in self.trend_data[-days:]]

    def get_test_breakdown(self) -> Dict[str, Dict[str, Any]]:
        """Get test breakdown as dictionary."""
        result = {}
        for key, breakdown in self.test_breakdown.items():
            result[key] = breakdown.to_dict()
            # Convert datetime to string
            if result[key].get("last_run"):
                if isinstance(result[key]["last_run"], datetime):
                    result[key]["last_run"] = result[key]["last_run"].isoformat()
        return result

    def get_recent_runs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent runs as list of dictionaries."""
        return [r.to_dict() for r in self.runs[:limit]]

    def save_dashboard(self) -> Path:
        """Save dashboard as HTML file."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        html_content = self._generate_html()

        output_file = self.output_dir / "index.html"
        output_file.write_text(html_content, encoding="utf-8")

        # Also save data as JSON for API access
        data_file = self.output_dir / "dashboard_data.json"
        data = {
            "generated_at": datetime.now().isoformat(),
            "overall_stats": self.get_overall_stats(),
            "trend_data": self.get_trend_data(),
            "test_breakdown": self.get_test_breakdown(),
            "recent_runs": self.get_recent_runs(),
        }
        data_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        return output_file

    def _generate_html(self) -> str:
        """Generate HTML dashboard."""
        stats = self.get_overall_stats()
        trend = self.get_trend_data()
        breakdown = self.get_test_breakdown()
        recent_runs = self.get_recent_runs(self.config.max_runs_displayed)

        # Prepare data for JavaScript
        trend_json = json.dumps(trend, ensure_ascii=False)
        breakdown_json = json.dumps(breakdown, ensure_ascii=False)
        runs_json = json.dumps(recent_runs, ensure_ascii=False)

        html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.config.title}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {{ font-family: 'Inter', sans-serif; }}
        .chart-container {{ position: relative; height: 300px; }}
        .stat-card {{ transition: transform 0.2s, box-shadow 0.2s; }}
        .stat-card:hover {{ transform: translateY(-2px); box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1); }}
        .status-badge {{ display: inline-flex; align-items: center; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 600; }}
        .status-passed {{ background-color: #dcfce7; color: #166534; }}
        .status-failed {{ background-color: #fee2e2; color: #991b1b; }}
        .status-skipped {{ background-color: #fef3c7; color: #92400e; }}
        .status-error {{ background-color: #fecaca; color: #7f1d1d; }}
        .table-row {{ transition: background-color 0.15s; }}
        .table-row:hover {{ background-color: #f9fafb; }}
        @media (prefers-color-scheme: dark) {{
            .table-row:hover {{ background-color: #1f2937; }}
        }}
    </style>
</head>
<body class="bg-gray-50 dark:bg-gray-900 min-h-screen">
    <div class="container mx-auto px-4 py-8">
        <!-- Header -->
        <header class="mb-8">
            <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <div>
                    <h1 class="text-3xl font-bold text-gray-900 dark:text-white">{self.config.title}</h1>
                    <p class="text-gray-600 dark:text-gray-400 mt-1">Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                </div>
                <button onclick="location.reload()" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
                    Atualizar Dashboard
                </button>
            </div>
        </header>

        <!-- Statistics Cards -->
        <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-100 dark:border-gray-700">
                <div class="flex items-center justify-between">
                    <div>
                        <p class="text-sm font-medium text-gray-500 dark:text-gray-400">Total de Execuções</p>
                        <p class="text-3xl font-bold text-gray-900 dark:text-white mt-1">{stats['total_runs']}</p>
                    </div>
                    <div class="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 rounded-xl flex items-center justify-center">
                        <svg class="w-6 h-6 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"></path>
                        </svg>
                    </div>
                </div>
            </div>

            <div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-100 dark:border-gray-700">
                <div class="flex items-center justify-between">
                    <div>
                        <p class="text-sm font-medium text-gray-500 dark:text-gray-400">Taxa de Sucesso</p>
                        <p class="text-3xl font-bold text-green-600 dark:text-green-400 mt-1">{stats['success_rate']:.1%}</p>
                    </div>
                    <div class="w-12 h-12 bg-green-100 dark:bg-green-900/30 rounded-xl flex items-center justify-center">
                        <svg class="w-6 h-6 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                        </svg>
                    </div>
                </div>
            </div>

            <div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-100 dark:border-gray-700">
                <div class="flex items-center justify-between">
                    <div>
                        <p class="text-sm font-medium text-gray-500 dark:text-gray-400">Duração Média</p>
                        <p class="text-3xl font-bold text-gray-900 dark:text-white mt-1">{self._format_duration(stats['avg_duration_ms'])}</p>
                    </div>
                    <div class="w-12 h-12 bg-purple-100 dark:bg-purple-900/30 rounded-xl flex items-center justify-center">
                        <svg class="w-6 h-6 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                        </svg>
                    </div>
                </div>
            </div>

            <div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-100 dark:border-gray-700">
                <div class="flex items-center justify-between">
                    <div>
                        <p class="text-sm font-medium text-gray-500 dark:text-gray-400">Total de Passos</p>
                        <p class="text-3xl font-bold text-gray-900 dark:text-white mt-1">{stats['total_steps']}</p>
                    </div>
                    <div class="w-12 h-12 bg-orange-100 dark:bg-orange-900/30 rounded-xl flex items-center justify-center">
                        <svg class="w-6 h-6 text-orange-600 dark:text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"></path>
                        </svg>
                    </div>
                </div>
            </div>
        </section>

        <!-- Charts Row -->
        <section class="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            <!-- Success Rate Trend -->
            <div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-100 dark:border-gray-700">
                <h2 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">Tendência de Sucesso ({self.config.trend_days} dias)</h2>
                <div class="chart-container">
                    <canvas id="trendChart"></canvas>
                </div>
            </div>

            <!-- Duration Trend -->
            <div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm p-6 border border-gray-100 dark:border-gray-700">
                <h2 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">Duração Média ({self.config.trend_days} dias)</h2>
                <div class="chart-container">
                    <canvas id="durationChart"></canvas>
                </div>
            </div>
        </section>

        <!-- Test Breakdown Table -->
        <section class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-100 dark:border-gray-700 overflow-hidden mb-8">
            <div class="p-6 border-b border-gray-100 dark:border-gray-700">
                <h2 class="text-lg font-semibold text-gray-900 dark:text-white">Detalhamento por Teste</h2>
            </div>
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead class="bg-gray-50 dark:bg-gray-900">
                        <tr>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Teste</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Execuções</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Passaram</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Falharam</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Taxa Sucesso</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Duração Média</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Última Execução</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Ações</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-100 dark:divide-gray-700" id="breakdownTable">
        """

        for key, test in breakdown.items():
            last_run_str = ""
            if test.get("last_run"):
                try:
                    dt = datetime.fromisoformat(test["last_run"].replace('Z', '+00:00'))
                    last_run_str = dt.strftime('%d/%m/%Y %H:%M')
                except Exception:
                    last_run_str = test["last_run"]

            last_status = test.get("last_status", "")
            status_class = f"status-{last_status}" if last_status else ""

            html += f"""
                        <tr class="table-row">
                            <td class="px-6 py-4 whitespace-nowrap">
                                <div class="font-medium text-gray-900 dark:text-white">{test['test_name']}</div>
                                <div class="text-sm text-gray-500 dark:text-gray-400">{key}</div>
                            </td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-900 dark:text-white">{test['runs']}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-green-600 dark:text-green-400">{test['passed']}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-red-600 dark:text-red-400">{test['failed']}</td>
                            <td class="px-6 py-4 whitespace-nowrap">
                                <span class="font-medium {'text-green-600 dark:text-green-400' if test['success_rate'] > 0.5 else 'text-red-600 dark:text-red-400'}">{test['success_rate']:.1%}</span>
                            </td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-900 dark:text-white">{self._format_duration(test['avg_duration_ms'])}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-500 dark:text-gray-400">{last_run_str}</td>
                            <td class="px-6 py-4 whitespace-nowrap">
                                <span class="status-badge {status_class}">{last_status or '-'}</span>
                                <a href="{next((r['report_path'] for r in recent_runs if r['test_spec_id'] == key), '#')}" class="ml-2 text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300" target="_blank">Ver Relatório</a>
                            </td>
                        </tr>
            """

        html += f"""
                    </tbody>
                </table>
            </div>
        </section>

        <!-- Recent Runs Table -->
        <section class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-100 dark:border-gray-700 overflow-hidden">
            <div class="p-6 border-b border-gray-100 dark:border-gray-700">
                <h2 class="text-lg font-semibold text-gray-900 dark:text-white">Execuções Recentes</h2>
            </div>
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead class="bg-gray-50 dark:bg-gray-900">
                        <tr>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Teste</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Status</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Duração</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Passos</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Iniciado em</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Device</th>
                            <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Relatório</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-100 dark:divide-gray-700" id="runsTable">
        """

        for run in recent_runs:
            status_class = f"status-{run['status']}"
            try:
                started = datetime.fromisoformat(run['started_at'].replace('Z', '+00:00'))
                started_str = started.strftime('%d/%m/%Y %H:%M:%S')
            except Exception:
                started_str = run['started_at']

            html += f"""
                        <tr class="table-row">
                            <td class="px-6 py-4 whitespace-nowrap">
                                <div class="font-medium text-gray-900 dark:text-white">{run['test_name']}</div>
                                <div class="text-sm text-gray-500 dark:text-gray-400">{run['test_spec_id']}</div>
                            </td>
                            <td class="px-6 py-4 whitespace-nowrap">
                                <span class="status-badge {status_class}">{run['status'].upper()}</span>
                            </td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-900 dark:text-white">{self._format_duration(run['duration_ms'])}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-900 dark:text-white">{run['passed_steps']}/{run['total_steps']}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-500 dark:text-gray-400">{started_str}</td>
                            <td class="px-6 py-4 whitespace-nowrap text-gray-500 dark:text-gray-400">{run['device_serial'] or '-'}</td>
                            <td class="px-6 py-4 whitespace-nowrap">
                                <a href="{run['report_path'] or '#'}" class="text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300" target="_blank">Ver</a>
                            </td>
                        </tr>
            """

        html += f"""
                    </tbody>
                </table>
            </div>
        </section>
    </div>

    <script>
        // Chart data
        const trendData = {trend_json};
        const breakdownData = {breakdown_json};
        const runsData = {runs_json};

        // Success Rate Trend Chart
        const trendCtx = document.getElementById('trendChart').getContext('2d');
        new Chart(trendCtx, {{
            type: 'line',
            data: {{
                labels: trendData.map(d => d.date),
                datasets: [
                    {{
                        label: 'Taxa de Sucesso',
                        data: trendData.map(d => d.success_rate * 100),
                        borderColor: 'rgb(34, 197, 94)',
                        backgroundColor: 'rgba(34, 197, 94, 0.1)',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                    }},
                    {{
                        label: 'Execuções',
                        data: trendData.map(d => d.runs),
                        borderColor: 'rgb(59, 130, 246)',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        fill: false,
                        tension: 0.4,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        yAxisID: 'y1',
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{
                    mode: 'index',
                    intersect: false,
                }},
                scales: {{
                    y: {{
                        type: 'linear',
                        display: true,
                        position: 'left',
                        min: 0,
                        max: 100,
                        title: {{
                            display: true,
                            text: 'Taxa de Sucesso (%)'
                        }},
                        ticks: {{
                            callback: function(value) {{ return value + '%'; }}
                        }}
                    }},
                    y1: {{
                        type: 'linear',
                        display: true,
                        position: 'right',
                        min: 0,
                        title: {{
                            display: true,
                            text: 'Número de Execuções'
                        }},
                        grid: {{
                            drawOnChartArea: false,
                        }},
                    }},
                }},
                plugins: {{
                    legend: {{
                        position: 'top',
                    }},
                    tooltip: {{
                        callbacks: {{
                            label: function(context) {{
                                if (context.datasetIndex === 0) {{
                                    return context.dataset.label + ': ' + context.parsed.y.toFixed(1) + '%';
                                }}
                                return context.dataset.label + ': ' + context.parsed.y;
                            }}
                        }}
                    }}
                }}
            }}
        }});

        // Duration Trend Chart
        const durationCtx = document.getElementById('durationChart').getContext('2d');
        new Chart(durationCtx, {{
            type: 'bar',
            data: {{
                labels: trendData.map(d => d.date),
                datasets: [
                    {{
                        label: 'Duração Média (ms)',
                        data: trendData.map(d => d.avg_duration_ms),
                        backgroundColor: 'rgba(168, 85, 247, 0.8)',
                        borderColor: 'rgb(168, 85, 247)',
                        borderWidth: 1,
                        borderRadius: 4,
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    y: {{
                        beginAtZero: true,
                        title: {{
                            display: true,
                            text: 'Duração (ms)'
                        }}
                    }}
                }},
                plugins: {{
                    legend: {{
                        display: false,
                    }}
                }}
            }}
        }});

        // Auto-refresh if configured
        {f'setInterval(() => location.reload(), {self.config.auto_refresh_seconds * 1000});' if self.config.auto_refresh_seconds else ''}
    </script>
</body>
</html>
        """

        return html

    def _format_duration(self, ms: float) -> str:
        """Format duration in milliseconds to human-readable string."""
        if ms < 1000:
            return f"{ms:.0f}ms"
        elif ms < 60000:
            return f"{ms / 1000:.1f}s"
        else:
            minutes = int(ms / 60000)
            seconds = (ms % 60000) / 1000
            return f"{minutes}m {seconds:.0f}s"


def generate_dashboard(config: DashboardConfig) -> Path:
    """Convenience function to generate dashboard."""
    dashboard = TestDashboard(config)
    dashboard.load_results()
    return dashboard.save_dashboard()