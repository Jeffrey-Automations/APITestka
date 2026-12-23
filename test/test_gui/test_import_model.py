"""Tests for the Qt-free model behind the import page."""
from __future__ import annotations

import json

import pytest

from je_api_testka.gui.import_model import import_curl, import_file
from je_api_testka.utils.exception.exceptions import APITesterException


@pytest.mark.parametrize("command", ["curl https://api.invalid/a -H 'X-A: 1'",
                                     "  curl https://api.invalid/a \\\n  -H 'X-A: 1'\n",
                                     'curl https://api.invalid/a ^\n  -H "X-A: 1"'])
def test_curl_over_several_lines(command):
    ((_command, options),) = import_curl(command).actions
    assert options["test_url"] == "https://api.invalid/a"
    assert options["headers"] == {"X-A": "1"}


def test_curl_errors():
    with pytest.raises(APITesterException, match="cannot read the cURL command"):
        import_curl("curl 'https://api.invalid")
    with pytest.raises(APITesterException):
        import_curl("wget https://api.invalid")


def _write(path, document):
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def test_the_kind_of_file_is_found_out(tmp_path):
    openapi = _write(tmp_path / "o.json", {"openapi": "3.0.0", "paths": {"/a": {"get": {"responses": {"200": {}}}}}})
    postman = _write(tmp_path / "p.json", {"variable": [{"key": "base", "value": "https://api.invalid"}],
                                           "item": [{"name": "r", "request": {"method": "GET", "url": "{{base}}/b"}}]})
    har = _write(tmp_path / "h.har", {"log": {"entries": [{"request": {"method": "GET", "url": "https://api.invalid/c"},
                                                          "response": {"status": 200}}]}})
    assert import_file(openapi, "{{base}}").actions[0][1]["test_url"] == "{{base}}/a"
    result = import_file(postman)
    assert (result.actions[0][1]["test_url"], result.variables) == ("{{base}}/b", {"base": "https://api.invalid"})
    assert import_file(har).actions[0][1]["test_url"] == "https://api.invalid/c"


def test_unreadable_files_name_the_file(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{nope", encoding="utf-8")
    with pytest.raises(APITesterException, match="broken.json"):
        import_file(str(broken))
    with pytest.raises(APITesterException):
        import_file(str(tmp_path / "missing.json"))
    other = _write(tmp_path / "other.json", {"a": 1})
    with pytest.raises(APITesterException, match="neither"):
        import_file(other)
