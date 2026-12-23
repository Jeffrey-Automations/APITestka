"""Running actions once per data row."""
from __future__ import annotations

import json

import pytest

from je_api_testka import execute_action
from je_api_testka import test_record_instance as record
from je_api_testka.data.variable_store import VariableStore, variable_store
from je_api_testka.runner.data_driven import read_rows, run_for_each_row
from je_api_testka.utils.exception.exceptions import APITesterExecuteException


@pytest.fixture(autouse=True)
def clean_variables():
    variable_store.clear()
    yield
    variable_store.clear()


def _names(_actions):
    return variable_store.get("name")


@pytest.mark.parametrize("name, text", [
    ("rows.csv", "id,name\n1,Ann\n2,Bob\n"),
    ("rows.tsv", "id\tname\n1\tAnn\n2\tBob\n"),
    ("rows.json", json.dumps([{"id": 1, "name": "Ann"}, {"id": 2, "name": "Bob"}])),
])
def test_every_format(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    results = run_for_each_row([["AT_x"]], data_file=str(path), runner=_names)
    assert results == [{"row": 1, "records": "Ann"}, {"row": 2, "records": "Bob"}]


def test_a_csv_saved_by_excel_keeps_its_first_column(tmp_path):
    path = tmp_path / "rows.csv"
    path.write_text("name,id\nAnn,1\n", encoding="utf-8-sig")
    assert read_rows(str(path)) == [{"name": "Ann", "id": "1"}]


def test_the_columns_hide_shared_variables_and_leave_no_trace():
    variable_store.set("name", "shared")
    run_for_each_row([["AT_x"]], rows=[{"name": "row"}], runner=_names)
    assert variable_store.snapshot() == {"name": "shared"}


@pytest.mark.parametrize("options, message", [
    ({}, "either data_file or rows"),
    ({"rows": [{}], "data_file": "x.csv"}, "either data_file or rows"),
    ({"rows": []}, "no rows"),
    ({"rows": ["text"]}, "row 1"),
    ({"data_file": "x.txt"}, "must be a .csv"),
])
def test_wrong_input_is_refused(options, message):
    with pytest.raises(APITesterExecuteException, match=message):
        run_for_each_row([["AT_x"]], runner=_names, **options)


def test_a_line_with_too_many_cells_is_refused(tmp_path):
    path = tmp_path / "rows.csv"
    path.write_text("id\n1\n2,3\n", encoding="utf-8")
    with pytest.raises(APITesterExecuteException, match="row 2"):
        run_for_each_row([["AT_x"]], data_file=str(path), runner=_names)


@pytest.mark.parametrize("nested", [False, True])
def test_the_action_form(nested, mock_url):
    actions = [["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/status/{{{{code}}}}",
                                       "result_check_dict": {"status_code": "{{expected}}"}}]]
    if nested:
        actions = [["AT_run_actions_parallel", {"actions": actions}]]
    execute_action([["AT_for_each_row", {
        "rows": [{"code": 200, "expected": 200}, {"code": 404, "expected": 404}, {"code": 500, "expected": 200}],
        "actions": actions}]])
    assert [entry["status_code"] for entry in record.test_record_list] == [200, 404]
    assert len(record.error_record_list) == 1


def test_a_scope_takes_changes_to_its_own_names():
    store = VariableStore()
    store.set("shared", 1)
    with store.scope({"row": 1}):
        store.set("row", 2)
        store.set("shared", 5)
        store.set("new", 3)
        assert store.snapshot() == {"row": 2, "shared": 5, "new": 3}
        store.delete("row")
        assert store.get("row") is None
    assert store.snapshot() == {"shared": 5, "new": 3}
    with store.scope({"row": 1}):
        store.clear()
        assert store.snapshot() == {}
