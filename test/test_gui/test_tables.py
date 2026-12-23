"""Offscreen tests of the editable tables."""
from __future__ import annotations

import pytest

from .qt import QtWidgets  # isort: skip

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from je_api_testka.gui.check_model import CheckRow  # noqa: E402
from je_api_testka.gui.tables import CheckTable, PairTable, ResultTable, split_pairs  # noqa: E402

pytestmark = pytest.mark.usefixtures("qapp")


def _type(table, row, column, text):
    table.setItem(row, column, QtWidgets.QTableWidgetItem(text))


def test_there_is_always_one_empty_row_to_type_in():
    table = PairTable()
    assert table.rowCount() == 1
    _type(table, 0, 0, "Accept")
    assert table.rowCount() == 2
    _type(table, 1, 0, "X-Trace")
    _type(table, 1, 1, "1")
    assert table.rowCount() == 3
    assert table.pairs() == {"Accept": "", "X-Trace": "1"}


def test_an_emptied_row_goes_away():
    table = PairTable()
    table.set_pairs({"a": "1", "b": "2"})
    _type(table, 0, 0, "")
    _type(table, 0, 1, "")
    assert table.pairs() == {"b": "2"}
    assert table.rowCount() == 2


def test_the_delete_key_removes_the_selected_rows():
    table = PairTable()
    edits = []
    table.edited.connect(lambda: edits.append(table.pairs()))
    table.set_pairs({"a": "1", "b": "2"})
    table.setCurrentCell(0, 0)
    QTest.keyClick(table, Qt.Key.Key_Delete)
    assert edits[-1] == {"b": "2"}
    assert table.rowCount() == 2


def test_values_keep_their_type_until_they_are_edited():
    table = PairTable()
    values = {"limit": 20, "on": True, "name": "20", "token": {"$env": "TOKEN"}, "none": None}
    table.set_pairs(values)
    assert table.pairs() == values
    _type(table, 0, 1, "30")
    assert table.pairs()["limit"] == "30"


def test_a_typed_reference_to_an_environment_variable_is_one():
    table = PairTable()
    _type(table, 0, 0, "token")
    _type(table, 0, 1, '{"$env": "TOKEN"}')
    assert table.pairs() == {"token": {"$env": "TOKEN"}}


def test_a_repeated_parameter_becomes_a_list():
    table = PairTable(repeat=True)
    table.set_pairs({"tag": ["a", "b", "c"], "page": "1"})
    assert table.rowCount() == 5
    assert table.pairs() == {"tag": ["a", "b", "c"], "page": "1"}


def test_pasted_lines_become_rows():
    assert split_pairs("Accept: text/html\nX-Url=http://a:1\n\nnoise\n: x") == {"Accept": "text/html",
                                                                                "X-Url": "http://a:1"}
    table = PairTable()
    table.set_pairs({"Accept": "*/*"})
    QtWidgets.QApplication.clipboard().setText("Accept: text/html\nX-A: 1")
    QTest.keyClick(table, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
    assert table.pairs() == {"Accept": "text/html", "X-A": "1"}


def test_check_table_round_trip():
    table = CheckTable()
    rows = [CheckRow("status_code", "$eq", "200"), CheckRow("json.name", "$regex", "^p")]
    table.set_rows(rows)
    assert table.rows() == rows
    assert table.rowCount() == 3
    _type(table, 2, 0, "json.id")
    assert table.rows()[2] == CheckRow("json.id", "$eq", "")
    assert table.rowCount() == 4


def test_result_table_colours_the_outcome_and_paints_its_hint():
    table = ResultTable(["Result", "Detail"], 1, "nothing yet")
    table.grab()
    table.fill([["Failed", "why"], ["Passed", ""]], ["#cf222e"])
    assert table.item(0, 0).foreground().color().name() == "#cf222e"
    assert table.item(0, 1).toolTip() == "why"
    modes = QtWidgets.QHeaderView.ResizeMode
    assert table.horizontalHeader().sectionResizeMode(0) == modes.ResizeToContents
    assert table.horizontalHeader().sectionResizeMode(1) == modes.Stretch
