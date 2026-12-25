"""``apitestka validate`` and the MCP tool."""
from __future__ import annotations

import json

import pytest

from je_api_testka import test_record_instance as record
from je_api_testka.cli.cli_main import main
from je_api_testka.mcp_server.tool_definitions import dispatch_tool


def _get(url, **options):
    return ["AT_test_api_method", {"http_method": "get", "test_url": url, **options}]


def _write(path, content):
    path.write_text(json.dumps(content), encoding="utf-8")
    return str(path)


def test_a_sound_directory(tmp_path, capsys, mock_url, clean_test_records):
    folder = tmp_path / "tests"
    folder.mkdir()
    _write(folder / "a.json", [_get("{{base}}/get", extract={"token": "json.token"})])
    _write(folder / "b.json", {"api_testka": [_get("{{base}}/{{token}}/{{user}}")]})
    profile = _write(tmp_path / "dev.json", {"base": mock_url})
    assert main(["validate", str(folder), "--env", profile, "--var", "user=ann"]) == 0
    assert "2 file(s) checked, 0 error(s), 0 warning(s)" in capsys.readouterr().out
    assert not record.test_record_list, "nothing is sent"


def test_errors_name_the_file_and_the_action(tmp_path, capsys):
    path = _write(tmp_path / "a.json", [_get("http://h"), _get("http://h/{{id}}")])
    assert main(["validate", path]) == 1
    assert f"{path}: api_testka[1]: the variable id is not set" in capsys.readouterr().out


def test_the_problems_as_json(tmp_path, capsys):
    path = _write(tmp_path / "a.json", [["AT_nothing"]])
    assert main(["validate", path, "--json"]) == 1
    problem, = json.loads(capsys.readouterr().out)
    assert (problem["file"], problem["where"], problem["level"]) == (path, "api_testka[0]", "error")


def test_warnings_fail_only_a_strict_check(tmp_path):
    path = _write(tmp_path / "a.json", {"api_testka": [_get("http://h")], "tear_down": []})
    assert main(["validate", path]) == 0
    assert main(["validate", path, "--strict"]) == 1


def test_a_file_that_is_not_json(tmp_path, capsys):
    path = tmp_path / "a.json"
    path.write_text("[", encoding="utf-8")
    assert main(["validate", str(path)]) == 1
    assert "cannot be read as JSON" in capsys.readouterr().out


@pytest.mark.parametrize("arguments, expected", [
    ([], "give an action file"), (["missing.json"], "path not found: missing.json"),
])
def test_nothing_to_check(arguments, expected, capsys):
    assert main(["validate", *arguments]) == 2
    assert expected in capsys.readouterr().err


def test_a_profile_that_cannot_be_read(tmp_path, capsys):
    path = _write(tmp_path / "a.json", [_get("http://h")])
    assert main(["validate", path, "--env", _write(tmp_path / "p.json", [])]) == 2
    assert "is not a JSON object" in capsys.readouterr().err


def test_the_schema_for_an_editor(tmp_path, capsys):
    target = tmp_path / "schema.json"
    assert main(["validate", "--schema", "-o", str(target)]) == 0
    assert main(["validate", "--schema"]) == 0
    assert json.loads(target.read_text(encoding="utf-8")) == json.loads(capsys.readouterr().out)


def test_the_mcp_tool():
    good = dispatch_tool("apitestka_validate_actions", {"actions": [_get("{{base}}/x")], "variables": ["base"]})
    assert good == {"ok": True, "problems": []}
    bad = dispatch_tool("apitestka_validate_actions", {"actions": {"api_testka": [_get("{{base}}/x")]}})
    assert bad["ok"] is False
    assert bad["problems"][0]["where"] == "api_testka[0]"
