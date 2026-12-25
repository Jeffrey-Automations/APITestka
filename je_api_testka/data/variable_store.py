"""
Thread-safe variable store and JSONPath-style extraction from response payloads.

Used to chain requests in JSON action scripts: extract a value from the first
response, store under a name, then template into later requests via ``{{name}}``.
"""
from __future__ import annotations

import threading
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Dict, Iterator, List, Mapping, Optional, Tuple


class VariableStore:
    """
    A globally accessible, thread-safe key/value mapping.

    :meth:`scope` lays extra variables over it for one block (a row of a data-driven run). Only
    the code running in that block, and the threads it starts through the parallel runner, see them.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._values: Dict[str, Any] = {}
        self._scopes: ContextVar[Tuple[Dict[str, Any], ...]] = ContextVar("apitestka_variable_scopes", default=())

    def _layers(self) -> List[Dict[str, Any]]:
        """The visible mappings, innermost scope first and the shared values last."""
        return [*reversed(self._scopes.get()), self._values]

    @contextmanager
    def scope(self, values: Mapping[str, Any]) -> Iterator[None]:
        """Make ``values`` visible inside the block; they hide shared variables of the same name."""
        token = self._scopes.set((*self._scopes.get(), dict(values)))
        try:
            yield
        finally:
            self._scopes.reset(token)

    def set(self, name: str, value: Any) -> None:
        """Set a variable."""
        with self._lock:
            holder = next((layer for layer in self._layers() if name in layer), self._values)
            holder[name] = value

    def get(self, name: str, default: Any = None) -> Any:
        """The value of a variable, or ``default``."""
        with self._lock:
            return next((layer[name] for layer in self._layers() if name in layer), default)

    def delete(self, name: str) -> None:
        """Remove a variable; one that does not exist is ignored."""
        with self._lock:
            for layer in self._layers():
                layer.pop(name, None)

    def clear(self) -> None:
        """Remove every variable."""
        with self._lock:
            for layer in self._layers():
                layer.clear()

    def snapshot(self) -> Dict[str, Any]:
        """A copy of every variable by name."""
        with self._lock:
            merged: Dict[str, Any] = {}
            for layer in reversed(self._layers()):
                merged.update(layer)
            return merged


variable_store = VariableStore()


_MISSING = object()


def _split_segment(raw: str) -> Optional[tuple]:
    """Split ``foo[3]`` into ``("foo", 3)``; return ``None`` for malformed input."""
    if "[" not in raw or not raw.endswith("]"):
        return raw, None
    segment, raw_index = raw[:-1].split("[", 1)
    try:
        return segment, int(raw_index)
    except ValueError:
        return None


def _step_dict(cursor: Any, segment: str) -> Any:
    if not segment:
        return cursor
    if not isinstance(cursor, dict) or segment not in cursor:
        return _MISSING
    return cursor[segment]


def _step_list(cursor: Any, index: Optional[int]) -> Any:
    if index is None:
        return cursor
    if not isinstance(cursor, list) or index >= len(cursor):
        return _MISSING
    return cursor[index]


def extract_from_payload(payload: Any, path: str) -> Optional[Any]:
    """
    Walk a dotted path into ``payload``. ``a.b[0].c`` -> ``payload['a']['b'][0]['c']``.

    Returns ``None`` if any segment is missing or malformed.
    """
    if not path:
        return payload
    cursor: Any = payload
    for raw in path.split("."):
        split = _split_segment(raw)
        if split is None:
            return None
        segment, index = split
        cursor = _step_dict(cursor, segment)
        if cursor is _MISSING:
            return None
        cursor = _step_list(cursor, index)
        if cursor is _MISSING:
            return None
    return cursor


def extract_and_store(response: dict, path: str, name: str) -> Any:
    """
    Extract from ``response`` and persist into the global :data:`variable_store`.

    When the path leads nowhere the result is ``None`` and the variable is left undefined, so an
    action that uses it fails instead of sending an empty value or one from an earlier response.
    """
    value = extract_from_payload(response, path)
    if value is None:
        variable_store.delete(name)
    else:
        variable_store.set(name, value)
    return value
