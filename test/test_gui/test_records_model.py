"""Tests for the Qt-free model behind the records page."""
from __future__ import annotations

from je_api_testka.gui.records_model import ALL, FAILED, PASSED, RecordRow, compare_rows, record_rows
from je_api_testka.utils.test_record.test_record_class import test_record_instance


def _success(url="https://api.invalid/a", **more):
    return {"request_method": "GET", "request_url": url, "status_code": 200, "request_time_sec": 0.0123,
            "text": '{"id": 1}', "content": b'{"id": 1}', **more}


def test_failures_come_first_and_both_have_the_same_columns():
    test_record_instance.test_record_list.append(_success())
    test_record_instance.add_failure([{"http_method": "post", "test_url": "https://api.invalid/b"}, "Boom('x')"])
    failed, passed = record_rows()
    assert (failed.ok, failed.method, failed.url, failed.error) == (False, "POST", "https://api.invalid/b", "Boom('x')")
    assert (passed.ok, passed.method, passed.status, passed.time) == (True, "GET", "200", "12.3")
    assert passed.body == '{\n  "id": 1\n}'


def test_credentials_are_masked_and_the_body_is_there_once():
    test_record_instance.test_record_list.append(_success(headers={"Authorization": "Bearer hunter2"}))
    ((shown),) = [row.render() for row in record_rows()]
    assert "hunter2" not in shown
    assert shown.count('"id": 1') == 1


def test_filter_and_search():
    row = RecordRow(False, "POST", "https://api.invalid/Orders", error="timed out")
    assert row.matches(ALL, "")
    assert row.matches(FAILED, "orders")
    assert row.matches(ALL, "TIMED")
    assert not row.matches(PASSED, "")
    assert not row.matches(ALL, "users")


def test_compare_two_answers():
    left, right = (RecordRow(True, "GET", "u", "200", body=body) for body in ('{"id": 1}', '{"id": 2}'))
    assert "body.id" in compare_rows(left, right)
    assert "(identical)" in compare_rows(left, left)
    assert "plain" in compare_rows(left, RecordRow(True, "GET", "u", "200", body="plain"))
