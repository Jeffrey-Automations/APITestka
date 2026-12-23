"""
Keep credentials and payloads out of log lines.

The log file outlives the run and is shared by every process on the account, so a
log line names what ran (method, URL, option names, error) and never carries header
values, bodies, cookies or variable values. :func:`describe_action` and
:func:`option_names` say which options were given without their values;
:func:`scrub` masks the credentials a URL or an error text can still contain.
"""
from __future__ import annotations

import re
from typing import Iterable, List, Mapping

REDACTED: str = "[REDACTED]"

#: Header names whose values are masked wherever headers are kept (compared in lower case).
SENSITIVE_HEADERS = frozenset(("authorization", "proxy-authorization", "cookie", "set-cookie", "x-api-key"))

#: The only action arguments whose value is logged; every other one is logged by name.
_SHOWN_ARGUMENTS = ("http_method", "method", "test_url", "url", "target", "file_path")

_SENSITIVE_NAME = r"[\w.\-]*(?:token|secret|passw(?:or)?d|api[_\-]?key|signature|credential|access[_\-]?key)[\w.\-]*"
_QUERY_VALUE = re.compile(rf"(?i)({_SENSITIVE_NAME}=)[^&\s'\"<>)]+")
_USER_INFO = re.compile(r"(://[^/\s:@'\"]*:)[^/\s@'\"]+(@)")
_AUTH_SCHEME = re.compile(r"(?i)\b(bearer|basic)\s+[\w\-.~+/=]+")


def scrub(value: object) -> str:
    """Return ``value`` as text with URL passwords, secret query values and auth tokens masked."""
    text = _USER_INFO.sub(rf"\1{REDACTED}\2", str(value))
    text = _QUERY_VALUE.sub(rf"\1{REDACTED}", text)
    return _AUTH_SCHEME.sub(rf"\1 {REDACTED}", text)


def describe_error(error: BaseException) -> str:
    """Return ``repr(error)`` with credentials masked."""
    return scrub(repr(error))


def option_names(options: Iterable[str]) -> List[str]:
    """Return the names of keyword options, sorted; their values are never logged."""
    return sorted(str(name) for name in options)


def describe_action(action: object) -> str:
    """Return a log line for one action: its command, its target and the names of its other arguments."""
    if not isinstance(action, list) or not action:
        return f"<{type(action).__name__}>"
    arguments = action[1] if len(action) > 1 else {}
    if not isinstance(arguments, Mapping):
        return f"{action[0]} ({len(arguments) if isinstance(arguments, list) else 1} positional)"
    shown = [f"{name}={scrub(arguments[name])}" for name in _SHOWN_ARGUMENTS if name in arguments]
    hidden = option_names(name for name in arguments if name not in _SHOWN_ARGUMENTS)
    return " ".join([str(action[0]), *shown, f"options={hidden}"] if hidden else [str(action[0]), *shown])
