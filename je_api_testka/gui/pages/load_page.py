"""Load test page: run APITestka requests as a LoadDensity load test."""
from __future__ import annotations

import json
from typing import Any, Optional

from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QLineEdit, QSpinBox, QWidget

from je_api_testka.gui.widgets import (
    ERROR,
    SUCCESS,
    BasePage,
    FileField,
    form_group,
    monospace_view,
    primary_button,
    tr,
)
from je_api_testka.integrations.load_density import LOAD_USERS, TASK_MODES, LoadProfile, build_load_test
from je_api_testka.integrations.load_density_commands import load_plan
from je_api_testka.integrations.load_density_runner import LoadThresholds, run_load_test

_MAX_USERS: int = 100000
_MAX_SECONDS: int = 86400
_MAX_P95_MS: float = 600000.0
_PERCENT: int = 100


def load_test(action_file: str, profile: LoadProfile, thresholds: LoadThresholds, python: str = "") -> dict:
    """Run the load test (action file, or the shared test record) and return the result."""
    plan = load_plan(action_file or None)
    result = run_load_test(build_load_test(plan.tasks, profile), thresholds, python=python or None)
    return {**result.to_dict(), "skipped": plan.skipped}


def load_headline(result: dict) -> str:
    """One line with the figures that matter."""
    totals = result["summary"].get("totals") or {}
    p95 = (result["summary"].get("latency_overall") or {}).get("p95_ms") or 0
    line = tr("load_result").format(requests=totals.get("requests", 0), p95=p95,
                                    failed=float(totals.get("failure_rate") or 0) * _PERCENT)
    return " · ".join([line, *result["problems"]])


def _spin(maximum: int, value: int) -> QSpinBox:
    spin = QSpinBox()
    spin.setRange(1, maximum)
    spin.setValue(value)
    return spin


class LoadPage(BasePage):
    """Profile, limits and the interpreter that has LoadDensity installed."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_load"), tr("load_help"), parent)
        self.primary = self.run_load
        self.actions_field = FileField()
        self.user_combo = QComboBox()
        for user in LOAD_USERS:
            self.user_combo.addItem(user, user)
        self.mode_combo = QComboBox()
        for mode in TASK_MODES:
            self.mode_combo.addItem(tr(f"mode_{mode}"), mode)
        self.users_spin = _spin(_MAX_USERS, 10)
        self.spawn_spin = _spin(_MAX_USERS, 5)
        self.time_spin = _spin(_MAX_SECONDS, 30)
        self.failure_spin = QDoubleSpinBox()
        self.failure_spin.setRange(0, _PERCENT)
        self.failure_spin.setSuffix(" %")
        self.failure_spin.setValue(_PERCENT)
        self.p95_spin = QDoubleSpinBox()
        self.p95_spin.setRange(0.0, _MAX_P95_MS)
        self.p95_spin.setSpecialValueText(tr("no_limit"))
        self.p95_spin.setSuffix(" ms")
        self.python_input = QLineEdit()
        self.python_input.setPlaceholderText(tr("python_placeholder"))
        self.run_button = primary_button(tr("run_load_test"), self.run_load)
        self.body.addWidget(form_group(tr("load_profile"), [
            (tr("action_file_or_records"), self.actions_field), (tr("load_user"), self.user_combo),
            (tr("users"), self.users_spin), (tr("spawn_rate"), self.spawn_spin), (tr("seconds"), self.time_spin),
            (tr("task_mode"), self.mode_combo), (tr("max_failure_rate"), self.failure_spin),
            (tr("max_p95_ms"), self.p95_spin), (tr("python"), self.python_input),
        ], [self.run_button]))
        self.result_view = monospace_view(tr("report_hint"))
        self.result_view.setMinimumHeight(220)
        self.body.addWidget(self.result_view, stretch=1)

    def run_load(self) -> None:
        """Run the load test in the background and show LoadDensity's summary."""
        if not self.run_button.isEnabled():
            return
        profile = LoadProfile(self.user_combo.currentData(), self.users_spin.value(), self.spawn_spin.value(),
                              self.time_spin.value(), self.mode_combo.currentData())
        thresholds = LoadThresholds(self.failure_spin.value() / _PERCENT, self.p95_spin.value() or None)
        action_file, python = self.actions_field.path(), self.python_input.text().strip()
        self.run_task(lambda: load_test(action_file, profile, thresholds, python), self._show, button=self.run_button)

    def _show(self, result: Any) -> None:
        self.result_view.setPlainText(json.dumps(result, indent=2, ensure_ascii=False))
        self.notify(load_headline(result), SUCCESS if result["ok"] else ERROR)
