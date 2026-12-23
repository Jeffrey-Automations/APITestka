"""Tools page: format JSON and XML, compare two JSON documents, create a project folder."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLineEdit, QTabWidget, QVBoxLayout, QWidget

from je_api_testka.gui.diff_viewer import render_side_by_side
from je_api_testka.gui.request_model import parse_json_field
from je_api_testka.gui.widgets import (
    DIRECTORY,
    JSON_FILTER,
    BasePage,
    FileField,
    button_row,
    code_editor,
    form_group,
    monospace_view,
    plain_button,
    primary_button,
    tr,
)
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.project.create_project_structure import create_project_dir
from je_api_testka.utils.xml.xml_file.xml_file import reformat_xml_file

_COLUMN_WIDTH: int = 48


class ToolsPage(BasePage):
    """One tab per tool."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_tools"), tr("tools_help"), parent, scroll=False)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_json(), tr("json_tools"))
        self.tabs.addTab(self._build_compare(), tr("compare_json"))
        self.tabs.addTab(self._build_files(), tr("files_and_projects"))
        self.body.addWidget(self.tabs, stretch=1)

    @staticmethod
    def _tab() -> tuple:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 10, 0, 0)
        return panel, layout

    def _build_json(self) -> QWidget:
        panel, layout = self._tab()
        self.json_input = code_editor('{"a": 1}')
        self.json_input.setAccessibleName(tr("json_tools"))
        layout.addWidget(self.json_input, stretch=1)
        layout.addLayout(button_row([plain_button(tr("read_file"), self.read_json),
                                     plain_button(tr("write_file"), self.write_json),
                                     primary_button(tr("format"), self.format_json)]))
        return panel

    def _build_compare(self) -> QWidget:
        panel, layout = self._tab()
        self.left_input, self.right_input = code_editor(tr("first_document")), code_editor(tr("second_document"))
        inputs = QHBoxLayout()
        inputs.addWidget(self.left_input)
        inputs.addWidget(self.right_input)
        self.diff_view = monospace_view()
        layout.addLayout(inputs, stretch=1)
        layout.addLayout(button_row([primary_button(tr("compare"), self.compare)]))
        layout.addWidget(self.diff_view, stretch=1)
        return panel

    def _build_files(self) -> QWidget:
        panel, layout = self._tab()
        self.project_field = FileField(DIRECTORY)
        self.project_name = QLineEdit("APITestka")
        layout.addWidget(form_group(tr("create_project"), [(tr("folder"), self.project_field),
                                                           (tr("project_name"), self.project_name)],
                                    [primary_button(tr("create"), self.create_project)]))
        self.xml_field = FileField(file_filter="XML (*.xml)")
        layout.addWidget(form_group(tr("xml_tools"), [(tr("xml_file"), self.xml_field)],
                                    [plain_button(tr("reformat_in_place"), self.reformat_xml)]))
        layout.addStretch(1)
        return panel

    def format_json(self) -> None:
        """Indent the JSON in the editor."""
        try:
            content = parse_json_field(self.json_input.toPlainText(), "JSON")
        except ValueError as error:
            self.fail(error)
            return
        if content is not None:
            self.json_input.setPlainText(json.dumps(content, indent=2, ensure_ascii=False))
            self.notice.hide()

    def read_json(self) -> None:
        """Load a file into the editor."""
        path, _selected = QFileDialog.getOpenFileName(self, tr("read_file"), "", JSON_FILTER)
        if not path:
            return
        try:
            self.json_input.setPlainText(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            self.fail(error)

    def write_json(self) -> None:
        """Save the editor as a file; what is not JSON is not saved."""
        path, _selected = QFileDialog.getSaveFileName(self, tr("write_file"), "", JSON_FILTER)
        if not path:
            return
        text = self.json_input.toPlainText()
        try:
            parse_json_field(text, "JSON")
            Path(path).write_text(text, encoding="utf-8")
        except (OSError, ValueError) as error:
            self.fail(error)
            return
        self.notify(tr("written").format(path=path))

    def compare(self) -> None:
        """Show how the two documents differ."""
        try:
            left = parse_json_field(self.left_input.toPlainText(), tr("first_document"))
            right = parse_json_field(self.right_input.toPlainText(), tr("second_document"))
        except ValueError as error:
            self.fail(error)
            return
        self.notice.hide()
        self.diff_view.setPlainText(render_side_by_side(left, right, _COLUMN_WIDTH))

    def reformat_xml(self) -> None:
        """Reformat the chosen XML file in place."""
        path = self.xml_field.path()
        if not self.filled((tr("xml_file"), path)):
            return
        try:
            target = Path(path)
            target.write_text(reformat_xml_file(target.read_text(encoding="utf-8")), encoding="utf-8")
        except (OSError, ValueError, APITesterException) as error:
            self.fail(error)
            return
        self.notify(tr("written").format(path=path))

    def create_project(self) -> None:
        """Create a project folder with keyword and executor templates."""
        folder, name = self.project_field.path(), self.project_name.text().strip()
        if not self.filled((tr("folder"), folder), (tr("project_name"), name)):
            return
        try:
            create_project_dir(project_path=folder, parent_name=name)
        except OSError as error:
            self.fail(error)
            return
        self.notify(tr("project_created").format(name=Path(folder) / name))
