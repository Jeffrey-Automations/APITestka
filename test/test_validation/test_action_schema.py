"""The JSON Schema of action files agrees with the checker."""
from __future__ import annotations

import json

import pytest

from je_api_testka.utils.executor.action_executor import add_command_to_executor, executor
from je_api_testka.validation import action_file_schema

jsonschema = pytest.importorskip("jsonschema")

REQUEST = {"http_method": "get", "test_url": "http://h.invalid"}


@pytest.fixture(scope="module")
def validator():
    schema = action_file_schema()
    jsonschema.Draft7Validator.check_schema(schema)
    return jsonschema.Draft7Validator(json.loads(json.dumps(schema)))


@pytest.mark.parametrize("document", [
    [["AT_test_api_method", REQUEST]],
    {"api_testka": [["AT_test_api_method", REQUEST]], "teardown": [], "execution_profiles": {}},
    [["AT_test_api_method", {**REQUEST, "http_method": "POST", "json": [1], "timeout": "{{t}}", "tags": "smoke",
                             "retry": 3, "extract": {"a": "json.a"}, "headers": {"A": "b"},
                             "result_check_dict": {"status_code": {"$lt": 300}, "json.a": {"b": 1}}}]],
    {"api_testka": [["AT_fake_uuid", {"profiles": "functional"}], ["AT_fake_word", {"profiles": ["load", "synthetic"]}]],
     "execution_profiles": {"functional": {"workers": 2}, "load": {"sla": {}}, "synthetic": {}}},
    [["AT_fake_uuid"], ["AT_set_variable", ["a", 1]], ["AT_set_variable", {"name": "a", "value": None}]],
    [["AT_for_each_row", {"rows": [{"a": 1}], "actions": [["AT_test_api_method", REQUEST]]}]],
    [["AT_test_api_method_graphql", {"url": "http://h", "query": "{a}", "http2": True}]],
])
def test_sound_files_are_accepted(validator, document):
    assert [error.message for error in validator.iter_errors(document)] == []


@pytest.mark.parametrize("document", [
    [], {}, {"teardown": []}, [[]], [["AT_test_api_methd"]], [["AT_test_api_method", {**REQUEST, "tiemout": 1}]],
    [["AT_test_api_method", {"http_method": "get"}]], [["AT_test_api_method", {**REQUEST, "retry": 0}]],
    [["AT_for_each_row", {"rows": [], "actions": [["AT_nothing"]]}]], [["AT_set_variable", "a"]],
    [["AT_test_api_method", {**REQUEST, "soap": 5}]], [["AT_fake_uuid", {"profiles": "nightly"}]],
    {"api_testka": [["AT_fake_uuid"]], "execution_profiles": {"laod": {}}},
])
def test_mistakes_are_refused(validator, document):
    assert not validator.is_valid(document)


def test_every_command_is_described():
    names = {entry["const"]: entry["description"]
             for entry in action_file_schema()["definitions"]["action"]["items"][0]["oneOf"]}
    assert set(names) == set(executor.event_dict)
    assert names["AT_test_api_method"].startswith("Send a request with requests")
    assert [name for name, text in names.items() if not text.isascii()] == []
    assert [name for name, text in names.items() if name.startswith("AT_") and not text] == []


def test_python_objects_and_own_commands(monkeypatch):
    monkeypatch.setattr(executor, "event_dict", dict(executor.event_dict))

    def my_check(value: int = 5):
        return value

    add_command_to_executor({"my_check": my_check})
    rules = {rule["if"]["items"][0]["const"]: rule["then"]["items"][1]["then"]["properties"]
             for rule in action_file_schema()["definitions"]["action"]["allOf"]}
    assert rules["my_check"]["value"] == {"type": ["integer", "string"], "default": 5}
    assert "runner" not in rules["AT_for_each_row"]
    assert "transport" not in rules["AT_probe_ssrf"]
