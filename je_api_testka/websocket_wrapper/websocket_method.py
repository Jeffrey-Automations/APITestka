"""
WebSocket wrapper - sync and async send/receive helpers.

Optional dependency: ``websockets`` (install via ``pip install websockets``).
"""
from __future__ import annotations

import asyncio
from datetime import datetime
from time import perf_counter
from typing import Iterable, List, Optional

from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import scrub
from je_api_testka.utils.test_record.message_exchange import (
    accept_exchange,
    message_fields,
    record_exchange_failure,
)

DEFAULT_WS_TIMEOUT_SECONDS: float = 10.0
WEBSOCKET_METHOD: str = "WEBSOCKET"
WEBSOCKETS_NOT_INSTALLED: str = (
    "websockets package is not installed. Install with `pip install websockets`."
)


def _import_websockets():
    try:
        import websockets  # type: ignore
        return websockets
    except ImportError as error:
        apitestka_logger.error(f"websocket_method import websockets failed: {repr(error)}")
        raise APITesterException(WEBSOCKETS_NOT_INSTALLED) from error


async def _async_send_recv(
    url: str,
    messages: Iterable[str],
    expected_replies: int,
    timeout: float,  # NOSONAR S7483: websockets.connect and asyncio.wait_for use it as their deadline.
) -> List[str]:
    websockets = _import_websockets()
    received: List[str] = []
    async with websockets.connect(url, open_timeout=timeout) as connection:
        for message in messages:
            await connection.send(message)
        for _ in range(expected_replies):
            received.append(await asyncio.wait_for(connection.recv(), timeout=timeout))
    return received


def test_api_method_websocket_async(
    url: str,
    messages: Optional[Iterable[str]] = None,
    expected_replies: int = 1,
    timeout: float = DEFAULT_WS_TIMEOUT_SECONDS,
    record_request_info: bool = True,
    result_check_dict: Optional[dict] = None,
) -> dict:
    """
    Send ``messages``, wait for the replies, check them and return the record.

    The record has ``messages_sent``, ``messages_received``, ``json`` (every reply, parsed when it is JSON),
    ``text`` and ``request_time_sec``.

    :param url: WebSocket URL (ws:// or wss://).
    :param messages: Iterable of text frames to send.
    :param expected_replies: How many frames to await before closing.
    :param timeout: Socket timeout in seconds.
    :param record_request_info: When True, push the result into ``test_record_instance``.
    :param result_check_dict: checks as for an HTTP response, for example ``{"json[0].type": "welcome"}``.
    :raises APIAssertException: when a check does not hold.
    """
    apitestka_logger.info(
        f"websocket_method test_api_method_websocket_async url: {scrub(url)} "
        f"expected_replies: {expected_replies} timeout: {timeout}"
    )
    payloads = list(messages or [])
    start_time, started = datetime.now(), perf_counter()
    try:
        received = asyncio.run(_async_send_recv(url, payloads, expected_replies, timeout))
        return accept_exchange({
            "url": url, "request_method": WEBSOCKET_METHOD, "messages_sent": payloads, "messages_received": received,
            **message_fields(received), "request_time_sec": perf_counter() - started,
            "start_time": str(start_time), "end_time": str(datetime.now()),
        }, result_check_dict, record_request_info)
    except Exception as error:
        record_exchange_failure("websocket_method", {
            "http_method": WEBSOCKET_METHOD, "test_url": url, "url": url, "messages": payloads,
            "expected_replies": expected_replies, "result_check_dict": result_check_dict}, error)
        raise


def test_api_method_websocket(
    url: str,
    messages: Optional[Iterable[str]] = None,
    expected_replies: int = 1,
    timeout: float = DEFAULT_WS_TIMEOUT_SECONDS,
    record_request_info: bool = True,
    result_check_dict: Optional[dict] = None,
) -> dict:
    """Synchronous WebSocket round trip. Same parameters as the async version."""
    return test_api_method_websocket_async(
        url=url,
        messages=messages,
        expected_replies=expected_replies,
        timeout=timeout,
        record_request_info=record_request_info,
        result_check_dict=result_check_dict,
    )
