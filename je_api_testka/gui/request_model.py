"""
Qt-free model behind the GUI's request page.

:class:`RequestSpec` is what the page collects. :func:`send_request` fills its ``{{variable}}`` placeholders,
sends it, applies the checks and keeps the result in the test record, as an action of a file would;
:func:`describe_response` turns the response into what the viewer shows. :func:`spec_to_action` and
:func:`spec_from_action` translate between the page and an action file.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence

from je_api_testka.data.template_render import render_template
from je_api_testka.data.variable_store import variable_store
from je_api_testka.httpx_wrapper.async_httpx_method import test_api_method_httpx_async
from je_api_testka.httpx_wrapper.httpx_method import test_api_method_httpx
from je_api_testka.requests_wrapper.request_method import test_api_method_requests
from je_api_testka.utils.assert_result.result_check import field_mismatch
from je_api_testka.utils.exception.exceptions import APIAssertException, APITesterException
from je_api_testka.utils.test_record.test_record_class import test_record_instance

BACKEND_COMMANDS: Dict[str, str] = {"requests": "AT_test_api_method", "httpx": "AT_test_api_method_httpx",
                                    "httpx_async": "AT_delegate_async_httpx"}
BACKENDS = tuple(BACKEND_COMMANDS)
HTTP_METHODS = ("get", "post", "put", "patch", "delete", "head", "options")
SESSION_METHODS = tuple(f"session_{method}" for method in HTTP_METHODS)
DEFAULT_TIMEOUT_SECONDS: int = 10

BODY_NONE, BODY_JSON, BODY_FORM, BODY_TEXT = "none", "json", "form", "text"
BODY_MODES = (BODY_NONE, BODY_JSON, BODY_FORM, BODY_TEXT)
AUTH_NONE, AUTH_BASIC, AUTH_BEARER, AUTH_HEADER, AUTH_QUERY = "none", "basic", "bearer", "header", "query"
AUTH_KINDS = (AUTH_NONE, AUTH_BASIC, AUTH_BEARER, AUTH_HEADER, AUTH_QUERY)

_SERVER_ERROR: int = 500
_CLIENT_ERROR: int = 400
_REDIRECT: int = 300
_KILOBYTE: int = 1024
# The page shows every response, so the wrapper must not turn an error status into a failure of its own.
_ANY_STATUS = {"status_code": {"$gte": 0}}


def parse_json_field(text: str, field_name: str) -> Optional[Any]:
    """
    Parse a JSON input box; an empty box is ``None``.

    :raises ValueError: naming ``field_name`` when the text is not JSON.
    """
    text = text.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"{field_name}: not valid JSON ({error.msg}, line {error.lineno})") from error


@dataclass(frozen=True)
class RequestAuth:
    """``name`` is the user, header or parameter; ``secret`` the password, token or key."""

    kind: str = AUTH_NONE
    name: str = ""
    secret: str = field(default="", repr=False)


@dataclass
class RequestSpec:
    """One request as the request page describes it."""

    method: str
    url: str
    backend: str = "httpx"
    params: Dict[str, Any] = field(default_factory=dict)
    headers: Dict[str, Any] = field(default_factory=dict)
    body_mode: str = BODY_NONE
    body: Any = None
    auth: RequestAuth = RequestAuth()
    timeout: int = DEFAULT_TIMEOUT_SECONDS
    verify: bool = True
    allow_redirects: bool = False
    soap: bool = False
    checks: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class CheckResult:
    """One check of a response; ``problem`` is ``None`` when it holds."""

    field: str
    problem: Optional[str] = None


@dataclass
class RequestOutcome:
    """The recorded response data and what the checks said about it."""

    data: Dict[str, Any]
    checks: List[CheckResult] = field(default_factory=list)

    @property
    def problems(self) -> List[str]:
        """What is wrong, one line per failed check."""
        return [check.problem for check in self.checks if check.problem]


def request_options(spec: RequestSpec) -> Dict[str, Any]:
    """Return the keyword arguments every backend shares, with the placeholders still in them."""
    params, headers = dict(spec.params), dict(spec.headers)
    options: Dict[str, Any] = {}
    auth = spec.auth
    if auth.kind == AUTH_BASIC:
        options["auth"] = [auth.name, auth.secret]
    elif auth.kind == AUTH_BEARER:
        headers["Authorization"] = f"Bearer {auth.secret}"
    elif auth.kind == AUTH_HEADER:
        headers[auth.name] = auth.secret
    elif auth.kind == AUTH_QUERY:
        params[auth.name] = auth.secret
    if spec.body_mode == BODY_JSON and spec.body is not None:
        options["json"] = spec.body
    elif spec.body_mode in (BODY_FORM, BODY_TEXT) and spec.body:
        options["data"] = spec.body
    return {**{name: value for name, value in (("params", params), ("headers", headers)) if value}, **options}


def _switches(spec: RequestSpec) -> Dict[str, Any]:
    redirects = "allow_redirects" if spec.backend == "requests" else "follow_redirects"
    switches = {"timeout": spec.timeout, "verify": spec.verify, redirects: spec.allow_redirects}
    return {**switches, "soap": spec.soap} if spec.backend == "requests" else switches


def spec_to_action(spec: RequestSpec) -> list:
    """
    Return the action that sends ``spec``.

    :raises APITesterException: when the URL is empty.
    """
    if not spec.url.strip():
        raise APITesterException("the URL is empty")
    defaults = {"verify": True, "allow_redirects": False, "follow_redirects": False, "soap": False}
    switches = {name: value for name, value in _switches(spec).items() if defaults.get(name) is not value}
    action = {"http_method": spec.method, "test_url": spec.url.strip(), **request_options(spec), **switches}
    if spec.checks:
        action["result_check_dict"] = spec.checks
    return [BACKEND_COMMANDS[spec.backend], action]


def _body_of(options: Mapping[str, Any]) -> tuple:
    if options.get("json") is not None:
        return BODY_JSON, options["json"]
    data = options.get("data") or options.get("content")
    if not data:
        return BODY_NONE, None
    return (BODY_FORM, dict(data)) if isinstance(data, Mapping) else (BODY_TEXT, str(data))


def spec_from_action(action: Sequence[Any]) -> RequestSpec:
    """
    Return the request an HTTP action sends; options the page has no place for are left out.

    :raises APITesterException: when it is not an HTTP request action.
    """
    backend = next((name for name, command in BACKEND_COMMANDS.items() if action and action[0] == command), None)
    options = action[1] if len(action) > 1 else None
    if backend is None or not isinstance(options, dict):
        raise APITesterException("this is not an HTTP request action")
    mode, body = _body_of(options)
    auth = options.get("auth")
    return RequestSpec(
        method=str(options.get("http_method") or "get").lower(), url=str(options.get("test_url") or ""),
        backend=backend, params=dict(options.get("params") or {}), headers=dict(options.get("headers") or {}),
        body_mode=mode, body=body, timeout=options.get("timeout") or DEFAULT_TIMEOUT_SECONDS,
        auth=RequestAuth(AUTH_BASIC, str(auth[0]), str(auth[1])) if isinstance(auth, (list, tuple)) else RequestAuth(),
        verify=options.get("verify") is not False, soap=bool(options.get("soap")),
        allow_redirects=bool(options.get("allow_redirects") or options.get("follow_redirects")),
        checks=options.get("result_check_dict"))


def _call_backend(spec: RequestSpec, options: Dict[str, Any]) -> Any:
    if spec.backend == "requests":
        return test_api_method_requests(**options)
    if spec.backend == "httpx":
        return test_api_method_httpx(**options)
    if spec.backend == "httpx_async":
        return asyncio.run(test_api_method_httpx_async(**options))
    raise APITesterException(f"unknown backend {spec.backend!r}; expected one of {BACKENDS}")


def _last_failure() -> str:
    failures = test_record_instance.error_record_list
    return str(failures[-1][1]) if failures else "the request failed"


def _keep(options: Mapping[str, Any], outcome: RequestOutcome, expects_status: bool) -> None:
    """Put the outcome in the test record: an error status nobody expects is a failure, as in an action file."""
    problems = list(outcome.problems)
    status = int(outcome.data.get("status_code") or 0)
    if not problems and not expects_status and status >= _CLIENT_ERROR:
        problems = [f"the response has the error status {status}"]
    if not problems:
        test_record_instance.test_record_list.append(outcome.data)
        return
    request = {"http_method": options["http_method"], "test_url": options["test_url"]}
    test_record_instance.add_failure([request, repr(APIAssertException(problems[0]))])


def send_request(spec: RequestSpec) -> RequestOutcome:
    """
    Send ``spec`` and return the response, whatever its status, with the result of every check.

    :raises APITesterException: when the URL is empty, a variable is not set, or no response came back
        (that failure is also in the test record).
    """
    if not spec.url.strip():
        raise APITesterException("the URL is empty")
    options = {"http_method": spec.method, "test_url": spec.url.strip(), **request_options(spec), **_switches(spec)}
    options = render_template(options, store=variable_store, strict=True)
    if "auth" in options:
        options["auth"] = tuple(options["auth"])
    checks = render_template(spec.checks or {}, store=variable_store, strict=True)
    result = _call_backend(spec, {**options, "record_request_info": False, "result_check_dict": _ANY_STATUS})
    if not isinstance(result, dict) or not isinstance(result.get("response_data"), dict):
        raise APITesterException(_last_failure())
    data = result["response_data"]
    outcome = RequestOutcome(data, [CheckResult(name, field_mismatch(data, name, expected))
                                    for name, expected in checks.items()])
    _keep(options, outcome, "status_code" in checks)
    return outcome


@dataclass
class ResponseView:
    """What the response viewer shows for one response."""

    status: int
    status_class: str
    elapsed_ms: float
    size: str
    body: str
    headers: str


def _status_class(status: int) -> str:
    if status >= _SERVER_ERROR:
        return "server-error"
    if status >= _CLIENT_ERROR:
        return "client-error"
    if status >= _REDIRECT:
        return "redirect"
    return "success"


def readable_size(size: int) -> str:
    """``512 B``, ``1.5 KB``, ``2.0 MB``."""
    if size < _KILOBYTE:
        return f"{size} B"
    kilobytes = size / _KILOBYTE
    return f"{kilobytes:.1f} KB" if kilobytes < _KILOBYTE else f"{kilobytes / _KILOBYTE:.1f} MB"


def pretty_body(text: str) -> str:
    """Return JSON indented and any other text as it is."""
    try:
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False) if text else ""
    except json.JSONDecodeError:
        return text


def describe_response(response_data: Mapping[str, Any]) -> ResponseView:
    """Summarize recorded response data: status, time, size, pretty body and header lines."""
    headers = response_data.get("headers") or {}
    content = response_data.get("content") or b""
    status = int(response_data.get("status_code") or 0)
    return ResponseView(status, _status_class(status), float(response_data.get("request_time_sec") or 0.0) * 1000,
                        readable_size(len(content) if isinstance(content, (bytes, str)) else 0),
                        pretty_body(str(response_data.get("text") or "")),
                        "\n".join(f"{name}: {value}" for name, value in dict(headers).items()))
