"""
Environment profile loader.

A profile is a JSON file mapping variable names to values. ``load_env_profile``
reads the file, sets each entry into the global :data:`variable_store`, and
returns an :class:`EnvProfile` describing what was loaded.

A value written as ``{"$env": "API_TOKEN"}`` is read from that environment
variable, so a profile can be committed without the secrets it needs. Such
values are masked in the returned :class:`EnvProfile`.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from je_api_testka.data.variable_store import VariableStore, variable_store
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.redaction import REDACTED

ENV_REFERENCE_KEY: str = "$env"


@dataclass
class EnvProfile:
    """Loaded environment data plus the file it came from."""

    name: str
    values: Dict[str, str]
    source: Path


def _is_env_reference(value: Any) -> bool:
    return isinstance(value, dict) and set(value) == {ENV_REFERENCE_KEY}


def _profile_value(name: str, value: Any) -> Any:
    if not _is_env_reference(value):
        return value
    source = str(value[ENV_REFERENCE_KEY])
    if source not in os.environ:
        raise APITesterException(f"env profile: {name} needs the environment variable {source}, which is not set")
    return os.environ[source]


def load_env_profile(file_path: str, store: Optional[VariableStore] = None) -> EnvProfile:
    """Read ``file_path`` and apply each key/value into ``store``."""
    active_store = store or variable_store
    target = Path(file_path)
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError(f"env profile must be a JSON object, got {type(raw).__name__}")
    values = {key: _profile_value(key, value) for key, value in raw.items()}
    for key, value in values.items():
        active_store.set(key, value)
    shown = {key: REDACTED if _is_env_reference(raw[key]) else str(value) for key, value in values.items()}
    return EnvProfile(name=target.stem, values=shown, source=target)
