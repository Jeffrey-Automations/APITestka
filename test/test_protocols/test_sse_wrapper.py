"""Tests for the SSE helper: the parser on a fake stream, the test helper on a local server."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterable

import httpx
import pytest
from flask import Flask, Response, jsonify

from je_api_testka import execute_action
from je_api_testka.data.variable_store import variable_store
from je_api_testka.sse_wrapper import sse_method
from je_api_testka.utils.exception.exceptions import APIAssertException
from je_api_testka.utils.test_record.test_record_class import test_record_instance


class _FakeStreamResponse:
    def __init__(self, lines: Iterable[str]) -> None:
        self._lines = list(lines)

    def raise_for_status(self) -> None:
        return None

    def iter_lines(self):
        yield from self._lines


@contextmanager
def _fake_stream(_method, _url, **_kwargs):
    yield _FakeStreamResponse([
        "event: ping",
        "data: hello",
        "",
        "data: second",
        "",
    ])


def test_iter_sse_events_parses_basic_stream(monkeypatch):
    monkeypatch.setattr(sse_method.httpx, "stream", _fake_stream)
    events = list(sse_method.iter_sse_events("https://example.invalid", max_events=2))
    assert events == [
        {"event": "ping", "data": "hello"},
        {"data": "second"},
    ]


def test_iter_sse_events_respects_max(monkeypatch):
    @contextmanager
    def _three_events(_method, _url, **_kwargs):
        yield _FakeStreamResponse([
            "data: a", "",
            "data: b", "",
            "data: c", "",
        ])

    monkeypatch.setattr(sse_method.httpx, "stream", _three_events)
    events = list(sse_method.iter_sse_events("https://example.invalid", max_events=2))
    assert len(events) == 2


def test_events_are_parsed_as_the_standard_says(monkeypatch):
    @contextmanager
    def _stream(_method, _url, **_kwargs):
        yield _FakeStreamResponse([
            ": a comment", "data: one", "data:  two", "data", "id: 7", "retry: 10", "",
            "event: without data", "",
            "data: last", "", "data: cut off",
        ])

    monkeypatch.setattr(sse_method.httpx, "stream", _stream)
    assert list(sse_method.iter_sse_events("https://example.invalid")) == [
        {"data": "one\n two\n", "id": "7"}, {"data": "last"}]


@pytest.fixture
def stream_url(serve_app, clean_test_records):
    app = Flask(__name__)

    @app.get("/events")
    def _events():
        return Response('event: state\ndata: {"state": "ready"}\n\ndata: bye\n\n', mimetype="text/event-stream")

    @app.get("/none")
    def _none():
        return jsonify(error="no such stream"), 404

    return serve_app(app)


def test_the_record_can_be_checked(stream_url):
    record = sse_method.test_api_method_sse(f"{stream_url}/events", result_check_dict={
        "status_code": 200, "events[0].event": "state", "json[0].state": "ready", "json[1]": "bye",
        "headers.content-type": {"$contains": "event-stream"}, "events": {"$length": 2}})
    assert test_record_instance.test_record_list == [record]
    assert (record["request_method"], record["text"]) == ("SSE", '{"state": "ready"}\nbye')


def test_a_check_that_fails_is_recorded(stream_url):
    with pytest.raises(APIAssertException):
        sse_method.test_api_method_sse(f"{stream_url}/events", result_check_dict={"json[0].state": "done"})
    assert not test_record_instance.test_record_list
    (request, error), = test_record_instance.error_record_list
    assert (request["http_method"], request["test_url"]) == ("SSE", f"{stream_url}/events")
    assert "json[0].state" in error


def test_an_error_status_fails_unless_it_is_expected(stream_url):
    with pytest.raises(httpx.HTTPStatusError):
        sse_method.test_api_method_sse(f"{stream_url}/none")
    record = sse_method.test_api_method_sse(
        f"{stream_url}/none", result_check_dict={"status_code": 404, "json.error": "no such stream"})
    assert record["events"] == []


def test_an_action_can_check_and_extract(stream_url):
    execute_action([["AT_test_api_method_sse", {
        "url": f"{stream_url}/events", "max_events": 1, "result_check_dict": {"events": {"$length": 1}},
        "extract": {"sse_state": "json[0].state"}}]])
    assert not test_record_instance.error_record_list
    assert variable_store.get("sse_state") == "ready"
    variable_store.delete("sse_state")
