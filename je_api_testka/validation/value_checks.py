"""Check the values of a request action that can be judged without sending it."""
from __future__ import annotations

from typing import Any, Iterator, Mapping, Tuple
from urllib.parse import urlparse

from je_api_testka.data.template_render import placeholder_roots
from je_api_testka.httpx_wrapper.httpx_method import http_method_dict as httpx_methods
from je_api_testka.requests_wrapper.request_method import http_method_dict as requests_methods
from je_api_testka.utils.assert_result.matchers import OPERATOR_PREFIX, is_operator_check, mismatch
from je_api_testka.utils.assert_result.response_path import JSONPATH_PREFIX
from je_api_testka.utils.assert_result.schema_check import find_jsonpath
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.redaction import scrub

ERROR: str = "error"
WARNING: str = "warning"
Finding = Tuple[str, str]
"""A level and a message."""

HTTP_METHODS: Mapping[str, Mapping[str, Any]] = {
    "AT_test_api_method": requests_methods,
    "AT_test_api_method_httpx": httpx_methods,
    "AT_delegate_async_httpx": httpx_methods,
}
_HTTP = ("http", "https")
_URL_SCHEMES = {**dict.fromkeys(HTTP_METHODS, _HTTP), "AT_test_api_method_sse": _HTTP,
                "AT_test_api_method_graphql": _HTTP, "AT_test_api_method_websocket": ("ws", "wss")}


def _path_problem(path: str) -> str:
    if not path.startswith(JSONPATH_PREFIX) or placeholder_roots(path):
        return ""
    try:
        find_jsonpath({}, path)
    except Exception as error:  # noqa: BLE001 - jsonpath-ng raises its own and plain exceptions for a bad expression
        return f"{path}: {error}"
    return ""


def _expected_problem(expected: Any) -> str:
    """Try the operators on an empty text: a wrong operand raises whatever it is compared with."""
    for operator, operand in expected.items():
        if placeholder_roots(operand):
            continue
        try:
            mismatch("", {operator: operand})
        except (APITesterException, TypeError) as error:
            return f"{operator}: {error}" if isinstance(error, TypeError) else str(error)
    return ""


def check_problems(checks: Any) -> Iterator[Finding]:
    """Yield what is wrong with a ``result_check_dict``."""
    if checks is None or isinstance(checks, str):  # a string can be a placeholder
        return
    if not isinstance(checks, Mapping):
        yield ERROR, "result_check_dict must be an object"
        return
    for path, expected in checks.items():
        problem = _path_problem(path)
        if problem:
            yield ERROR, f"result_check_dict: {problem}"
        elif is_operator_check(expected):
            problem = _expected_problem(expected)
            if problem:
                yield ERROR, f"result_check_dict: {path}: {problem}"
        elif isinstance(expected, Mapping) and any(str(key).startswith(OPERATOR_PREFIX) for key in expected):
            yield WARNING, f"result_check_dict: {path}: operators and other keys are mixed, so nothing is an operator"


def _method_is_wrong(name: str, method: Any) -> bool:
    if name not in HTTP_METHODS or method is None or placeholder_roots(method):
        return False
    return not isinstance(method, str) or method.lower() not in HTTP_METHODS[name]


def _url_is_wrong(name: str, url: Any) -> bool:
    if name not in _URL_SCHEMES or not isinstance(url, str) or url.lstrip().startswith("{{"):
        return False
    return urlparse(url).scheme not in _URL_SCHEMES[name]


def request_problems(name: str, arguments: Mapping[str, Any]) -> Iterator[Finding]:
    """Yield what is wrong with the method, the URL and the checks of a request action."""
    method, url = arguments.get("http_method"), arguments.get("test_url", arguments.get("url"))
    if _method_is_wrong(name, method):
        yield ERROR, f"http_method: {method!r} is not one of {', '.join(HTTP_METHODS[name])}"
    if _url_is_wrong(name, url):
        starts = " or ".join(f"{scheme}://" for scheme in _URL_SCHEMES[name])
        yield ERROR, f"the URL {scrub(url)!r} must start with {starts}"
    yield from check_problems(arguments.get("result_check_dict"))
