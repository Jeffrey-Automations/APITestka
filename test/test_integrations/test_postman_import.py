"""A Postman collection becomes actions that run, and what cannot be converted is named."""
from __future__ import annotations

import json

import pytest

from je_api_testka import execute_action
from je_api_testka import test_record_instance as record
from je_api_testka.cli.cli_main import main
from je_api_testka.data.variable_store import variable_store
from je_api_testka.integrations.postman_import import import_collection
from je_api_testka.validation import check_document


def _request(name="r", **request):
    return {"name": name, "request": {"method": "POST", "url": {"raw": "{{base}}/post"}, **request}}


def _options(entry, **collection):
    result = import_collection({"item": [entry], **collection})
    assert result.notes == []
    return result.actions[0][1]


def _pairs(**values):
    return [{"key": key, "value": value} for key, value in values.items()]


@pytest.fixture(autouse=True)
def clean(clean_test_records):
    variable_store.clear()
    yield
    variable_store.clear()


@pytest.mark.parametrize("body, option, expected", [
    ({"mode": "raw", "raw": '{"a": 1}'}, "json", {"a": 1}),
    ({"mode": "raw", "raw": "plain"}, "data", "plain"),
    ({"mode": "urlencoded", "urlencoded": [*_pairs(a="1", b=None), {"key": "c", "value": "x", "disabled": True}]},
     "data", {"a": "1", "b": ""}),
    ({"mode": "formdata", "formdata": _pairs(a="1")}, "files", {"a": [None, "1"]}),
    ({"mode": "graphql", "graphql": {"query": "{a}", "variables": '{"id": 1}'}}, "json",
     {"query": "{a}", "variables": {"id": 1}}),
    ({"mode": "graphql", "graphql": {"query": "{a}", "variables": ""}}, "json", {"query": "{a}"}),
])
def test_bodies(body, option, expected):
    assert _options(_request(body=body))[option] == expected


BEARER = {"type": "bearer", "bearer": _pairs(token="{{token}}")}


@pytest.mark.parametrize("auth, expected", [
    ({"type": "basic", "basic": _pairs(username="ann", password="{{pw}}")}, {"auth": ["ann", "{{pw}}"]}),
    ({"type": "basic", "basic": {"username": "ann", "password": "x"}}, {"auth": ["ann", "x"]}),
    (BEARER, {"headers": {"Authorization": "Bearer {{token}}"}}),
    ({"type": "oauth2", "oauth2": _pairs(accessToken="{{token}}")}, {"headers": {"Authorization": "Bearer {{token}}"}}),
    ({"type": "apikey", "apikey": _pairs(key="X-Key", value="k")}, {"headers": {"X-Key": "k"}}),
    ({"type": "apikey", "apikey": _pairs(key="key", value="k", **{"in": "query"})}, {"params": {"key": "k"}}),
    ({"type": "noauth"}, {}),
])
def test_authorization(auth, expected):
    options = _options(_request(auth=auth))
    assert {key: options[key] for key in ("auth", "headers", "params") if key in options} == expected


def test_imported_basic_authorization_is_sent(mock_url):
    basic = {"type": "basic", "basic": _pairs(username="ann", password="secret")}
    result = import_collection({"auth": basic, "item": [_request(url={"raw": f"{mock_url}/get"}, method="GET")]})
    execute_action(result.actions)
    assert record.error_record_list == []
    assert record.test_record_list[0]["json"]["headers"]["Authorization"] == "Basic YW5uOnNlY3JldA=="


def test_authorization_and_tags_come_from_the_folders():
    result = import_collection({"auth": BEARER, "item": [
        {"name": "Shop", "item": [
            {"name": "Items", "auth": {"type": "noauth"}, "item": [_request("inner")]}, _request("outer")]}]})
    inner, outer = (action[1] for action in result.actions)
    assert (inner["tags"], "headers" in inner) == (["Shop", "Items"], False)
    assert (outer["tags"], outer["headers"]) == (["Shop"], {"Authorization": "Bearer {{token}}"})


@pytest.mark.parametrize("url, expected", [
    ({"raw": "https://h/:id/x/:other", "variable": _pairs(id="7")}, "https://h/7/x/:other"),
    ("h.invalid/x", "http://h.invalid/x"),
    ({"raw": "{{base}}/x?a=1"}, "{{base}}/x?a=1"),
    ("http://localhost:8080/:id", "http://localhost:8080/:id"),
])
def test_urls(url, expected):
    assert _options(_request(url=url))["test_url"] == expected


def test_a_request_can_be_just_a_url():
    options = _options({"name": "r", "request": "https://h.invalid"})
    assert (options["http_method"], options["test_url"]) == ("get", "https://h.invalid")


def test_the_status_a_script_expects():
    script = {"listen": "test", "script": {"exec": ["pm.test('x', () => {", "  pm.response.to.have.status(201);", "})"]}}
    assert _options({**_request(), "event": [script]})["result_check_dict"] == {"status_code": 201}


@pytest.mark.parametrize("entry, expected", [
    (_request(url=""), "has no URL"),
    (_request(body={"mode": "file", "file": {"src": "a"}}), "file body"),
    (_request(body={"mode": "formdata", "formdata": [{"key": "f", "type": "file", "src": "a"}]}), "upload"),
    (_request(auth={"type": "awsv4", "awsv4": []}), "awsv4 authorization"),
    (_request(header=_pairs(X="{{$guid}}")), "{{$guid}}"),
    ({**_request(), "event": [{"listen": "prerequest", "script": {"exec": ["x()"]}}]}, "prerequest script"),
])
def test_what_is_left_out_is_named(entry, expected):
    note, = import_collection({"item": [entry]}).notes
    assert note.startswith("r: ")
    assert expected in note


def test_an_imported_collection_runs(tmp_path, mock_url, capsys):
    source, target, profile = (tmp_path / name for name in ("c.json", "out.json", "dev.json"))
    source.write_text(json.dumps({
        "info": {"schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "variable": _pairs(base=mock_url), "auth": BEARER, "item": [
            _request(body={"mode": "urlencoded", "urlencoded": _pairs(a="1")}),
            _request(body={"mode": "formdata", "formdata": _pairs(b="2")}),
            _request(body={"mode": "raw", "raw": '{"c": 3}'})]}), encoding="utf-8")
    assert main(["import", str(source), str(target), "--profile", str(profile)]) == 0
    assert "set these variables for the run: token" in capsys.readouterr().err
    assert json.loads(profile.read_text(encoding="utf-8")) == {"base": mock_url}
    actions = json.loads(target.read_text(encoding="utf-8"))
    assert check_document(actions, ["base", "token"]) == []
    variable_store.set("base", mock_url)
    variable_store.set("token", "t")
    execute_action(actions)
    assert record.error_record_list == []
    sent = [str(entry["request_body"]) for entry in record.test_record_list]
    assert sent[0] == "a=1"
    assert 'name="b"' in sent[1]
    assert "filename" not in sent[1]
