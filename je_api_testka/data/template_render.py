"""
``{{var}}`` template substitution against the global VariableStore.

``{{name}}`` is a variable; ``{{user.id}}`` and ``{{items[0]}}`` reach into one that holds a mapping or
a list. :func:`render_template` always produces text and treats a missing variable as an empty string
unless ``strict``. :func:`resolve_variables` is what the executor applies to request actions: a missing
variable is an error, and a string that is only one placeholder takes the variable's own value.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping, Optional

from je_api_testka.data.variable_store import VariableStore, variable_store
from je_api_testka.utils.assert_result.response_path import MISSING, walk_path
from je_api_testka.utils.exception.exceptions import APIUndefinedVariableException

TEMPLATE_PATTERN = re.compile(r"\{\{\s*([\w.\[\]-]+)\s*\}\}")
_PATH_START = re.compile(r"[.\[]")


def variable_root(name: str) -> str:
    """Return the variable a placeholder starts from: ``user`` for ``user.address[0].city``."""
    return _PATH_START.split(name, maxsplit=1)[0]


def lookup_variable(name: str, store: Optional[VariableStore] = None) -> Any:
    """Return the variable called ``name``, else what the path ``name`` leads to, else ``MISSING``."""
    active_store = store or variable_store
    value = active_store.get(name, MISSING)
    if value is not MISSING:
        return value
    root = variable_root(name)
    parent = active_store.get(root, MISSING)
    return MISSING if parent is MISSING or root == name else walk_path(parent, name[len(root):])


def _required(name: str, store: Optional[VariableStore]) -> Any:
    value = lookup_variable(name, store)
    if value is MISSING:
        raise APIUndefinedVariableException(f"variable {name} is not defined")
    return value


def _required_text(name: str, store: Optional[VariableStore]) -> str:
    value = _required(name, store)
    if value is None:
        raise APIUndefinedVariableException(f"variable {name} has no value")
    return as_text(value)


def as_text(value: Any) -> str:
    """Return ``value`` the way it is written inside a request: strings as they are, the rest as JSON."""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)


def render_value(value: str, store: Optional[VariableStore] = None, strict: bool = False) -> str:
    """Substitute ``{{name}}`` placeholders inside a single string."""
    if not isinstance(value, str):
        return value

    def _replace(match: re.Match) -> str:
        name = match.group(1)
        result = lookup_variable(name, store)
        if result is MISSING or result is None:
            if strict:
                raise APIUndefinedVariableException(f"variable {name} is not defined")
            return ""
        return str(result)

    return TEMPLATE_PATTERN.sub(_replace, value)


def render_template(payload: Any, store: Optional[VariableStore] = None,
                    strict: bool = False) -> Any:
    """Recursively render ``{{var}}`` placeholders inside dicts/lists/strings."""
    if isinstance(payload, str):
        return render_value(payload, store=store, strict=strict)
    if isinstance(payload, dict):
        return {key: render_template(item, store=store, strict=strict)
                for key, item in payload.items()}
    if isinstance(payload, list):
        return [render_template(item, store=store, strict=strict) for item in payload]
    return payload


def resolve_variables(payload: Any, store: Optional[VariableStore] = None) -> Any:
    """
    Fill every placeholder of ``payload``; raise ``APIUndefinedVariableException`` for a missing one.

    ``"{{user_id}}"`` becomes the variable itself, so a number stays a number in a JSON body;
    ``"/users/{{user_id}}"`` becomes text. A variable without a value (``null``) can only stand alone.
    """
    if isinstance(payload, str):
        whole = TEMPLATE_PATTERN.fullmatch(payload.strip())
        if whole:
            return _required(whole.group(1), store)
        return TEMPLATE_PATTERN.sub(lambda match: _required_text(match.group(1), store), payload)
    if isinstance(payload, Mapping):
        return {key: resolve_variables(item, store) for key, item in payload.items()}
    if isinstance(payload, (list, tuple)):
        return [resolve_variables(item, store) for item in payload]
    return payload


def resolve_text(payload: Any, store: Optional[VariableStore] = None) -> Any:
    """Like :func:`resolve_variables`, for what can only be text on the wire: numbers become strings."""
    if isinstance(payload, str):
        whole = TEMPLATE_PATTERN.fullmatch(payload.strip())
        if whole is None:
            return resolve_variables(payload, store)
        value = _required(whole.group(1), store)
        return value if isinstance(value, (Mapping, list)) else _required_text(whole.group(1), store)
    if isinstance(payload, Mapping):
        return {key: resolve_text(item, store) for key, item in payload.items()}
    if isinstance(payload, (list, tuple)):
        return [resolve_text(item, store) for item in payload]
    return payload


def placeholder_roots(payload: Any) -> set[str]:
    """Return the names of the variables ``payload`` refers to."""
    if isinstance(payload, str):
        return {variable_root(name) for name in TEMPLATE_PATTERN.findall(payload)}
    if isinstance(payload, Mapping):
        payload = list(payload.values())
    if isinstance(payload, (list, tuple)):
        return set().union(*(placeholder_roots(item) for item in payload))
    return set()
