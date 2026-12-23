"""
The GUI's environments: named sets of variables, one of which can be active.

They use the profile format of ``apitestka run --env``: a value ``{"$env": "NAME"}`` stands for an environment
variable, stays as it is here and in exported files, and is read only when the environment is activated.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping

from je_api_testka.data.env_profile import is_env_reference, resolve_profile_value
from je_api_testka.data.variable_store import variable_store


@dataclass
class EnvironmentDefinition:
    """One named environment."""

    name: str
    values: Dict[str, Any] = field(default_factory=dict)


def _write(file_path: str, content: Any) -> Path:
    target = Path(file_path)
    target.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


class EnvManagerModel:
    """The environments, and the variables the active one put in the variable store."""

    def __init__(self) -> None:
        self._envs: Dict[str, EnvironmentDefinition] = {}
        self._active: str = ""
        self._applied: Dict[str, Any] = {}

    @property
    def active(self) -> str:
        """The active environment's name, or ``""``."""
        return self._active

    def upsert(self, name: str, values: Mapping[str, Any]) -> None:
        """Add an environment or replace its values; :meth:`activate` applies the change to an active one."""
        self._envs[name] = EnvironmentDefinition(name=name, values=dict(values))

    def remove(self, name: str) -> None:
        """Delete an environment; an active one is deactivated first."""
        if self._active == name:
            self.deactivate()
        self._envs.pop(name, None)

    def rename(self, name: str, new_name: str) -> None:
        """
        Give an environment another name; it keeps its place and stays active.

        :raises ValueError: when ``new_name`` is taken.
        """
        if new_name in self._envs:
            raise ValueError(new_name)
        self._envs = {new_name if key == name else key: env for key, env in self._envs.items()}
        self._envs[new_name].name = new_name
        if self._active == name:
            self._active = new_name

    def values(self, name: str) -> Dict[str, Any]:
        """Return a copy of an environment's variables (empty for an unknown one)."""
        return dict(self._envs[name].values) if name in self._envs else {}

    def list_envs(self) -> List[EnvironmentDefinition]:
        """Return the environments in the order they were added."""
        return list(self._envs.values())

    def activate(self, name: str) -> None:
        """
        Put the environment's variables in the variable store, in place of those of the one active before.

        :raises KeyError: for an unknown environment.
        :raises APITesterException: when an environment variable it refers to is not set; nothing changes then.
        """
        values = {key: resolve_profile_value(key, value) for key, value in self._envs[name].values.items()}
        self.deactivate()
        for key, value in values.items():
            variable_store.set(key, value)
        self._active, self._applied = name, values

    def deactivate(self) -> None:
        """Take the active environment's variables out again, except those a test has changed since."""
        for key, value in self._applied.items():
            if variable_store.get(key) == value:
                variable_store.delete(key)
        self._active, self._applied = "", {}

    def export_to_file(self, file_path: str) -> Path:
        """Write every environment to one file, for :meth:`import_from_file`."""
        return _write(file_path, {env.name: env.values for env in self._envs.values()})

    def export_profile(self, name: str, file_path: str) -> Path:
        """Write one environment as a profile for ``apitestka run --env``."""
        return _write(file_path, self.values(name))

    def import_from_file(self, file_path: str) -> List[str]:
        """
        Read a file of :meth:`export_to_file`, or one profile, which takes the file's name; return the names.

        :raises TypeError: when the file does not hold a JSON object.
        """
        raw = json.loads(Path(file_path).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise TypeError("environment file must be a JSON object")
        several = bool(raw) and all(isinstance(value, dict) and not is_env_reference(value) for value in raw.values())
        environments = raw if several else {Path(file_path).stem: raw}
        for name, values in environments.items():
            self.upsert(name, values)
        return list(environments)
