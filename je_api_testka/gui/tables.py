"""
The tables of the GUI.

:class:`PairTable` edits names and values, :class:`CheckTable` the checks of a response. An :class:`EditTable`
always ends with an empty row to type in, and a row that is emptied goes away. :class:`ResultTable` shows results.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QKeySequence, QPainter, QPaintEvent, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from je_api_testka.data.env_profile import is_env_reference
from je_api_testka.gui.check_model import CHECK_OPERATORS, CheckRow
from je_api_testka.gui.widgets import tr

_VALUE_ROLE = Qt.ItemDataRole.UserRole
_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
_ROW_HEIGHT: int = 30
_CONDITION_WIDTH: int = 170
_HALF_LIGHTNESS: int = 128
#: By outcome and dark background.
_OUTCOME_COLOURS = {(True, False): "#1a7f37", (False, False): "#cf222e",
                    (True, True): "#3fb950", (False, True): "#ff7b72"}


def outcome_colour(ok: bool, palette: QPalette) -> str:
    """The colour of a passed or failed result that reads well on ``palette``."""
    dark = palette.color(QPalette.ColorRole.Base).lightness() < _HALF_LIGHTNESS
    return _OUTCOME_COLOURS[(ok, dark)]


def split_pairs(text: str) -> Dict[str, str]:
    """Read pasted lines of ``name: value`` or ``name=value``; other lines are left out."""
    pairs = {}
    for line in text.splitlines():
        mark = min((line.find(sign) for sign in ":=" if sign in line), default=-1)
        if mark > 0:
            pairs[line[:mark].strip()] = line[mark + 1:].strip()
    return pairs


class EditTable(QTableWidget):
    """An editable table that ends with an empty row and drops the rows that are emptied."""

    edited = Signal()

    def __init__(self, titles: Sequence[str], parent: Optional[QWidget] = None) -> None:
        super().__init__(0, len(titles), parent)
        self.setHorizontalHeaderLabels(list(titles))
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(_ROW_HEIGHT)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setDefaultAlignment(_LEFT)
        self.horizontalHeader().setHighlightSections(False)
        trigger = QAbstractItemView.EditTrigger
        self.setEditTriggers(trigger.DoubleClicked | trigger.SelectedClicked | trigger.EditKeyPressed
                             | trigger.AnyKeyPressed)
        self._changing = False
        self.cellChanged.connect(self._on_cell_changed)

    def text(self, row: int, column: int) -> str:
        """Return a cell's text."""
        item = self.item(row, column)
        return item.text() if item is not None else ""

    def _is_empty(self, row: int) -> bool:
        return not any(self.text(row, column).strip() for column in range(self.columnCount()))

    def _add_row(self) -> None:
        self.insertRow(self.rowCount())

    def _on_cell_changed(self, _row: int, _column: int) -> None:
        if not self._changing:
            self.tidy()
            self.edited.emit()

    def tidy(self) -> None:
        """Leave exactly one empty row, the last."""
        self._changing = True
        for row in reversed(range(self.rowCount())):
            if self._is_empty(row) and row != self.currentRow():
                self.removeRow(row)
        if not self.rowCount() or not self._is_empty(self.rowCount() - 1):
            self._add_row()
        self._changing = False

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Delete removes the selected rows."""
        if event.key() == Qt.Key.Key_Delete and self.selectedIndexes():
            for row in sorted({index.row() for index in self.selectedIndexes()}, reverse=True):
                self.removeRow(row)
            self.tidy()
            self.edited.emit()
            return
        super().keyPressEvent(event)


class PairTable(EditTable):
    """
    Names and values. A value that is not text, such as a number in a profile, keeps its type until it is edited.

    :param repeat: a name may be there several times; its values become a list, as query parameters allow.
    """

    def __init__(self, name_title: str = "", value_title: str = "", *, repeat: bool = False,
                 parent: Optional[QWidget] = None) -> None:
        super().__init__([name_title or tr("name"), value_title or tr("value")], parent)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.setColumnWidth(0, 220)
        self._repeat = repeat
        self.setToolTip(tr("pairs_tip"))
        self.tidy()

    def _value(self, row: int) -> Any:
        text = self.text(row, 1)
        item = self.item(row, 1)
        kept = item.data(_VALUE_ROLE) if item is not None else None
        if kept is not None and self.shown(json.loads(kept)) == text:
            return json.loads(kept)
        try:
            parsed = json.loads(text)
        except ValueError:
            return text
        return parsed if is_env_reference(parsed) else text

    @staticmethod
    def shown(value: Any) -> str:
        """Return the text a value is edited as."""
        return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)

    def pairs(self) -> Dict[str, Any]:
        """Return the rows that have a name."""
        result: Dict[str, Any] = {}
        for row in range(self.rowCount()):
            name = self.text(row, 0).strip()
            if not name:
                continue
            value = self._value(row)
            if self._repeat and name in result:
                earlier = result[name]
                value = [*(earlier if isinstance(earlier, list) else [earlier]), value]
            result[name] = value
        return result

    def set_pairs(self, pairs: Mapping[str, Any]) -> None:
        """Show ``pairs`` in place of what is there."""
        self._changing = True
        self.setRowCount(0)
        for name, value in pairs.items():
            for single in value if self._repeat and isinstance(value, list) else [value]:
                self._append(name, single)
        self._changing = False
        self.tidy()
        self.edited.emit()

    def _append(self, name: str, value: Any) -> None:
        row = self.rowCount()
        self.insertRow(row)
        self.setItem(row, 0, QTableWidgetItem(str(name)))
        item = QTableWidgetItem(self.shown(value))
        if not isinstance(value, str):
            item.setData(_VALUE_ROLE, json.dumps(value))
        self.setItem(row, 1, item)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Paste adds one row per ``name: value`` line."""
        if event.matches(QKeySequence.StandardKey.Paste):
            pasted = split_pairs(QApplication.clipboard().text())
            if pasted:
                self.set_pairs({**self.pairs(), **pasted})
                return
        super().keyPressEvent(event)


class CheckTable(EditTable):
    """The checks of a response: a path, a condition and what is expected."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__([tr("check_field"), tr("check_condition"), tr("check_expected")], parent)
        self.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.setColumnWidth(1, _CONDITION_WIDTH)
        self.setToolTip(tr("checks_tip"))
        self.tidy()

    def _add_row(self, operator: str = CHECK_OPERATORS[0]) -> None:
        super()._add_row()
        combo = QComboBox()
        for name in CHECK_OPERATORS:
            combo.addItem(tr(f"check_{name[1:]}"), name)
        combo.setCurrentIndex(CHECK_OPERATORS.index(operator))
        combo.setAccessibleName(tr("check_condition"))
        combo.currentIndexChanged.connect(lambda _index: self.edited.emit())
        self.setCellWidget(self.rowCount() - 1, 1, combo)

    def rows(self) -> List[CheckRow]:
        """Return the rows that have a field."""
        return [CheckRow(self.text(row, 0).strip(), self.cellWidget(row, 1).currentData(), self.text(row, 2))
                for row in range(self.rowCount()) if self.text(row, 0).strip()]

    def set_rows(self, rows: Iterable[CheckRow]) -> None:
        """Show ``rows`` in place of what is there."""
        self._changing = True
        self.setRowCount(0)
        for entry in rows:
            self._add_row(entry.operator)
            self.setItem(self.rowCount() - 1, 0, QTableWidgetItem(entry.field))
            self.setItem(self.rowCount() - 1, 2, QTableWidgetItem(entry.expected))
        self._changing = False
        self.tidy()
        self.edited.emit()


class ResultTable(QTableWidget):
    """A read-only table; ``placeholder`` says what will be here while it is empty."""

    def __init__(self, titles: Sequence[str], stretch: int, placeholder: str = "",
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(0, len(titles), parent)
        self._placeholder = placeholder
        self.setHorizontalHeaderLabels(list(titles))
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(stretch, QHeaderView.ResizeMode.Stretch)
        header.setHighlightSections(False)
        header.setDefaultAlignment(_LEFT)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(_ROW_HEIGHT)
        self.setTabKeyNavigation(False)

    def fill(self, rows: Sequence[Sequence[str]], colours: Sequence[Optional[str]] = ()) -> None:
        """Show ``rows``; ``colours`` colours the first cell of each."""
        self.setRowCount(len(rows))
        for row, cells in enumerate(rows):
            for column, value in enumerate(cells):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.setItem(row, column, item)
            if row < len(colours) and colours[row]:
                self.item(row, 0).setForeground(QColor(colours[row]))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Write the placeholder over an empty table."""
        super().paintEvent(event)
        if self.rowCount() or not self._placeholder:
            return
        painter = QPainter(self.viewport())
        painter.setPen(self.palette().placeholderText().color())
        painter.drawText(self.viewport().rect().adjusted(16, 16, -16, -16),
                         Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._placeholder)
        painter.end()
