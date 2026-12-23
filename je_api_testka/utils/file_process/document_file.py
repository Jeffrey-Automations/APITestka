"""Read a JSON or YAML document written by another tool, for example an OpenAPI specification."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

YAML_SUFFIXES = (".yaml", ".yml")
YAML_NOT_INSTALLED: str = "reading YAML needs PyYAML. Install with `pip install 'je_api_testka[yaml]'`."
_TIMESTAMP_TAG: str = "tag:yaml.org,2002:timestamp"


def _with_text_keys(value: Any) -> Any:
    """JSON has only text keys; YAML reads the ``200:`` of a response as a number."""
    if isinstance(value, dict):
        return {str(key): _with_text_keys(item) for key, item in value.items()}
    return [_with_text_keys(item) for item in value] if isinstance(value, list) else value


def _parse_yaml(text: str) -> Any:
    try:
        import yaml  # type: ignore
    except ImportError as error:
        raise ValueError(YAML_NOT_INSTALLED) from error

    class _Loader(yaml.SafeLoader):
        """Builds plain data only, and leaves a date the text it is in JSON."""

    _Loader.yaml_implicit_resolvers = {
        first: [(tag, pattern) for tag, pattern in resolvers if tag != _TIMESTAMP_TAG]
        for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()}
    try:
        return _with_text_keys(yaml.load(text, Loader=_Loader))  # nosec B506 - a SafeLoader
    except yaml.YAMLError as error:
        raise ValueError(f"not valid YAML: {error}") from error
    except RecursionError as error:
        raise ValueError("the YAML document refers to itself") from error


def read_document(path: str) -> Any:
    """
    Return the content of a JSON file, or of a ``.yaml`` / ``.yml`` file (``yaml`` extra).

    :raises OSError: when the file cannot be read.
    :raises ValueError: when it is not valid, or PyYAML is missing.
    """
    file = Path(path)
    # Whoever runs the command names the file, directly or in a mock config of theirs; it may be anywhere.
    text = file.read_text(encoding="utf-8")  # NOSONAR S2083
    return _parse_yaml(text) if file.suffix.lower() in YAML_SUFFIXES else json.loads(text)
