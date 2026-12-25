"""
Server-Sent Events (SSE) helper using httpx streaming.

Provides a generator over SSE events and a one-shot test helper that records
the captured events into ``test_record_instance``.
"""
from __future__ import annotations

from datetime import datetime
from itertools import islice
from time import perf_counter
from typing import Any, Dict, Generator, Iterable, List, Optional

import httpx

from je_api_testka.utils.assert_result.result_check import status_is_expected
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import scrub
from je_api_testka.utils.test_record.message_exchange import (
    accept_exchange,
    message_fields,
    record_exchange_failure,
)

DEFAULT_SSE_TIMEOUT_SECONDS: float = 30.0
SSE_METHOD: str = "SSE"
_DATA: str = "data"
_KEPT_FIELDS = (_DATA, "event", "id")


def _parse_events(lines: Iterable[str]) -> Generator[Dict[str, str], None, None]:
    """Yield an event per block of lines that has data; its ``data:`` lines are joined with line breaks."""
    fields: Dict[str, str] = {}
    for line in lines:
        if not line:
            if fields.get(_DATA):
                yield fields
            fields = {}
            continue
        name, _colon, value = line.partition(":")
        value = value.removeprefix(" ")
        if name == _DATA and _DATA in fields:
            fields[_DATA] += f"\n{value}"
        elif name in _KEPT_FIELDS:  # a comment has no name
            fields[name] = value


def _request_headers(headers: Optional[dict]) -> dict:
    return {"Accept": "text/event-stream", **(headers or {})}


def iter_sse_events(
    url: str,
    max_events: int = 50,
    timeout: float = DEFAULT_SSE_TIMEOUT_SECONDS,
    headers: Optional[dict] = None,
) -> Generator[Dict[str, str], None, None]:
    """
    Yield SSE events from ``url`` until ``max_events`` are received or the stream closes.
    """
    apitestka_logger.info(
        f"sse_method iter_sse_events url: {scrub(url)} max_events: {max_events} timeout: {timeout}"
    )
    with httpx.stream("GET", url, headers=_request_headers(headers), timeout=timeout) as response:
        response.raise_for_status()
        yield from islice(_parse_events(response.iter_lines()), max_events)


def _receive(url: str, max_events: int, timeout: float, headers: Optional[dict],
             checks: Optional[dict]) -> Dict[str, Any]:
    """Read the stream; an error status that ``checks`` expect gives a record with the body and no events."""
    events: List[Dict[str, str]] = []
    with httpx.stream("GET", url, headers=_request_headers(headers), timeout=timeout) as response:
        if response.is_success or not status_is_expected(response.status_code, checks):
            response.raise_for_status()
            events.extend(islice(_parse_events(response.iter_lines()), max_events))
            fields = message_fields([event[_DATA] for event in events])
        else:
            response.read()
            fields = {"text": response.text}
        return {"status_code": response.status_code, "headers": dict(response.headers), "events": events, **fields}


def test_api_method_sse(
    url: str,
    max_events: int = 5,
    timeout: float = DEFAULT_SSE_TIMEOUT_SECONDS,
    headers: Optional[dict] = None,
    record_request_info: bool = True,
    result_check_dict: Optional[dict] = None,
) -> dict:
    """
    Collect up to ``max_events`` SSE messages, check them and return them as a record dictionary.

    The record has ``events`` (``data``, ``event`` and ``id`` of each), ``json`` (the data of each event, parsed
    when it is JSON), ``text``, ``status_code``, ``headers`` and ``request_time_sec``.

    :param timeout: seconds to wait for the next bytes of the stream.
    :param result_check_dict: checks as for an HTTP response, for example ``{"events[0].data": "ready"}``.
    :raises APIAssertException: when a check does not hold.
    """
    apitestka_logger.info(f"sse_method test_api_method_sse url: {scrub(url)}")
    start_time, started = datetime.now(), perf_counter()
    try:
        received = _receive(url, max_events, timeout, headers, result_check_dict)
        return accept_exchange({
            "url": url, "request_method": SSE_METHOD, **received,
            "request_time_sec": perf_counter() - started,
            "start_time": str(start_time), "end_time": str(datetime.now()),
        }, result_check_dict, record_request_info)
    except Exception as error:
        record_exchange_failure("sse_method", {
            "http_method": SSE_METHOD, "test_url": url, "url": url, "max_events": max_events,
            "result_check_dict": result_check_dict}, error)
        raise
