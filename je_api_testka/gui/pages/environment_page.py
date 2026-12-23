"""Environments page: named variable sets that fill ``{{placeholders}}`` in requests and action files."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.gui.env_manager_model import EnvManagerModel
from je_api_testka.gui.tables import PairTable
from je_api_testka.gui.widgets import JSON_FILTER, BasePage, button_row, heading, plain_button, primary_button, tr
from je_api_testka.utils.exception.exceptions import APITesterException


class EnvironmentPage(BasePage):
    """List, edit, activate, import and export environments; ``changed`` fires after every change of the list."""

    changed = Signal()

    def __init__(self, environments: EnvManagerModel, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_environments"), tr("environments_help"), parent, scroll=False)
        self.primary = self.toggle_active
        self._environments = environments
        self._loading = False
        splitter = QSplitter()
        splitter.addWidget(self._build_list())
        splitter.addWidget(self._build_values())
        splitter.setSizes([260, 760])
        splitter.setStretchFactor(1, 1)
        self.body.addWidget(splitter, stretch=1)
        self.reload(environments.active)

    def _build_list(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.env_list = QListWidget()
        self.env_list.setAccessibleName(tr("page_environments"))
        self.env_list.currentItemChanged.connect(lambda *_items: self._show_selected())
        self.env_list.itemActivated.connect(lambda _item: self.toggle_active())
        layout.addWidget(heading(tr("page_environments")))
        layout.addWidget(self.env_list, stretch=1)
        for buttons in (((tr("new"), self._new), (tr("rename"), self._rename), (tr("delete"), self._delete)),
                        ((tr("import"), self._import), (tr("export"), self._export))):
            row = QHBoxLayout()
            for text, handler in buttons:
                row.addWidget(plain_button(text, handler))
            layout.addLayout(row)
        return panel

    def _build_values(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.name_label = heading("")
        self.values_table = PairTable(tr("variable"))
        self.values_table.edited.connect(self._store_values)
        self.activate_button = primary_button(tr("activate"), self.toggle_active, "Ctrl+Enter")
        layout.addWidget(self.name_label)
        layout.addWidget(self.values_table, stretch=1)
        layout.addLayout(button_row([self.activate_button]))
        return panel

    # ---- the list ----
    def reload(self, select: str = "") -> None:
        """Show the environments again, with ``select`` chosen."""
        select = select or self._selected()
        self.env_list.clear()
        for environment in self._environments.list_envs():
            active = environment.name == self._environments.active
            item = QListWidgetItem(f"● {environment.name}" if active else environment.name)
            item.setData(Qt.ItemDataRole.UserRole, environment.name)
            self.env_list.addItem(item)
            if environment.name == select:
                self.env_list.setCurrentItem(item)
        if self.env_list.currentItem() is None:
            self.env_list.setCurrentRow(0)
        self._show_selected()
        self.changed.emit()

    def _selected(self) -> str:
        item = self.env_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else ""

    def _show_selected(self) -> None:
        name = self._selected()
        self._loading = True
        self.name_label.setText(name or tr("no_environments"))
        self.values_table.set_pairs(self._environments.values(name))
        self.values_table.setEnabled(bool(name))
        self.activate_button.setEnabled(bool(name))
        active = bool(name) and name == self._environments.active
        self.activate_button.setText(tr("deactivate" if active else "activate"))
        self._loading = False

    # ---- editing ----
    def _store_values(self) -> None:
        """Every edit counts at once, also in the variables a run sees when the environment is active."""
        name = self._selected()
        if self._loading or not name:
            return
        self._environments.upsert(name, self.values_table.pairs())
        if name == self._environments.active:
            self._activate(name)

    def _ask_name(self, title: str, text: str = "") -> str:
        name, accepted = QInputDialog.getText(self, title, tr("environment_name"), text=text)
        name = name.strip()
        if not accepted or not name or name == text:
            return ""
        if any(env.name == name for env in self._environments.list_envs()):
            self.fail(tr("name_taken").format(name=name))
            return ""
        return name

    def _new(self) -> None:
        name = self._ask_name(tr("new"))
        if name:
            self._environments.upsert(name, {})
            self.reload(name)

    def _rename(self) -> None:
        name = self._selected()
        new_name = self._ask_name(tr("rename"), name) if name else ""
        if new_name:
            self._environments.rename(name, new_name)
            self.reload(new_name)

    def _delete(self) -> None:
        name = self._selected()
        if not name:
            return
        question = tr("delete_question").format(name=name)
        if QMessageBox.question(self, tr("delete"), question) == QMessageBox.StandardButton.Yes:
            self._environments.remove(name)
            self.reload()

    # ---- using ----
    def _activate(self, name: str) -> bool:
        try:
            self._environments.activate(name)
        except APITesterException as error:
            self.fail(error)
            return False
        return True

    def toggle_active(self) -> None:
        """Activate the selected environment, or deactivate the active one."""
        name = self._selected()
        if not name:
            return
        if name == self._environments.active:
            self._environments.deactivate()
            self.notify(tr("environment_deactivated").format(name=name))
        elif self._activate(name):
            self.notify(tr("environment_activated").format(name=name))
        self.reload(name)

    def _import(self) -> None:
        path, _selected = QFileDialog.getOpenFileName(self, tr("import"), "", JSON_FILTER)
        if path:
            self.import_file(path)

    def import_file(self, path: str) -> None:
        """Add the environments of a file: an exported one, or a profile for ``apitestka run --env``."""
        try:
            names = self._environments.import_from_file(path)
        except (OSError, ValueError, TypeError) as error:
            self.fail(error)
            return
        self.reload(names[0] if names else "")
        self.notify(tr("environments_imported").format(names=", ".join(names)))

    def _export(self) -> None:
        name = self._selected()
        if not name:
            return
        path, _selected = QFileDialog.getSaveFileName(self, tr("export"), f"{name}.json", JSON_FILTER)
        if not path:
            return
        try:
            self._environments.export_profile(name, path)
        except OSError as error:
            self.fail(error)
            return
        self.notify(tr("environment_exported").format(path=path))
