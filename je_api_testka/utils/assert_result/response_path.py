"""
Look up one value of a recorded response by path.

A path is a recorded field (``status_code``, ``text``...), a dotted path below one
(``json.data.items[0].id``, ``headers.Content-Type``, ``cookies.session``) or a
JSONPath expression over the JSON body (``$.data.items[*].id``, needs the ``schema``
extra). Used by ``result_check_dict`` and by the ``extract`` step option.
"""
from __future__ import annotations

import json
import re
from typing import Any, List, Mapping

from je_api_testka.utils.assert_result.schema_check import find_jsonpath

#: Returned by :func:`resolve_path` when the path leads nowhere (``None`` is a value a body can hold).
MISSING: Any = object()

JSONPATH_PREFIX: str = "$"
_JSON_FIELD: str = "json"
_HEADERS_FIELD: str = "headers"
_SEGMENT = re.compile(r"([^.\[\]]+)|\[(-?\d+)\]")


def response_json(result: Mapping[str, Any]) -> Any:
    """Return the JSON body of a recorded response; ``MISSING`` when the body is not JSON."""
    if result.get(_JSON_FIELD) is not None:
        return result[_JSON_FIELD]
    try:
        return json.loads(result.get("text") or "")
    except (TypeError, ValueError):
        return MISSING


def _step(cursor: Any, name: str, index: str) -> Any:
    if index:
        position = int(index)
        in_range = isinstance(cursor, list) and -len(cursor) <= position < len(cursor)
        return cursor[position] if in_range else MISSING
    if isinstance(cursor, Mapping) and name in cursor:
        return cursor[name]
    return MISSING


def path_segments(path: str) -> List[str]:
    """Return the steps of ``a.b[0].c`` one by one: ``["a", "b", "0", "c"]``."""
    return [name or index for name, index in _SEGMENT.findall(path)]


def walk_path(value: Any, path: str) -> Any:
    """Follow ``a.b[0].c`` into nested mappings and lists; ``MISSING`` when a step does not exist."""
    cursor = value
    for name, index in _SEGMENT.findall(path):
        cursor = _step(cursor, name, index)
        if cursor is MISSING:
            return MISSING
    return cursor


def _header(headers: Any, name: str) -> Any:
    """Header names are case-insensitive and may contain dots, so the rest of the path is one name."""
    if not isinstance(headers, Mapping):
        return MISSING
    wanted = name.lower()
    return next((value for key, value in headers.items() if str(key).lower() == wanted), MISSING)


def _jsonpath(result: Mapping[str, Any], expression: str) -> Any:
    body = response_json(result)
    if body is MISSING:
        return MISSING
    matches = find_jsonpath(body, expression)
    if not matches:
        return MISSING
    return matches[0] if len(matches) == 1 else matches


def resolve_path(result: Mapping[str, Any], path: str) -> Any:
    """
    Return the value ``path`` names in a recorded response, or ``MISSING``.

    A JSONPath expression with one match gives that value, with several the list of them.
    """
    if path in result:
        return result[path]
    if path.startswith(JSONPATH_PREFIX):
        return _jsonpath(result, path)
    field = re.split(r"[.\[]", path, maxsplit=1)[0]
    rest = path[len(field):]
    if field == _JSON_FIELD:
        body = response_json(result)
        return MISSING if body is MISSING else walk_path(body, rest)
    if field == _HEADERS_FIELD:
        return _header(result.get(_HEADERS_FIELD), rest.removeprefix("."))
    return walk_path(result, path)
