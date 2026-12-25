"""
Topological-sort an action list by declared dependencies.

Each action may include ``"id"`` and ``"depends_on": [<id>, ...]`` keys inside
its kwargs dict. ``order_actions`` returns a new list ordered so every action
runs after all of its dependencies.
"""
from __future__ import annotations

from typing import Dict, List

from je_api_testka.runner.metadata import action_kwargs
from je_api_testka.utils.exception.exceptions import APITesterExecuteException


def action_id(action: list) -> str:
    """Return the ``id`` an action declares, or an empty string."""
    candidate = (action_kwargs(action) or {}).get("id")
    return candidate if isinstance(candidate, str) else ""


def action_dependencies(action: list) -> List[str]:
    """Return the ids an action lists under ``depends_on``."""
    raw = (action_kwargs(action) or {}).get("depends_on") or []
    if isinstance(raw, str):
        return [raw]
    return [str(dep) for dep in raw]


def order_actions(actions: List[list]) -> List[list]:
    """Return ``actions`` topologically sorted by declared dependencies."""
    by_id: Dict[str, list] = {}
    for action in actions:
        identifier = action_id(action)
        if identifier:
            by_id[identifier] = action

    visiting: set = set()
    visited: set = set()
    ordered: List[list] = []

    def _visit(action: list) -> None:
        identifier = action_id(action)
        marker = identifier or id(action)
        if marker in visited:
            return
        if marker in visiting:
            raise APITesterExecuteException(f"dependency cycle detected at {identifier}")
        visiting.add(marker)
        for dep in action_dependencies(action):
            if dep in by_id:
                _visit(by_id[dep])
        visiting.discard(marker)
        visited.add(marker)
        ordered.append(action)

    for action in actions:
        _visit(action)
    return ordered
