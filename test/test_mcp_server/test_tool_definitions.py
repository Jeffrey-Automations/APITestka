"""Tests for the APITestka MCP tool catalogue."""
from __future__ import annotations

import json

import pytest

from je_api_testka.contract import write_contract
from je_api_testka.mcp_server.tool_definitions import APITESTKA_TOOLS, dispatch_tool
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.test_record.test_record_class import test_record_instance


def test_each_tool_has_required_fields():
    for spec in APITESTKA_TOOLS:
        assert spec.name.startswith("apitestka_")
        assert spec.description
        assert isinstance(spec.input_schema, dict)
        assert spec.input_schema.get("type") == "object"
        assert callable(spec.handler)


def test_dispatch_unknown_tool_raises():
    with pytest.raises(APITesterException):
        dispatch_tool("apitestka_does_not_exist", {})


def test_clear_records_tool():
    test_record_instance.test_record_list.append({"x": 1})
    result = dispatch_tool("apitestka_clear_records", {})
    assert result == {"cleared": True}
    assert test_record_instance.test_record_list == []


def test_get_records_tool_returns_lists():
    test_record_instance.clean_record()
    test_record_instance.test_record_list.append({"x": 1})
    result = dispatch_tool("apitestka_get_records", {})
    assert "successes" in result
    assert "failures" in result
    test_record_instance.clean_record()


def test_curl_to_action_tool():
    result = dispatch_tool("apitestka_curl_to_action", {"curl_command": "curl https://x.invalid"})
    assert result[0] == "AT_test_api_method"


def test_render_markdown_tool_returns_string():
    test_record_instance.clean_record()
    result = dispatch_tool("apitestka_render_markdown", {})
    assert isinstance(result, str)
    assert "APITestka Report" in result


def test_records_to_openapi_tool():
    test_record_instance.clean_record()
    test_record_instance.test_record_list.append({
        "request_url": "https://x.invalid/health",
        "request_method": "GET",
        "status_code": 200,
        "text": "",
    })
    result = dispatch_tool("apitestka_records_to_openapi", {"title": "Test"})
    assert result["info"]["title"] == "Test"
    assert "/health" in result["paths"]
    test_record_instance.clean_record()


def test_records_to_openapi_tool_reads_saved_reports(tmp_path):
    # A fresh MCP process has an empty record; report_paths lets it use an earlier run.
    report = tmp_path / "run_success.json"
    report.write_text(json.dumps({"Success_Test1": {
        "request_url": "https://x.invalid/saved", "request_method": "GET", "status_code": "200", "text": "",
    }}), encoding="utf-8")
    result = dispatch_tool("apitestka_records_to_openapi", {"report_paths": [str(report)]})
    assert "/saved" in result["paths"]


@pytest.mark.parametrize("report_paths", ["one.json", [1]])
def test_records_to_openapi_tool_validates_report_paths(report_paths):
    with pytest.raises(APITesterException):
        dispatch_tool("apitestka_records_to_openapi", {"report_paths": report_paths})


def test_run_action_tool_dispatches():
    test_record_instance.clean_record()
    result = dispatch_tool("apitestka_run_action", {"actions": [["AT_fake_uuid"]]})
    assert isinstance(result, dict) and result
    payload_value = next(iter(result.values()))
    assert isinstance(payload_value, str)


def test_run_action_tool_validates_input():
    with pytest.raises(APITesterException):
        dispatch_tool("apitestka_run_action", {"actions": []})


def test_har_import_tool(tmp_path):
    har_path = tmp_path / "out.har"
    har_path.write_text(json.dumps({"log": {"entries": []}}), encoding="utf-8")
    result = dispatch_tool("apitestka_har_import", {"file_path": str(har_path)})
    assert result == []


@pytest.fixture
def recorded(mock_url, tmp_path):
    """One recorded request, a contract made from it, and an OpenAPI document with one more operation."""
    test_record_instance.clean_record()
    dispatch_tool("apitestka_test_api", {"url": f"{mock_url}/get"})
    contract = write_contract(str(tmp_path / "contract.json"), "web", "api")
    spec = tmp_path / "openapi.json"
    operation = {"responses": {"200": {"description": "ok"}}}
    spec.write_text(json.dumps({"openapi": "3.0.3", "info": {"title": "t", "version": "1"},
                                "paths": {"/get": {"get": operation}, "/post": {"post": operation}}}),
                    encoding="utf-8")
    yield contract, str(spec)
    test_record_instance.clean_record()


def test_check_spec_tool(recorded):
    _contract, spec = recorded
    result = dispatch_tool("apitestka_check_spec", {"spec_path": spec})
    assert (result["ok"], result["coverage"], result["uncovered"]) == (True, 0.5, ["POST /post"])
    result = dispatch_tool("apitestka_check_spec", {"spec_path": spec, "min_coverage": 0.8})
    assert result["ok"] is False
    assert result["failures"]
    json.dumps(result)


def test_verify_contract_tool(recorded, mock_url):
    contract, _spec = recorded
    assert dispatch_tool("apitestka_verify_contract", {"contract_path": contract, "base_url": mock_url})["ok"] is True
    result = dispatch_tool("apitestka_verify_contract",
                           {"contract_path": contract, "base_url": "http://127.0.0.1:1", "timeout": 5})
    assert result["ok"] is False
    json.dumps(result)


def test_compare_contract_tool(recorded, tmp_path):
    contract, spec = recorded
    arguments = {"contract_path": contract, "openapi_path": spec}
    assert dispatch_tool("apitestka_compare_contract", arguments)["ok"] is True
    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"paths": {}}), encoding="utf-8")
    result = dispatch_tool("apitestka_compare_contract", {**arguments, "openapi_path": str(empty)})
    assert result["ok"] is False
    json.dumps(result)


@pytest.mark.parametrize("tool, arguments", [
    ("apitestka_check_spec", {"spec_path": "missing.json"}),
    ("apitestka_verify_contract", {"contract_path": "missing.json", "base_url": "http://x.invalid"}),
    ("apitestka_compare_contract", {"contract_path": "missing.json", "openapi_path": "missing.json"})])
def test_a_missing_document_is_an_error(tool, arguments):
    with pytest.raises(APITesterException, match="missing.json"):
        dispatch_tool(tool, arguments)
