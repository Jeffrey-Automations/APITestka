"""Records page: every request of this session, filtered, inspected, compared and written to a report."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSplitter,
    QWidget,
)

from je_api_testka.cli.run_cli import REPORTS
from je_api_testka.gui.records_model import RECORD_FILTERS, RecordRow, compare_rows, record_rows
from je_api_testka.gui.tables import ResultTable, outcome_colour
from je_api_testka.gui.widgets import (
    ANY_FILTER,
    SAVE_FILE,
    BasePage,
    FileField,
    heading,
    monospace_view,
    plain_button,
    primary_button,
    tr,
)
from je_api_testka.utils.generate_report.report_path import report_path
from je_api_testka.utils.generate_report.report_records import set_report_masking
from je_api_testka.utils.test_record.test_record_class import test_record_instance

COLUMNS = ("result", "column_method", "column_url", "column_status", "column_time_ms")
REPORT_FILES = {"html": "test_report.html", "json": "test_report.json", "xml": "test_report.xml",
                "junit": "junit.xml", "markdown": "test_report.md", "allure": "allure-results"}
#: These writers put successes and failures in files of their own, named after the report.
_SPLIT_REPORTS = ("json", "xml")
_COMPARED: int = 2


def written_report(kind: str, path: str) -> Path:
    """Return the file, or the folder for a report of several files, after it was written to ``path``."""
    target = Path(report_path(path)).resolve()
    return target.parent if kind in _SPLIT_REPORTS else target


class RecordsPage(BasePage):
    """Browse successes and failures together, compare two, clear the record, and write reports."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_records"), tr("records_help"), parent, scroll=False)
        self._shown: List[RecordRow] = []
        self.body.addLayout(self._build_filters())
        self.table = ResultTable([tr(name) for name in COLUMNS], 2, tr("no_records"))
        self.table.itemSelectionChanged.connect(self._show_selection)
        self.detail_view = monospace_view(tr("select_record"))
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.table)
        splitter.addWidget(self.detail_view)
        splitter.setSizes([300, 260])
        self.body.addWidget(splitter, stretch=1)
        self.body.addLayout(self._build_reports())
        set_report_masking(True)
        self.refresh()

    def _build_filters(self) -> QHBoxLayout:
        self.filter_combo = QComboBox()
        for name in RECORD_FILTERS:
            self.filter_combo.addItem(tr(f"show_{name}"), name)
        self.filter_combo.currentIndexChanged.connect(lambda _index: self.refresh())
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(tr("search_records"))
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(lambda _text: self.refresh())
        self.count_label = QLabel()
        self.compare_button = plain_button(tr("compare"), self.compare, tr("compare_tip"))
        self.compare_button.setEnabled(False)
        row = QHBoxLayout()
        row.addWidget(self.filter_combo)
        row.addWidget(self.search_input, stretch=1)
        row.addWidget(self.count_label)
        row.addWidget(self.compare_button)
        row.addWidget(plain_button(tr("refresh"), self.refresh))
        row.addWidget(plain_button(tr("clear_records"), self.ask_to_clear))
        return row

    def _build_reports(self) -> QHBoxLayout:
        self.report_combo = QComboBox()
        for kind in REPORTS:
            self.report_combo.addItem(tr(f"report_{kind}"), kind)
        self.report_field = FileField(SAVE_FILE, ANY_FILTER, REPORT_FILES["html"])
        self.report_field.line_edit.setAccessibleName(tr("report_file"))
        self.report_combo.currentIndexChanged.connect(self._suggest_file)
        self.secrets_check = QCheckBox(tr("show_secrets"))
        self.secrets_check.setToolTip(tr("show_secrets_tip"))
        self.secrets_check.toggled.connect(self._show_secrets)
        self.write_button = primary_button(tr("write_report"), self.write_report)
        row = QHBoxLayout()
        row.addWidget(heading(tr("report")))
        row.addWidget(self.report_combo)
        row.addWidget(self.report_field, stretch=1)
        row.addWidget(self.secrets_check)
        row.addWidget(self.write_button)
        return row

    def refresh(self) -> None:
        """Reload the table from the shared test record."""
        rows = record_rows()
        passed = sum(row.ok for row in rows)
        self.count_label.setText(tr("records_count").format(success=passed, error=len(rows) - passed))
        outcome, text = self.filter_combo.currentData(), self.search_input.text().strip()
        self._shown = [row for row in rows if row.matches(outcome, text)]
        self.table.clearSelection()
        self.table.fill([[tr("passed" if row.ok else "failed"), row.method, row.url, row.status, row.time]
                         for row in self._shown],
                        [outcome_colour(row.ok, self.palette()) for row in self._shown])
        self.detail_view.clear()

    def _selected(self) -> List[RecordRow]:
        return [self._shown[index.row()] for index in self.table.selectionModel().selectedRows()]

    def _show_selection(self) -> None:
        rows = self._selected()
        self.compare_button.setEnabled(len(rows) == _COMPARED)
        if rows:
            self.detail_view.setPlainText(rows[-1].render())

    def compare(self) -> None:
        """Show how the answers of the two selected requests differ."""
        rows = self._selected()
        if len(rows) == _COMPARED:
            self.detail_view.setPlainText(compare_rows(*rows))

    def ask_to_clear(self) -> None:
        """Empty the record after a question; reports, contracts and trends are made from it."""
        answer = QMessageBox.question(self, tr("clear_records"), tr("clear_records_question"))
        if answer == QMessageBox.StandardButton.Yes:
            self.clear_records()

    def clear_records(self) -> None:
        """Empty the shared test record."""
        test_record_instance.clean_record()
        self.refresh()
        self.notify(tr("records_cleared"))

    # ---- reports ----
    def _suggest_file(self, _index: int) -> None:
        if self.report_field.path() in (*REPORT_FILES.values(), ""):
            self.report_field.set_path(REPORT_FILES[self.report_combo.currentData()])

    def _show_secrets(self, shown: bool) -> None:
        set_report_masking(not shown)
        self.refresh()

    def write_report(self) -> None:
        """Write the chosen report."""
        kind, path = self.report_combo.currentData(), self.report_field.path()
        if self.filled((tr("report_file"), path)):
            self.run_task(lambda: REPORTS[kind](path), lambda _result: self._report_written(kind, path),
                          button=self.write_button)

    def _report_written(self, kind: str, path: str) -> None:
        target = written_report(kind, path)
        self.notify(tr("written").format(path=target),
                    action=(tr("open"), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))))
