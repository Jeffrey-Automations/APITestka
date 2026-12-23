"""Run page: write actions or pick files, check them, and run them with the options of ``apitestka run``."""
from __future__ import annotations

import json
from typing import Any, Callable, List, Optional, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.connection.cassette_session import CASSETTE_MODES
from je_api_testka.gui.run_model import (
    NamedDocument,
    RunOptions,
    RunOutcome,
    check_documents,
    read_path,
    read_text,
    run_documents,
)
from je_api_testka.gui.tables import ResultTable, outcome_colour
from je_api_testka.gui.widgets import (
    DIRECTORY,
    ERROR,
    BasePage,
    FileField,
    code_editor,
    plain_button,
    primary_button,
    set_style_property,
    tr,
)
from je_api_testka.runner.suite import SuiteOptions
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.executor.action_executor import ACTION_LIST_KEY

EXAMPLE_ACTIONS: str = """[
  ["AT_test_api_method", {
    "http_method": "get",
    "test_url": "{{base}}/items/1",
    "result_check_dict": {"status_code": 200, "json.id": 1}
  }]
]"""
_MAX_WORKERS: int = 64
#: Style of the summary line by outcome; None while a run is going.
_SUMMARY_STYLES = {None: "", True: "success", False: "server-error"}
_RESULT_COLUMNS = ("result", "detail", "column_status", "column_time_ms")


def outcome_rows(outcome: RunOutcome) -> List[List[str]]:
    """Return the table cells of a run, the failures first."""
    failed = [[tr("failed"), line, "", ""] for line in outcome.failures]
    passed = [[tr("passed"), f"{record['request_method']} {record['request_url']}",
               str(record.get("status_code") or ""), f"{(record.get('request_time_sec') or 0) * 1000:.0f}"]
              for record in outcome.passed]
    return failed + passed


class ExecutorPage(BasePage):
    """Run action files without leaving the GUI."""

    #: Asks the window for the records page.
    records_wanted = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_executor"), tr("executor_help"), parent, scroll=False)
        self.primary = self.run
        self.source_tabs = QTabWidget()
        self.actions_editor = code_editor(EXAMPLE_ACTIONS)
        self.actions_editor.setAccessibleName(tr("write_actions"))
        self.source_tabs.addTab(self.actions_editor, tr("write_actions"))
        self.source_tabs.addTab(self._build_files(), tr("from_disk"))
        self.source_tabs.addTab(self._build_options(), tr("options"))
        upper = QWidget()
        upper_layout = QVBoxLayout(upper)
        upper_layout.setContentsMargins(0, 0, 0, 0)
        upper_layout.addWidget(self.source_tabs, stretch=1)
        self.check_button = plain_button(tr("check_actions"), self.check, tr("check_actions_tip"))
        self.run_button = primary_button(tr("run"), self.run, "Ctrl+Enter")
        self.source_label = QLabel()
        self.source_label.setProperty("role", "muted")
        buttons = QHBoxLayout()
        buttons.addWidget(self.source_label, stretch=1)
        buttons.addWidget(self.check_button)
        buttons.addWidget(self.run_button)
        upper_layout.addLayout(buttons)
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(upper)
        splitter.addWidget(self._build_results())
        splitter.setSizes([330, 330])
        self.body.addWidget(splitter, stretch=1)
        self.file_field.line_edit.textChanged.connect(lambda _text: self._show_source())
        self.dir_field.line_edit.textChanged.connect(lambda _text: self._show_source())
        self._show_source()

    def _build_files(self) -> QWidget:
        panel = QWidget()
        form = QFormLayout(panel)
        form.setContentsMargins(0, 8, 0, 0)
        self.file_field = FileField()
        self.dir_field = FileField(DIRECTORY)
        form.addRow(tr("action_file"), self.file_field)
        form.addRow(tr("action_folder"), self.dir_field)
        return panel

    def _build_options(self) -> QWidget:
        panel = QWidget()
        form = QFormLayout(panel)
        form.setContentsMargins(0, 8, 0, 0)
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText("smoke, login")
        self.untagged_check = QCheckBox(tr("include_untagged"))
        self.workers_spin = QSpinBox()
        self.workers_spin.setRange(1, _MAX_WORKERS)
        self.workers_spin.setMaximumWidth(120)
        self.cassette_field = FileField()
        self.cassette_mode = QComboBox()
        for mode in CASSETTE_MODES:
            self.cassette_mode.addItem(tr(f"cassette_{mode}"), mode)
        form.addRow(tr("only_tags"), self.tags_input)
        form.addRow("", self.untagged_check)
        form.addRow(tr("workers"), self.workers_spin)
        form.addRow(tr("cassette"), self.cassette_field)
        form.addRow(tr("cassette_use"), self.cassette_mode)
        return panel

    def _build_results(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.summary_label = QLabel(tr("not_run_yet"))
        self.records_button = plain_button(tr("open_records"), self.records_wanted.emit)
        row = QHBoxLayout()
        row.addWidget(self.summary_label, stretch=1)
        row.addWidget(self.records_button)
        self.results_table = ResultTable([tr(name) for name in _RESULT_COLUMNS], 1, tr("results_hint"))
        layout.addLayout(row)
        layout.addWidget(self.results_table, stretch=1)
        return panel

    # ---- what to run ----
    def _source(self) -> Tuple[Callable[[str], List[NamedDocument]], str]:
        """The folder or file when one is chosen, else the editor."""
        path = self.file_field.path() or self.dir_field.path()
        return (read_path, path) if path else (read_text, self.actions_editor.toPlainText())

    def _show_source(self) -> None:
        path = self.file_field.path() or self.dir_field.path()
        self.source_label.setText(tr("runs_path").format(path=path) if path else tr("runs_editor"))

    def _documents(self) -> Optional[List[NamedDocument]]:
        read, source = self._source()
        if not self.filled((tr("write_actions"), source.strip())):
            return None
        try:
            return read(source)
        except (APITesterException, OSError, ValueError) as error:
            self.fail(error)
            return None

    def options(self) -> RunOptions:
        """Return what the options tab says."""
        tags = tuple(tag.strip() for tag in self.tags_input.text().split(",") if tag.strip())
        return RunOptions(SuiteOptions(tags, self.untagged_check.isChecked(), self.workers_spin.value()),
                          self.cassette_field.path(), self.cassette_mode.currentData())

    def set_actions(self, actions: Any) -> None:
        """Put ``actions`` in the editor, in place of what is there, and run from it."""
        self.file_field.set_path("")
        self.dir_field.set_path("")
        self.actions_editor.setPlainText(json.dumps(actions, indent=2, ensure_ascii=False))
        self.source_tabs.setCurrentWidget(self.actions_editor)

    def add_action(self, action: list) -> None:
        """Add one action after those in the editor; text that is not a list of actions is left alone."""
        text = self.actions_editor.toPlainText().strip()
        try:
            document = json.loads(text) if text else []
        except ValueError:
            document = None
        actions = document.get(ACTION_LIST_KEY) if isinstance(document, dict) else document
        if not isinstance(actions, list):
            self.fail(tr("editor_not_actions"))
            return
        actions.append(action)
        self.set_actions(document)
        self.notify(tr("action_added").format(count=len(actions)))

    # ---- checking and running ----
    def check(self) -> None:
        """Look for mistakes without sending anything."""
        documents = self._documents()
        if documents is None:
            return
        self.notice.hide()
        problems = check_documents(documents)
        errors = sum(1 for _file, problem in problems if problem.level == "error")
        self.results_table.fill(
            [[tr(f"level_{problem.level}"), f"{file}  {problem.where}: {problem.message}".strip(), "", ""]
             for file, problem in problems],
            [outcome_colour(problem.level != "error", self.palette()) for _file, problem in problems])
        self._summarize(tr("check_result").format(errors=errors, warnings=len(problems) - errors), errors == 0)

    def run(self) -> None:
        """Run what is chosen in the background."""
        if not self.run_button.isEnabled():
            return
        documents, options = self._documents(), self.options()
        if documents is None:
            return
        self._summarize(tr("running"), None)
        self.results_table.fill([])
        self.run_task(lambda: run_documents(documents, options), self._show_outcome, self._show_failure,
                      self.run_button)

    def _summarize(self, text: str, ok: Optional[bool]) -> None:
        self.summary_label.setText(text)
        set_style_property(self.summary_label, "status", _SUMMARY_STYLES[ok])

    def _show_outcome(self, outcome: RunOutcome) -> None:
        failed = len(outcome.failures)
        rows = outcome_rows(outcome)
        self.results_table.fill(rows, [outcome_colour(index >= failed, self.palette()) for index in range(len(rows))])
        self._summarize(tr("run_result").format(actions=outcome.actions, passed=len(outcome.passed), failed=failed),
                        not failed)

    def _show_failure(self, message: str) -> None:
        self._summarize(tr("not_run_yet"), None)
        self.notify(message, ERROR)
