"""
Keep credentials and payloads out of log lines.

The log file outlives the run and is shared by every process on the account, so a
log line names what ran (method, URL, option names, error) and never carries header
values, bodies, cookies or variable values. :func:`describe_action` and
:func:`option_names` say which options were given without their values;
:func:`scrub` masks the credentials a URL or an error text can still contain.

A report does show headers and bodies. :func:`mask_secrets` masks the values that go by
a credential's name in them (``password``, ``access_token``, ``X-Api-Key``) and keeps the rest.
"""
from __future__ import annotations

import base64
import json
import re
from typing import Any, Iterable, List, Mapping

REDACTED: str = "[REDACTED]"

#: Header names whose values are masked wherever headers are kept (compared in lower case).
SENSITIVE_HEADERS = frozenset(("authorization", "proxy-authorization", "cookie", "set-cookie", "x-api-key"))

#: The only action arguments whose value is logged; every other one is logged by name.
_SHOWN_ARGUMENTS = ("http_method", "method", "test_url", "url", "target", "file_path")

_SENSITIVE_WORD = (r"(?:token|secret|passw(?:or)?d|passphrase|pwd|api[_\-]?key|signature|credential|"
                   r"access[_\-]?key|private[_\-]?key|session[_\-]?id)")
# Starts at the word itself and is bounded, so a long run of letters (base64 in a body) is read once.
_SENSITIVE_NAME = rf"{_SENSITIVE_WORD}[\w.\-]{{0,64}}"
_QUERY_VALUE = re.compile(rf"(?i)({_SENSITIVE_NAME}=)[^&\s'\"<>)]+")
_USER_INFO = re.compile(r"(://[^/\s:@'\"]*:)[^/\s@'\"]+(@)")
_AUTH_SCHEME = re.compile(r"(?i)\b(bearer|basic)\s+[\w\-.~+/=]+")
# In a body "basic" and "bearer" are also words of prose, so _mask_auth_value looks at what follows them.
_BODY_AUTH_SCHEME = re.compile(r"(?i)\b(bearer|basic)\s+([\w\-.~+/=]+)")
_TOKEN_LENGTH: int = 20
_DIGIT = re.compile(r"\d")
_NAMED = re.compile(_SENSITIVE_WORD, re.IGNORECASE)
_COUNTS_TOKENS = re.compile(r"(?i)token")
# "password": "x" in JSON, in JSON inside a JSON string (\"password\": \"x\") and in a Python repr.
_QUOTED_VALUE = re.compile(
    rf"(?i)((?:{_SENSITIVE_NAME}|authorization|cookie)(\\*[\"'])\s*:\s*\2)(?:(?!\2)(?:\\.|[^\\]))+")
# <wsse:Password Type="...">x</wsse:Password>
_ELEMENT_VALUE = re.compile(
    rf"(?i)(<[\w.\-:]{{0,64}}{_SENSITIVE_NAME}(?:\s[^<>]{{0,512}})?>)(?:<!\[CDATA\[[^\]]*\]\]>|[^<]+)")
# What a failed check says about a field: "json.access_token: value should be a but value was b".
_CHECKED_VALUE = re.compile(
    rf"(?is)({_SENSITIVE_WORD}[\[\]\w.'\"\-]{{0,128}}: (?:value should be|should match|does not match the schema:)).*")


def scrub(value: object) -> str:
    """Return ``value`` as text with URL passwords, secret query values and auth tokens masked."""
    text = _USER_INFO.sub(rf"\1{REDACTED}\2", str(value))
    text = _QUERY_VALUE.sub(rf"\1{REDACTED}", text)
    return _AUTH_SCHEME.sub(rf"\1 {REDACTED}", text)


def _is_sensitive(name: object) -> bool:
    text = str(name)
    return text.lower() in SENSITIVE_HEADERS or _NAMED.search(text) is not None


def _hidden(name: str, value: Any) -> Any:
    """``value`` of a sensitive ``name``: every text in it masked, and numbers unless they count tokens."""
    if isinstance(value, Mapping):
        return {key: _hidden(name, item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_hidden(name, item) for item in value]
    if value is None or isinstance(value, bool) or value in ("", b""):
        return value
    if isinstance(value, (int, float)) and _COUNTS_TOKENS.search(name):
        return value
    return REDACTED


def _is_name_and_password(value: str) -> bool:
    """Whether ``value`` is what basic authorization sends: ``name:password`` in base64."""
    try:
        return ":" in base64.b64decode(value, validate=True).decode("utf-8")
    except ValueError:  # not base64, or not text
        return False


def _mask_auth_value(match: re.Match[str]) -> str:
    """Mask a credential after ``Bearer`` or ``Basic`` and keep a word of prose."""
    scheme, value = match.groups()
    is_short_credential = _DIGIT.search(value) if scheme.lower() == "bearer" else _is_name_and_password(value)
    return f"{scheme} {REDACTED}" if len(value) >= _TOKEN_LENGTH or is_short_credential else match.group(0)


def _mask_text(text: str) -> str:
    """JSON text is masked as the value it holds and keeps its spelling when nothing in it is secret."""
    if text.lstrip()[:1] in ("{", "["):
        try:
            value = json.loads(text)
            masked = mask_secrets(value)
        except ValueError:
            pass
        except RecursionError:
            return REDACTED
        else:
            return text if masked == value else json.dumps(masked, ensure_ascii=False)
    for pattern, replacement in ((_USER_INFO, rf"\1{REDACTED}\2"), (_CHECKED_VALUE, rf"\1 {REDACTED}"),
                                 (_QUOTED_VALUE, rf"\1{REDACTED}"), (_ELEMENT_VALUE, rf"\1{REDACTED}"),
                                 (_QUERY_VALUE, rf"\1{REDACTED}"), (_BODY_AUTH_SCHEME, _mask_auth_value)):
        text = pattern.sub(replacement, text)
    return text


def mask_secrets(value: Any) -> Any:
    """
    Return a copy of ``value`` with everything that goes by a credential's name masked.

    Works on mappings, lists, JSON, form, XML and plain text, and on ``bytes`` that are UTF-8. A secret under
    any other name, or in the path of a URL, cannot be told from data and stays.
    """
    if isinstance(value, str):
        return _mask_text(value)
    if isinstance(value, (bytes, bytearray)):
        try:
            return _mask_text(bytes(value).decode("utf-8")).encode("utf-8")
        except UnicodeDecodeError:
            return value
    if isinstance(value, Mapping):
        return {key: _hidden(str(key), item) if _is_sensitive(key) else mask_secrets(item)
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask_secrets(item) for item in value]
    return value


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
