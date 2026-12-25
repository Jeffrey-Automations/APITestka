"""Tests for OpenAPI / Postman importers."""
from __future__ import annotations

import json

import pytest

from je_api_testka.cli.cli_main import main
from je_api_testka.cli.import_specs import (
    convert_openapi,
    convert_postman,
    convert_spec_file,
)
from je_api_testka.utils.exception.exceptions import APITesterException


def test_convert_openapi_extracts_path_methods():
    spec = {
        "servers": [{"url": "https://api.example.invalid"}],
        "paths": {
            "/users": {
                "get": {"responses": {"200": {"description": "ok"}}},
                "post": {"responses": {"201": {"description": "created"}}},
            },
            "/users/{id}": {"delete": {"responses": {"204": {"description": "gone"}}}},
        },
    }
    actions = convert_openapi(spec)
    methods = sorted(a[1]["http_method"] for a in actions)
    assert methods == ["delete", "get", "post"]
    urls = {a[1]["test_url"] for a in actions}
    assert "https://api.example.invalid/users" in urls


def test_convert_postman_handles_nested_folders():
    collection = {
        "item": [
            {
                "name": "folder",
                "item": [
                    {
                        "name": "ping",
                        "request": {
                            "method": "GET",
                            "url": {"raw": "https://api.example.invalid/ping"},
                            "header": [{"key": "X-Test", "value": "1"}],
                        },
                    }
                ],
            }
        ]
    }
    actions = convert_postman(collection)
    assert len(actions) == 1
    body = actions[0][1]
    assert body["http_method"] == "get"
    assert body["headers"] == {"X-Test": "1"}


def test_convert_spec_file_unsupported_format(tmp_path):
    target = tmp_path / "spec.json"
    target.write_text(json.dumps({}), encoding="utf-8")
    with pytest.raises(APITesterException):
        convert_spec_file(str(target), spec_format="raml")


def _shop_spec():
    return {
        "servers": [{"url": "https://{region}.api.invalid/v1/", "variables": {"region": {"default": "eu"}}}],
        "paths": {
            "/items/{id}": {
                "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "put": {
                    "parameters": [
                        {"name": "dry", "in": "query", "required": True, "schema": {"type": "boolean"}},
                        {"name": "note", "in": "query", "schema": {"type": "string"}},
                        {"name": "X-Tenant", "in": "header", "required": True, "example": 7},
                        {"name": "Authorization", "in": "header", "required": True, "example": "x"},
                    ],
                    "requestBody": {"content": {"application/json": {"schema": {
                        "type": "object", "properties": {"name": {"type": "string", "example": "pen"}}}}}},
                    "responses": {"202": {"description": "ok"}, "404": {"description": "no"}},
                },
            },
        },
    }


def test_convert_openapi_fills_parameters_body_and_expected_status():
    assert convert_openapi(_shop_spec()) == [["AT_test_api_method", {
        "http_method": "put", "test_url": "https://eu.api.invalid/v1/items/1", "headers": {"X-Tenant": "7"},
        "json": {"name": "pen"}, "result_check_dict": {"status_code": 202}, "params": {"dry": True}}]]


def test_convert_openapi_without_servers_or_with_an_empty_path_item():
    assert convert_openapi({"paths": {"/a": None, "/b": {"get": {}}}})[0][1]["test_url"] == "/b"


def test_the_import_command_takes_a_base_url(tmp_path):
    source, target = tmp_path / "openapi.json", tmp_path / "actions.json"
    source.write_text(json.dumps(_shop_spec()), encoding="utf-8")
    assert main(["import", str(source), str(target), "--base-url", "{{base}}/"]) == 0
    [action] = json.loads(target.read_text(encoding="utf-8"))
    assert action[1]["test_url"] == "{{base}}/items/1"


OPENAPI_YAML = """
openapi: 3.0.0
servers: [{url: "https://api.invalid"}]
paths: {/items: {get: {responses: {200: {description: ok}}}}}
"""


def test_import_reads_yaml_and_finds_the_format(tmp_path):
    pytest.importorskip("yaml")
    source, target = tmp_path / "api.yaml", tmp_path / "out.json"
    source.write_text(OPENAPI_YAML, encoding="utf-8")
    assert main(["import", str(source), str(target)]) == 0
    (_name, options), = json.loads(target.read_text(encoding="utf-8"))
    assert (options["test_url"], options["result_check_dict"]) == ("https://api.invalid/items", {"status_code": 200})


@pytest.mark.parametrize("content, expected", [
    ("{}", "neither an OpenAPI 3 document"), ("[]", "neither"), ("{", "api.json"),
    ('{"swagger": "2.0"}', "Swagger 2.0 is not supported"),
])
def test_import_says_why_it_cannot(tmp_path, capsys, content, expected):
    source, target = tmp_path / "api.json", tmp_path / "out.json"
    source.write_text(content, encoding="utf-8")
    assert main(["import", str(source), str(target)]) == 2
    assert expected in capsys.readouterr().err
    assert not target.exists()


def test_import_of_a_missing_file(tmp_path, capsys):
    assert main(["import", str(tmp_path / "missing.json"), str(tmp_path / "out.json")]) == 2
    assert "missing.json" in capsys.readouterr().err
