"""
Tool catalogue exposed by the APITestka MCP server.

Each entry has:
* ``name``         - tool name visible to the MCP client.
* ``description``  - short help string.
* ``input_schema`` - JSON Schema for the arguments object.
* ``handler``      - callable taking ``(arguments: dict)`` and returning a
                     JSON-serialisable result.

Defining the catalogue here (decoupled from the network layer) lets unit
tests dispatch tools without spinning up the actual MCP transport.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List

from je_api_testka.contract.commands import read_openapi
from je_api_testka.contract.openapi_compat import check_pact_against_openapi
from je_api_testka.contract.pact import read_pact
from je_api_testka.contract.verifier import DEFAULT_VERIFY_TIMEOUT_SECONDS, ProviderTarget, verify_pact
from je_api_testka.integrations.curl_import import curl_to_action
from je_api_testka.integrations.har_import import convert_har
from je_api_testka.spec.openapi_export import build_openapi, collect_records
from je_api_testka.spec.records_to_openapi import DEFAULT_SPEC_TITLE, DEFAULT_SPEC_VERSION
from je_api_testka.spec.spec_loop import check_records_against_spec
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.executor.action_executor import execute_action
from je_api_testka.utils.executor.request_action import build_request_action
from je_api_testka.utils.generate_report.markdown_report import render_markdown
from je_api_testka.utils.generate_report.report_records import shown_in_report
from je_api_testka.utils.test_record.test_record_class import test_record_instance
from je_api_testka.validation import check_document
from je_api_testka.validation.value_checks import ERROR


@dataclass
class MCPToolSpec:
    """One MCP tool exposed to the client."""

    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable[[Dict[str, Any]], Any]


def _handle_run_action(arguments: Dict[str, Any]) -> Any:
    actions = arguments.get("actions") or []
    if not isinstance(actions, list) or not actions:
        raise APITesterException("'actions' must be a non-empty list")
    record = execute_action(actions)
    return {key: _jsonable(value) for key, value in record.items()}


def _handle_validate_actions(arguments: Dict[str, Any]) -> dict:
    problems = check_document(arguments["actions"], arguments.get("variables") or ())
    return {"ok": not any(problem.level == ERROR for problem in problems), "problems": [asdict(p) for p in problems]}


def _handle_test_api(arguments: Dict[str, Any]) -> Any:
    action = build_request_action(
        arguments.get("method", "GET"), arguments["url"], headers=arguments.get("headers"),
        body=arguments.get("body"), timeout=arguments.get("timeout", 30),
    )
    record = execute_action([action])
    return {key: _jsonable(value) for key, value in record.items()}


def _handle_curl_to_action(arguments: Dict[str, Any]) -> Any:
    return curl_to_action(arguments["curl_command"])


def _handle_har_import(arguments: Dict[str, Any]) -> Any:
    return convert_har(arguments["file_path"])


def _handle_render_markdown(_arguments: Dict[str, Any]) -> str:
    return render_markdown()


def _report_paths(arguments: Dict[str, Any]) -> List[str]:
    report_paths = arguments.get("report_paths") or []
    if not isinstance(report_paths, list) or not all(isinstance(path, str) for path in report_paths):
        raise APITesterException("'report_paths' must be a list of file paths")
    return report_paths


def _handle_check_spec(arguments: Dict[str, Any]) -> dict:
    report = check_records_against_spec(collect_records(_report_paths(arguments)),
                                        read_openapi(arguments["spec_path"]))
    return report.to_dict(arguments.get("min_coverage", 0.0))


def _handle_verify_contract(arguments: Dict[str, Any]) -> dict:
    target = ProviderTarget(arguments["base_url"], provider_states_url=arguments.get("provider_states_url"),
                            timeout=arguments.get("timeout", DEFAULT_VERIFY_TIMEOUT_SECONDS))
    return verify_pact(read_pact(arguments["contract_path"]), target).to_dict()


def _handle_compare_contract(arguments: Dict[str, Any]) -> dict:
    return check_pact_against_openapi(read_pact(arguments["contract_path"]),
                                      read_openapi(arguments["openapi_path"])).to_dict()


def _handle_records_to_openapi(arguments: Dict[str, Any]) -> Any:
    return build_openapi(
        _report_paths(arguments),
        title=arguments.get("title", DEFAULT_SPEC_TITLE),
        version=arguments.get("version", DEFAULT_SPEC_VERSION),
    )


def _handle_clear_records(_arguments: Dict[str, Any]) -> dict:
    test_record_instance.clean_record()
    return {"cleared": True}


def _handle_get_records(_arguments: Dict[str, Any]) -> dict:
    return {
        "successes": [_jsonable(shown_in_report(record)) for record in test_record_instance.test_record_list],
        "failures": [_jsonable(shown_in_report(record)) for record in test_record_instance.error_record_list],
    }


def _jsonable(value: Any) -> Any:
    """Coerce nested values into JSON-serialisable form for the MCP transport."""
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        if isinstance(value, dict):
            return {str(k): _jsonable(v) for k, v in value.items()}
        if isinstance(value, list):
            return [_jsonable(v) for v in value]
        if hasattr(value, "__dict__"):
            return _jsonable(value.__dict__)
        return repr(value)


_REPORT_PATHS_SCHEMA: Dict[str, Any] = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Saved JSON success reports to read records from.",
}
_CONTRACT_PATH_SCHEMA: Dict[str, Any] = {"type": "string", "description": "Consumer contract (Pact JSON)."}

APITESTKA_TOOLS: List[MCPToolSpec] = [
    MCPToolSpec(
        name="apitestka_run_action",
        description="Execute an APITestka action list (executor JSON).",
        input_schema={
            "type": "object",
            "properties": {
                "actions": {
                    "type": "array",
                    "description": "List of [command, kwargs] pairs as understood by execute_action.",
                    "items": {"type": "array"},
                }
            },
            "required": ["actions"],
        },
        handler=_handle_run_action,
    ),
    MCPToolSpec(
        name="apitestka_validate_actions",
        description="Find the mistakes in an APITestka action list without sending anything. Use it before a run.",
        input_schema={
            "type": "object",
            "properties": {
                "actions": {"type": ["array", "object"],
                            "description": "A list of actions, or an object with api_testka and teardown lists."},
                "variables": {"type": "array", "items": {"type": "string"},
                              "description": "Names of variables that will be set before the run."},
            },
            "required": ["actions"],
        },
        handler=_handle_validate_actions,
    ),
    MCPToolSpec(
        name="apitestka_test_api",
        description="Issue a single HTTP request via the requests backend.",
        input_schema={
            "type": "object",
            "properties": {
                "method": {"type": "string", "default": "GET"},
                "url": {"type": "string"},
                "headers": {"type": "object"},
                "body": {},
                "timeout": {"type": "integer", "default": 30},
            },
            "required": ["url"],
        },
        handler=_handle_test_api,
    ),
    MCPToolSpec(
        name="apitestka_curl_to_action",
        description="Convert a curl command line into an APITestka action dict.",
        input_schema={
            "type": "object",
            "properties": {"curl_command": {"type": "string"}},
            "required": ["curl_command"],
        },
        handler=_handle_curl_to_action,
    ),
    MCPToolSpec(
        name="apitestka_har_import",
        description="Convert a HAR file into a list of APITestka actions.",
        input_schema={
            "type": "object",
            "properties": {"file_path": {"type": "string"}},
            "required": ["file_path"],
        },
        handler=_handle_har_import,
    ),
    MCPToolSpec(
        name="apitestka_render_markdown",
        description="Render the current test record as a Markdown report.",
        input_schema={"type": "object", "properties": {}},
        handler=_handle_render_markdown,
    ),
    MCPToolSpec(
        name="apitestka_records_to_openapi",
        description=(
            "Reconstruct an OpenAPI 3.x document from the current test record "
            "plus any saved JSON reports (<name>_success.json)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "version": {"type": "string"},
                "report_paths": _REPORT_PATHS_SCHEMA,
            },
        },
        handler=_handle_records_to_openapi,
    ),
    MCPToolSpec(
        name="apitestka_check_spec",
        description=(
            "Check the current test record plus any saved JSON reports against an OpenAPI JSON document: "
            "requests that do not fit it, undocumented requests and operations no test exercised. "
            "'ok' is false when the check fails."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "spec_path": {"type": "string", "description": "OpenAPI JSON document."},
                "report_paths": _REPORT_PATHS_SCHEMA,
                "min_coverage": {"type": "number", "minimum": 0, "maximum": 1, "default": 0,
                                 "description": "Share of documented operations the tests must exercise."},
            },
            "required": ["spec_path"],
        },
        handler=_handle_check_spec,
    ),
    MCPToolSpec(
        name="apitestka_verify_contract",
        description=(
            "Replay a consumer contract (Pact JSON) against a running provider and report every interaction. "
            "'ok' is false when one does not hold."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "contract_path": _CONTRACT_PATH_SCHEMA,
                "base_url": {"type": "string", "description": "Where the provider runs."},
                "provider_states_url": {"type": "string",
                                        "description": "Endpoint that sets up the provider states, if any."},
                "timeout": {"type": "number", "default": DEFAULT_VERIFY_TIMEOUT_SECONDS},
            },
            "required": ["contract_path", "base_url"],
        },
        handler=_handle_verify_contract,
    ),
    MCPToolSpec(
        name="apitestka_compare_contract",
        description=(
            "Compare a consumer contract (Pact JSON) with the provider's OpenAPI JSON document, without running "
            "the provider. 'ok' is false when an interaction does not fit."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "contract_path": _CONTRACT_PATH_SCHEMA,
                "openapi_path": {"type": "string", "description": "The provider's OpenAPI JSON document."},
            },
            "required": ["contract_path", "openapi_path"],
        },
        handler=_handle_compare_contract,
    ),
    MCPToolSpec(
        name="apitestka_clear_records",
        description="Clear the in-memory success and failure records.",
        input_schema={"type": "object", "properties": {}},
        handler=_handle_clear_records,
    ),
    MCPToolSpec(
        name="apitestka_get_records",
        description="Return the current success and failure records, with credentials masked.",
        input_schema={"type": "object", "properties": {}},
        handler=_handle_get_records,
    ),
]


def dispatch_tool(name: str, arguments: Dict[str, Any]) -> Any:
    """Look up a tool by name and invoke its handler."""
    for tool in APITESTKA_TOOLS:
        if tool.name == name:
            return tool.handler(arguments or {})
    raise APITesterException(f"unknown MCP tool {name}")
