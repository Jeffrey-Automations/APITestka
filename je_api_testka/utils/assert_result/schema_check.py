"""
Optional schema-style assertions:

* :func:`check_json_schema` validates a payload against a JSON Schema document
  using the optional ``jsonschema`` package.
* :func:`check_jsonpath` matches values located by a JSONPath expression using
  the optional ``jsonpath-ng`` package.
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from je_api_testka.utils.exception.exceptions import APIAssertException, APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

JSONSCHEMA_NOT_INSTALLED: str = (
    "jsonschema package is not installed. Install with `pip install jsonschema`."
)
JSONPATH_NOT_INSTALLED: str = (
    "jsonpath-ng package is not installed. Install with `pip install jsonpath-ng`."
)


def _import_jsonschema():
    try:
        import jsonschema  # type: ignore
        return jsonschema
    except ImportError as error:
        apitestka_logger.error(f"schema_check import jsonschema failed: {repr(error)}")
        raise APITesterException(JSONSCHEMA_NOT_INSTALLED) from error


def _import_jsonpath_ng():
    try:
        from jsonpath_ng import parse  # type: ignore
        return parse
    except ImportError as error:
        apitestka_logger.error(f"schema_check import jsonpath_ng failed: {repr(error)}")
        raise APITesterException(JSONPATH_NOT_INSTALLED) from error


def json_schema_error(payload: Any, schema: dict) -> Optional[str]:
    """Return the first way ``payload`` breaks ``schema``, or ``None`` when it satisfies it."""
    jsonschema = _import_jsonschema()
    try:
        jsonschema.validate(instance=payload, schema=schema)
    except jsonschema.ValidationError as error:
        return str(error.message)
    return None


def check_json_schema(payload: Any, schema: dict) -> None:
    """Raise :class:`APIAssertException` if ``payload`` does not satisfy ``schema``."""
    apitestka_logger.info("schema_check check_json_schema")
    problem = json_schema_error(payload, schema)
    if problem is not None:
        apitestka_logger.error("json schema validation failed")
        raise APIAssertException(f"json schema validation failed: {problem}")


def find_jsonpath(payload: Any, expression: str) -> list:
    """Return every value ``expression`` matches in ``payload``."""
    parse = _import_jsonpath_ng()
    return [match.value for match in parse(expression).find(payload)]


def check_jsonpath(
    payload: Any,
    expression: str,
    expected: Optional[Any] = None,
    expected_in: Optional[Iterable[Any]] = None,
) -> list:
    """
    Evaluate ``expression`` against ``payload`` and optionally assert.

    * ``expected``: every match must equal this value.
    * ``expected_in``: every match must be one of these values.

    Returns the list of matched values for further use.
    """
    apitestka_logger.info(
        f"schema_check check_jsonpath expression: {expression}"
    )
    matches = find_jsonpath(payload, expression)
    if not matches:
        message = f"jsonpath {expression} matched nothing"
        apitestka_logger.error(f"jsonpath check failed: {expression}")
        raise APIAssertException(message)
    if expected is not None:
        for value in matches:
            if value != expected:
                message = f"jsonpath {expression} expected {expected} but got {value}"
                apitestka_logger.error(f"jsonpath check failed: {expression}")
                raise APIAssertException(message)
    if expected_in is not None:
        allowed = list(expected_in)
        for value in matches:
            if value not in allowed:
                message = f"jsonpath {expression} value {value} not in {allowed}"
                apitestka_logger.error(f"jsonpath check failed: {expression}")
                raise APIAssertException(message)
    return matches
