"""Tests for the checks table as data."""
from __future__ import annotations

import pytest

from je_api_testka.gui.check_model import CheckRow, checks_to_rows, expected_text, parse_expected, rows_to_checks


@pytest.mark.parametrize(("text", "value"), [("200", 200), ('"200"', "200"), ("abc", "abc"), ("true", True),
                                             ("[1, 2]", [1, 2]), ("", "")])
def test_expected_values_keep_their_type(text, value):
    assert parse_expected(text) == value
    assert parse_expected(expected_text(value)) == value


def test_equals_is_written_short_and_conditions_of_one_field_join():
    rows = [CheckRow("status_code", "$eq", "200"), CheckRow("json.price", "$gt", "1"),
            CheckRow("json.price", "$lt", "5"), CheckRow("  ", "$eq", "ignored")]
    checks = rows_to_checks(rows)
    assert checks == {"status_code": 200, "json.price": {"$gt": 1, "$lt": 5}}
    assert checks_to_rows(checks) == rows[:3]


def test_an_expected_object_that_looks_like_a_condition_stays_an_expected_object():
    rows = [CheckRow("json.filter", "$eq", '{"$gt": 1}')]
    checks = rows_to_checks(rows)
    assert checks == {"json.filter": {"$eq": {"$gt": 1}}}
    assert checks_to_rows(checks) == rows


def test_exists_needs_no_value():
    assert rows_to_checks([CheckRow("json.id", "$exists", "")]) == {"json.id": {"$exists": True}}


def test_nothing_to_check_and_a_condition_twice():
    assert rows_to_checks([CheckRow("", "$eq", "1")]) is None
    assert checks_to_rows(None) == []
    twice = [CheckRow("status_code", "$eq", "200"), CheckRow("status_code", "$eq", "201")]
    with pytest.raises(ValueError, match="status_code"):
        rows_to_checks(twice)
