"""The checks table of the request page as data: one row per condition, to and from ``result_check_dict``."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional

from je_api_testka.utils.assert_result.matchers import OPERATORS, is_operator_check

EQUALS: str = "$eq"
EXISTS: str = "$exists"
CHECK_OPERATORS = OPERATORS


@dataclass(frozen=True)
class CheckRow:
    """``field`` is a path into the response; ``expected`` is JSON, or text when it does not parse."""

    field: str
    operator: str = EQUALS
    expected: str = ""


def parse_expected(text: str) -> Any:
    """``200`` is a number, ``"200"`` and ``abc`` are text."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def expected_text(value: Any) -> str:
    """The text :func:`parse_expected` reads back as ``value``."""
    return value if isinstance(value, str) and parse_expected(value) == value else json.dumps(value, ensure_ascii=False)


def _operand(row: CheckRow) -> Any:
    text = row.expected.strip()
    return True if row.operator == EXISTS and not text else parse_expected(text)


def rows_to_checks(rows: Iterable[CheckRow]) -> Optional[Dict[str, Any]]:
    """
    Return the ``result_check_dict`` for the rows with a field, or ``None`` without one.

    :raises ValueError: when a field has the same condition twice.
    """
    conditions: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        field = row.field.strip()
        if not field:
            continue
        operators = conditions.setdefault(field, {})
        if row.operator in operators:
            raise ValueError(f"{field}: {row.operator} is there twice")
        operators[row.operator] = _operand(row)
    checks = {field: operators[EQUALS] if set(operators) == {EQUALS} and not is_operator_check(operators[EQUALS])
              else operators for field, operators in conditions.items()}
    return checks or None


def checks_to_rows(checks: Optional[Mapping[str, Any]]) -> List[CheckRow]:
    """Return one row per condition of a ``result_check_dict``."""
    rows = []
    for field, expected in (checks or {}).items():
        operators = expected if is_operator_check(expected) else {EQUALS: expected}
        rows += [CheckRow(field, operator, expected_text(operand)) for operator, operand in operators.items()]
    return rows
