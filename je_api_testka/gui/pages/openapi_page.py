"""OpenAPI page: infer a document from the record, check the tests against one, generate tests."""
from __future__ import annotations

import json
from typing import Any, Optional, Tuple

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QLineEdit, QWidget

from je_api_testka.ai.backend import BACKEND_NAMES, select_ai_backend
from je_api_testka.ai.test_generator import generate_tests_from_openapi
from je_api_testka.contract.commands import read_openapi
from je_api_testka.gui.widgets import (
    SAVE_FILE,
    SPEC_FILTER,
    BasePage,
    FileField,
    form_group,
    monospace_view,
    plain_button,
    primary_button,
    tr,
)
from je_api_testka.spec.openapi_export import export_openapi
from je_api_testka.spec.spec_loop import check_records_against_spec, missing_test_actions
from je_api_testka.utils.test_record.test_record_class import test_record_instance

_PERCENT: int = 100


def spec_check(spec_path: str, min_coverage: float) -> Tuple[str, list]:
    """Compare the test record with a document; return the report and actions for what is untested."""
    spec = read_openapi(spec_path)
    report = check_records_against_spec(list(test_record_instance.test_record_list), spec)
    return report.render_text(min_coverage), missing_test_actions(spec, report)


def generated_tests(spec_path: str, backend: str) -> Tuple[str, list]:
    """Generate test actions for a document with the chosen AI backend; return them as text and as they are."""
    select_ai_backend(backend)
    actions = generate_tests_from_openapi(read_openapi(spec_path))
    return json.dumps(actions, indent=2, ensure_ascii=False), actions


class OpenAPIPage(BasePage):
    """Spec inference, the check of the tests against a document and test generation."""

    #: The actions found or generated, for the run page.
    run_wanted = Signal(list)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_openapi"), tr("openapi_help"), parent)
        self._actions: list = []
        self.spec_field = FileField(file_filter=SPEC_FILTER)
        self.coverage_spin = QDoubleSpinBox()
        self.coverage_spin.setRange(0, _PERCENT)
        self.coverage_spin.setDecimals(0)
        self.coverage_spin.setSuffix(" %")
        self.backend_combo = QComboBox()
        for name in BACKEND_NAMES:
            self.backend_combo.addItem(tr("no_ai") if name == "noop" else name, name)
        self.check_button = primary_button(tr("check_spec"), self.check)
        self.generate_button = plain_button(tr("generate_tests"), self.generate)
        self.body.addWidget(form_group(tr("spec_and_tests"), [
            (tr("openapi_file"), self.spec_field), (tr("min_coverage"), self.coverage_spin),
            (tr("ai_backend"), self.backend_combo),
        ], [self.generate_button, self.check_button]))
        self.title_input = QLineEdit("APITestka Inferred")
        self.export_field = FileField(SAVE_FILE, text="openapi.inferred.json")
        self.export_button = plain_button(tr("write_document"), self.export)
        self.body.addWidget(form_group(tr("infer_openapi"), [
            (tr("title"), self.title_input), (tr("output_file"), self.export_field)], [self.export_button]))
        self.report_view = monospace_view(tr("report_hint"))
        self.report_view.setMinimumHeight(240)
        self.body.addWidget(self.report_view, stretch=1)

    def export(self) -> None:
        """Write the document inferred from the shared test record."""
        output, title = self.export_field.path(), self.title_input.text().strip()
        if self.filled((tr("output_file"), output)):
            self.run_task(lambda: export_openapi(output, title=title),
                          lambda path: self.notify(tr("written").format(path=path)), button=self.export_button)

    def check(self) -> None:
        """Check the document against the shared test record."""
        spec, coverage = self.spec_field.path(), self.coverage_spin.value() / _PERCENT
        if self.filled((tr("openapi_file"), spec)):
            self.run_task(lambda: spec_check(spec, coverage), self._show, button=self.check_button)

    def generate(self) -> None:
        """Generate test actions for the document."""
        spec, backend = self.spec_field.path(), self.backend_combo.currentData()
        if self.filled((tr("openapi_file"), spec)):
            self.run_task(lambda: generated_tests(spec, backend), self._show, button=self.generate_button)

    def _show(self, result: Any) -> None:
        text, self._actions = result
        self.report_view.setPlainText(text)
        if self._actions:
            self.notify(tr("tests_ready").format(count=len(self._actions)),
                        action=(tr("open_in_run"), lambda: self.run_wanted.emit(self._actions)))
