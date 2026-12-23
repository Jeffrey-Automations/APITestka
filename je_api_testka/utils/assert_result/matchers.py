"""
Operators for ``result_check_dict``.

An expected value is compared for equality unless it is an object whose keys all
start with ``$``; then each key is an operator and all of them must hold:
``{"$gte": 200, "$lt": 300}``. Compare a literal object that looks like that with
``{"$eq": {...}}``.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, Mapping, Optional

from je_api_testka.utils.assert_result.response_path import MISSING
from je_api_testka.utils.assert_result.schema_check import json_schema_error
from je_api_testka.utils.exception.exceptions import APITesterException

OPERATOR_PREFIX: str = "$"
_NUMBER_TYPES = (int, float)
_TYPE_CHECKS: Dict[str, Callable[[Any], bool]] = {
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, _NUMBER_TYPES) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
    "object": lambda value: isinstance(value, Mapping),
    "array": lambda value: isinstance(value, list),
    "null": lambda value: value is None,
}


def _ordered(compare: Callable[[Any, Any], bool]) -> Callable[[Any, Any], bool]:
    def _compare(actual: Any, operand: Any) -> bool:
        try:
            return compare(actual, operand)
        except TypeError:  # values of different types have no order, so the check fails
            return False
    return _compare


def _contains(actual: Any, operand: Any) -> bool:
    if isinstance(actual, str):
        return str(operand) in actual
    if isinstance(actual, (list, Mapping)):
        return operand in actual
    return False


def _regex(actual: Any, operand: Any) -> bool:
    try:
        return re.search(str(operand), str(actual)) is not None
    except re.error as error:
        raise APITesterException(f"$regex: {operand!r} is not a valid pattern: {error}") from error


def _length(actual: Any, operand: Any) -> bool:
    try:
        size = len(actual)
    except TypeError:
        return False
    return mismatch(size, operand) is None


def _type(actual: Any, operand: Any) -> bool:
    if operand not in _TYPE_CHECKS:
        raise APITesterException(f"$type: {operand!r} is not one of {sorted(_TYPE_CHECKS)}")
    return _TYPE_CHECKS[operand](actual)


_OPERATORS: Dict[str, Callable[[Any, Any], bool]] = {
    "$eq": lambda actual, operand: actual == operand,
    "$ne": lambda actual, operand: actual != operand,
    "$gt": _ordered(lambda actual, operand: actual > operand),
    "$gte": _ordered(lambda actual, operand: actual >= operand),
    "$lt": _ordered(lambda actual, operand: actual < operand),
    "$lte": _ordered(lambda actual, operand: actual <= operand),
    "$in": lambda actual, operand: actual in operand,
    "$not_in": lambda actual, operand: actual not in operand,
    "$contains": _contains,
    "$not_contains": lambda actual, operand: not _contains(actual, operand),
    "$regex": _regex,
    "$length": _length,
    "$type": _type,
}
_EXISTS: str = "$exists"
_SCHEMA: str = "$schema"
OPERATORS = (*_OPERATORS, _EXISTS, _SCHEMA)


def is_operator_check(expected: Any) -> bool:
    """True for a non-empty object whose keys all start with ``$``."""
    return isinstance(expected, Mapping) and bool(expected) and all(
        isinstance(key, str) and key.startswith(OPERATOR_PREFIX) for key in expected)


def _shown(actual: Any) -> str:
    return "missing" if actual is MISSING else repr(actual)


def _operator_mismatch(actual: Any, operator: str, operand: Any) -> Optional[str]:
    if operator == _EXISTS:
        wanted = "exist" if operand else "not exist"
        return None if (actual is not MISSING) == bool(operand) else f"should {wanted}"
    if operator not in OPERATORS:
        raise APITesterException(
            f"unknown operator {operator}; expected one of {', '.join(OPERATORS)}. "
            "Use $eq to compare with an object whose keys start with $")
    if actual is MISSING:
        return f"should match {operator} {operand!r} but is missing"
    if operator == _SCHEMA:
        problem = json_schema_error(actual, operand)
        return None if problem is None else f"does not match the schema: {problem}"
    if _OPERATORS[operator](actual, operand):
        return None
    return f"should match {operator} {operand!r} but value was {_shown(actual)}"


def mismatch(actual: Any, expected: Any) -> Optional[str]:
    """
    Return why ``actual`` does not meet ``expected``, or ``None`` when it does.

    :raises APITesterException: for an unknown operator or a malformed operand.
    """
    if not is_operator_check(expected):
        value = None if actual is MISSING else actual
        return None if value == expected else f"value should be {expected} but value was {value}"
    for operator, operand in expected.items():
        problem = _operator_mismatch(actual, operator, operand)
        if problem is not None:
            return problem
    return None
