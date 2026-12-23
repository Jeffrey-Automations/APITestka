"""Import page: a cURL command, an OpenAPI document, a Postman collection or a HAR recording becomes actions."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.gui.import_model import import_curl, import_file
from je_api_testka.gui.widgets import (
    INFO,
    JSON_FILTER,
    BasePage,
    FileField,
    code_editor,
    heading,
    monospace_view,
    plain_button,
    primary_button,
    tr,
)
from je_api_testka.integrations.postman_import import ImportedActions
from je_api_testka.utils.exception.exceptions import APITesterException

_SOURCE_FILTER: str = "OpenAPI, Postman, HAR (*.json *.yaml *.yml *.har)"


class ImportPage(BasePage):
    """Convert, look at the result, and take it to the run page, the request page or a file."""

    #: The whole list of actions, for the run page.
    run_wanted = Signal(list)
    #: One action, for the request page.
    request_wanted = Signal(list)
    #: The variables of a collection, for the environments page.
    variables_found = Signal(str, dict)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_import"), tr("import_help"), parent, scroll=False)
        self.primary = self.convert
        self._result = ImportedActions()
        self.source_tabs = QTabWidget()
        self.source_tabs.addTab(self._build_file(), tr("import_file"))
        self.curl_input = code_editor("curl -X POST https://api.example.com/items -H 'Accept: application/json' "
                                      "-d '{\"name\": \"pen\"}'")
        self.source_tabs.addTab(self.curl_input, tr("import_curl"))
        self.convert_button = primary_button(tr("convert"), self.convert, "Ctrl+Enter")
        convert_row = QHBoxLayout()
        convert_row.addStretch(1)
        convert_row.addWidget(self.convert_button)
        upper = QWidget()
        upper_layout = QVBoxLayout(upper)
        upper_layout.setContentsMargins(0, 0, 0, 0)
        upper_layout.addWidget(self.source_tabs, stretch=1)
        upper_layout.addLayout(convert_row)
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(upper)
        splitter.addWidget(self._build_result())
        splitter.setSizes([130, 490])
        self.body.addWidget(splitter, stretch=1)
        self._show_buttons()

    def _build_file(self) -> QWidget:
        panel = QWidget()
        form = QFormLayout(panel)
        form.setContentsMargins(0, 8, 0, 0)
        self.file_field = FileField(file_filter=_SOURCE_FILTER)
        self.base_url_input = QLineEdit("{{base}}")
        self.base_url_input.setToolTip(tr("base_url_tip"))
        form.addRow(tr("import_file"), self.file_field)
        form.addRow(tr("base_url"), self.base_url_input)
        return panel

    def _build_result(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.request_list = QListWidget()
        self.request_list.setAccessibleName(tr("requests"))
        self.request_list.currentRowChanged.connect(self._show_action)
        self.preview = monospace_view(tr("import_hint"))
        views = QSplitter()
        views.addWidget(self.request_list)
        views.addWidget(self.preview)
        views.setSizes([380, 640])
        self.run_button = plain_button(tr("open_in_run"), lambda: self.run_wanted.emit(self._result.actions))
        self.request_button = plain_button(tr("open_in_request"), self._open_request)
        self.save_button = plain_button(tr("save_as"), self._save)
        buttons = QHBoxLayout()
        self.result_heading = heading(tr("requests"))
        buttons.addWidget(self.result_heading, stretch=1)
        for button in (self.request_button, self.save_button, self.run_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        layout.addWidget(views, stretch=1)
        return panel

    # ---- converting ----
    def convert(self) -> None:
        """Convert what the open tab holds."""
        if self.source_tabs.currentWidget() is self.curl_input:
            command = self.curl_input.toPlainText()
            if self.filled((tr("import_curl"), command.strip())):
                self._try(lambda: import_curl(command))
            return
        path, base_url = self.file_field.path(), self.base_url_input.text().strip()
        if self.filled((tr("import_file"), path)):
            self.run_task(lambda: import_file(path, base_url), self.show_result, button=self.convert_button)

    def _try(self, read: Any) -> None:
        try:
            result = read()
        except APITesterException as error:
            self.fail(error)
            return
        self.show_result(result)

    def show_result(self, result: ImportedActions) -> None:
        """List the requests, and say what was left out and which variables are still needed."""
        self._result = result
        self.request_list.clear()
        for _command, options in result.actions:
            self.request_list.addItem(f"{options['http_method'].upper()}  {options['test_url']}")
        self.request_list.setCurrentRow(0)
        self.result_heading.setText(tr("requests_count").format(count=len(result.actions)))
        self._show_buttons()
        lines = [tr("imported").format(count=len(result.actions)), *result.notes]
        if result.unset_variables:
            lines.append(tr("variables_needed").format(names=", ".join(result.unset_variables)))
        action = (tr("variables_to_environment"), self._hand_over_variables) if result.variables else None
        self.notify("\n".join(lines), INFO if result.notes or result.unset_variables else "success", action)

    def _hand_over_variables(self) -> None:
        values: Dict[str, Any] = {**self._result.variables, **dict.fromkeys(self._result.unset_variables, "")}
        self.variables_found.emit(tr("imported_environment"), values)

    # ---- the result ----
    def _show_buttons(self) -> None:
        for button in (self.run_button, self.request_button, self.save_button):
            button.setEnabled(bool(self._result.actions))

    def _show_action(self, row: int) -> None:
        if 0 <= row < len(self._result.actions):
            self.preview.setPlainText(json.dumps(self._result.actions[row], indent=2, ensure_ascii=False))

    def _open_request(self) -> None:
        self.request_wanted.emit(self._result.actions[max(self.request_list.currentRow(), 0)])

    def _save(self) -> None:
        path, _selected = QFileDialog.getSaveFileName(self, tr("save_as"), "imported.json", JSON_FILTER)
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as target:
                json.dump(self._result.actions, target, indent=2, ensure_ascii=False)
        except OSError as error:
            self.fail(error)
            return
        self.notify(tr("written").format(path=path))
