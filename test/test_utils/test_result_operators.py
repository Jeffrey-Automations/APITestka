"""Operators and paths in ``result_check_dict``."""
from __future__ import annotations

import pytest

from je_api_testka.utils.assert_result.matchers import OPERATORS, is_operator_check, mismatch
from je_api_testka.utils.assert_result.response_path import MISSING, resolve_path
from je_api_testka.utils.assert_result.result_check import check_result, status_is_expected
from je_api_testka.utils.exception.exceptions import APIAssertException, APITesterException

RESPONSE = {
    "status_code": 201,
    "text": '{"data": {"id": 7, "name": "Ann", "tags": ["a", "b"], "none": null}, "items": [{"id": 1}, {"id": 2}]}',
    "json": None,
    "headers": {"Content-Type": "application/json", "X.Dotted": "yes"},
    "cookies": {"session": "s1"},
    "request_time_sec": 0.25,
}


@pytest.mark.parametrize("path, expected", [
    ("status_code", 201),
    ("json.data.id", 7),
    ("json.data.tags[1]", "b"),
    ("json.items[-1].id", 2),
    ("json.data.none", None),
    ("headers.content-type", "application/json"),
    ("headers.X.Dotted", "yes"),
    ("cookies.session", "s1"),
])
def test_resolve_path(path, expected):
    assert resolve_path(RESPONSE, path) == expected


@pytest.mark.parametrize("path", ["nope", "json.data.missing", "json.data.tags[9]", "json.data.id.deeper",
                                  "headers.absent", "cookies.absent"])
def test_resolve_path_missing(path):
    assert resolve_path(RESPONSE, path) is MISSING


def test_resolve_path_when_the_body_is_not_json():
    assert resolve_path({"text": "plain", "json": None}, "json.id") is MISSING


def test_resolve_jsonpath():
    pytest.importorskip("jsonpath_ng")
    assert resolve_path(RESPONSE, "$.data.id") == 7
    assert resolve_path(RESPONSE, "$.items[*].id") == [1, 2]
    assert resolve_path(RESPONSE, "$.absent") is MISSING
    assert resolve_path({"text": "plain"}, "$.a") is MISSING


@pytest.mark.parametrize("actual, expected", [
    (201, 201),
    (201, {"$gte": 200, "$lt": 300}),
    (201, {"$in": [200, 201]}),
    (201, {"$not_in": [500]}),
    (201, {"$ne": 200}),
    (5, {"$gt": 4, "$lte": 5}),
    ("hello world", {"$contains": "world", "$not_contains": "bye", "$regex": "^hello"}),
    (["a", "b"], {"$contains": "a", "$length": 2}),
    (["a", "b"], {"$length": {"$gte": 1}}),
    ({"$ref": "x"}, {"$eq": {"$ref": "x"}}),
    ({"a": 1}, {"$contains": "a", "$type": "object"}),
    (None, {"$type": "null", "$exists": True}),
    (1.5, {"$type": "number"}),
    (MISSING, {"$exists": False}),
    (MISSING, None),
    ({}, {}),
])
def test_match(actual, expected):
    assert mismatch(actual, expected) is None


@pytest.mark.parametrize("actual, expected", [
    (201, 200),
    (201, {"$gte": 200, "$lt": 201}),
    ("text", {"$gt": 3}),
    (3, {"$contains": 3}),
    (3, {"$length": 1}),
    (True, {"$type": "integer"}),
    (MISSING, {"$exists": True}),
    (1, {"$exists": False}),
    (MISSING, {"$ne": 5}),
])
def test_mismatch(actual, expected):
    assert mismatch(actual, expected)


@pytest.mark.parametrize("expected, message", [
    ({"$nope": 1}, "unknown operator"),
    ({"$regex": "("}, "not a valid pattern"),
    ({"$type": "date"}, "is not one of"),
])
def test_bad_operator_is_an_error(expected, message):
    with pytest.raises(APITesterException, match=message):
        mismatch("value", expected)


def test_schema_operator():
    pytest.importorskip("jsonschema")
    assert mismatch({"id": 1}, {"$schema": {"type": "object", "required": ["id"]}}) is None
    assert "does not match the schema" in mismatch({}, {"$schema": {"type": "object", "required": ["id"]}})


def test_every_operator_is_an_operator_check():
    assert all(is_operator_check({name: 1}) for name in OPERATORS)
    assert not is_operator_check({"$eq": 1, "plain": 2})


def test_check_result_names_the_field():
    check_result(RESPONSE, {"status_code": {"$lt": 300}, "json.data.id": 7, "headers.content-type": {"$regex": "json"}})
    with pytest.raises(APIAssertException, match="json.data.id: value should be 8 but value was 7"):
        check_result(RESPONSE, {"json.data.id": 8})


@pytest.mark.parametrize("checks, expected", [
    (None, False), ({}, False), ({"text": "x"}, False),
    ({"status_code": 404}, True), ({"status_code": 200}, False), ({"status_code": {"$in": [400, 404]}}, True),
])
def test_status_is_expected(checks, expected):
    assert status_is_expected(404, checks) is expected
