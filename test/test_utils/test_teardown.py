"""The ``teardown`` actions of an action file run last, whatever happened before them."""
from __future__ import annotations

import json

import pytest

from je_api_testka import execute_action, execute_files
from je_api_testka import test_record_instance as record
from je_api_testka.cli.cli_main import main
from je_api_testka.data.variable_store import variable_store
from je_api_testka.utils.exception.exceptions import APITesterExecuteException
from je_api_testka.utils.executor.action_executor import executor


@pytest.fixture(autouse=True)
def ran(clean_test_records):
    """Yield the names of the ``AT_step`` actions that ran, in order."""
    names = []

    def _step(name):
        names.append(name)
        if name == "interrupt":
            raise KeyboardInterrupt
        if name.startswith("fail"):
            raise ValueError(name)
        return name

    commands = dict(executor.event_dict)
    executor.event_dict = {**commands, "AT_step": _step}
    variable_store.clear()
    yield names
    executor.event_dict = commands
    variable_store.clear()


def _step(name, **options):
    return ["AT_step", {"name": name, **options}]


def _write(path, document):
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def test_it_runs_after_a_failure(ran):
    records = execute_action({"api_testka": [_step("fail"), _step("work")], "teardown": [_step("tidy")]})
    assert ran == ["fail", "work", "tidy"]
    assert len(records) == 3


def test_it_runs_when_the_run_is_interrupted(ran):
    document = {"api_testka": [_step("interrupt"), _step("work")], "teardown": [_step("tidy")]}
    with pytest.raises(KeyboardInterrupt):
        execute_action(document)
    assert ran == ["interrupt", "tidy"]


@pytest.mark.parametrize("document", [
    {"api_testka": [["AT_step", ["work"]]], "teardown": {"AT_step": []}},
    {"api_testka": [], "teardown": [["AT_step", ["tidy"]]]},
    {"teardown": [["AT_step", ["tidy"]]]},
])
def test_a_malformed_document_runs_nothing(ran, tmp_path, document):
    with pytest.raises(APITesterExecuteException):
        execute_action(document)
    path = _write(tmp_path / "a.json", document)
    with pytest.raises(APITesterExecuteException):
        main(["run", path])
    assert ran == []


def test_every_file_has_its_own(ran, tmp_path):
    files = [_write(tmp_path / f"{name}.json", {"api_testka": [_step(name)], "teardown": [_step(f"tidy {name}")]})
             for name in ("one", "two")]
    execute_files(files)
    assert ran == ["one", "tidy one", "two", "tidy two"]


@pytest.mark.parametrize("options, expected", [
    ([], ["work", "smoke", "tidy"]),
    (["--parallel", "4"], ["work", "smoke", "tidy"]),
    (["--tag", "smoke"], ["smoke", "tidy"]),
    (["--tag", "unknown"], []),
])
def test_it_follows_the_selected_actions(ran, tmp_path, options, expected):
    path = _write(tmp_path / "a.json", {
        "api_testka": [_step("work"), _step("smoke", tags=["smoke"])], "teardown": [_step("tidy")]})
    main(["run", path, *options])
    assert ran == expected


def test_a_failing_teardown_fails_the_run(ran, tmp_path, capsys):
    path = _write(tmp_path / "a.json", {"api_testka": [_step("work")], "teardown": [_step("fail to tidy")]})
    assert main(["run", path]) == 1
    assert "fail to tidy" in capsys.readouterr().err


def test_it_can_use_what_the_actions_extracted(mock_url):
    execute_action({
        "api_testka": [["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/get",
                                               "extract": {"created": "status_code"}}]],
        "teardown": [["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/status/{{{{created}}}}"}]]})
    assert [entry["status_code"] for entry in record.test_record_list] == [200, 200]
