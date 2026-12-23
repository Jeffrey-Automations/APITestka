"""
Turn an OpenAPI 3.x document into runnable request actions, one per operation.

Path parameters, required query parameters, required headers and a JSON body are filled from the document's
examples, defaults or schema types; the operation's lowest declared 2xx status is expected.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping

from je_api_testka.contract.openapi_schema import operation_parameters
from je_api_testka.spec.examples import fill_path, parameter_example, request_body_example, success_status
from je_api_testka.utils.executor.request_action import build_request_action

HTTP_VERBS = ("get", "put", "post", "patch", "delete", "options", "head")
# OpenAPI describes these elsewhere, and says a header parameter with one of these names is ignored.
_IGNORED_HEADERS = frozenset(("accept", "content-type", "authorization"))


def server_url(spec: Mapping[str, Any]) -> str:
    """Return the first server's URL with the defaults of its variables, or ``""`` without a server."""
    servers = spec.get("servers") or [{}]
    url = str(servers[0].get("url", ""))
    for name, variable in (servers[0].get("variables") or {}).items():
        url = url.replace(f"{{{name}}}", str(variable.get("default", "")))
    return url.rstrip("/")


def _examples(parameters: List[dict], place: str, spec: Mapping[str, Any]) -> Dict[str, Any]:
    """Example values of the parameters in ``place``; an optional one is left out."""
    return {item["name"]: parameter_example(item, spec) for item in parameters
            if item.get("in") == place and (item.get("required") or place == "path")}


def operation_action(base_url: str, path: str, verb: str, path_item: dict, spec: dict) -> list:
    """Return the happy-path action of one operation."""
    operation = path_item[verb]
    parameters = operation_parameters(path_item, operation, spec)
    options: dict = {"result_check_dict": {"status_code": success_status(operation)}}
    query = _examples(parameters, "query", spec)
    if query:
        options["params"] = query
    headers = {name: str(value) for name, value in _examples(parameters, "header", spec).items()
               if name.lower() not in _IGNORED_HEADERS}
    return build_request_action(verb, f"{base_url}{fill_path(path, _examples(parameters, 'path', spec))}",
                                headers=headers, body=request_body_example(operation, spec), **options)


def openapi_actions(spec: dict, base_url: str = "") -> List[list]:
    """
    Return one happy-path action per operation.

    :param base_url: replaces the document's first server, for example ``{{base}}`` to set it per run.
    """
    base = base_url.rstrip("/") or server_url(spec)
    return [operation_action(base, path, verb, item, spec)
            for path, item in (spec.get("paths") or {}).items()
            for verb in HTTP_VERBS if isinstance((item or {}).get(verb), dict)]
