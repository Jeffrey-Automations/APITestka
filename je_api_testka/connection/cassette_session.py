"""
Put a cassette in use: every request of the ``requests`` and ``httpx`` wrappers then goes through it.

``auto`` answers what the cassette held when it was opened and sends (and records) the rest, ``replay`` never
touches the network and fails on a request the cassette does not hold, ``record`` sends everything and
replaces what the cassette holds. What was recorded since the cassette was opened is not replayed yet: a
retried or polled request goes out again.

A request is recognised by its method, URL and body. When it was sent several times, its responses are replayed
in the order they came, and the last one answers everything after that.

Request headers are neither compared nor stored; ``Set-Cookie`` values are masked. URLs, request bodies and
response bodies are stored as they are: use test accounts, and look through a cassette before sharing it.
"""
from __future__ import annotations

import re
from collections import Counter
from contextlib import contextmanager
from http import HTTPStatus
from threading import Lock
from typing import Any, Dict, Iterator, List, Mapping, Optional, Set, Tuple

from je_api_testka.connection.cassette import Cassette, CassetteRecord, encode_body
from je_api_testka.utils.exception.exceptions import APICassetteException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import REDACTED, scrub

AUTO: str = "auto"
REPLAY: str = "replay"
RECORD: str = "record"
CASSETTE_MODES = (AUTO, REPLAY, RECORD)

_SET_COOKIE: str = "set-cookie"
# The stored body is decoded and complete, so these no longer describe it.
_TRANSFER_HEADERS = frozenset(("content-encoding", "content-length", "transfer-encoding", "connection"))
_BOUNDARY = re.compile(r"boundary=\"?([^\";,]+)")
_NEXT_COOKIE = re.compile(r", (?=[^;,=\s]+=)")


class ActiveCassette:
    """A cassette and the way it is used."""

    def __init__(self, file_path: str, mode: str = AUTO) -> None:
        if mode not in CASSETTE_MODES:
            raise APICassetteException(f"cassette mode must be one of {CASSETTE_MODES}, not {mode!r}")
        try:
            self.cassette = Cassette(file_path)
        except (OSError, TypeError, ValueError) as error:
            raise APICassetteException(f"cannot read the cassette {file_path}: {error}") from error
        self.mode = mode
        self._lock = Lock()
        self._recorded: Set[Tuple[str, str, str]] = set()
        self._replayed: Counter[Tuple[str, str, str]] = Counter()

    @property
    def replays(self) -> bool:
        """Whether a stored response is used at all."""
        return self.mode != RECORD

    @property
    def sends(self) -> bool:
        """Whether a request the cassette does not hold goes out."""
        return self.mode != REPLAY

    def find(self, method: str, url: str, headers: Mapping[str, str], body: Any) -> CassetteRecord:
        """Return the next stored response; raise ``APICassetteException`` when there is none."""
        request = (method, url, _request_text(headers, body))
        with self._lock:
            stored = [] if request in self._recorded else self.cassette.responses(*request)
            if not stored:
                raise APICassetteException(f"the cassette {self.cassette.path} holds no {method} {scrub(url)}")
            position = min(self._replayed[request], len(stored) - 1)
            self._replayed[request] += 1
        return stored[position]

    def keep(self, response: Any) -> None:
        """Store a live ``requests`` or ``httpx`` response, and the redirects that led to it."""
        for step in (*response.history, response):
            request = step.request
            text, encoding = encode_body(step.content)
            request_body = _request_text(request.headers, _request_content(request))
            record = CassetteRecord(
                method=request.method, url=str(request.url), request_body=request_body,
                response_status=step.status_code, response_body=text,
                response_headers=_stored_headers(step), response_body_encoding=encoding)
            self._store((record.method, record.url, request_body), record)

    def _store(self, request: Tuple[str, str, str], record: CassetteRecord) -> None:
        """The first response of this session replaces what the cassette held, later ones follow it."""
        with self._lock:
            if request in self._recorded:
                self.cassette.append(record)
            else:
                self._recorded.add(request)
                self.cassette.put(record)


def _request_content(request: Any) -> Any:
    """The body of a sent request: ``body`` in requests, ``read()`` in httpx (a multipart body is read again)."""
    return request.body if hasattr(request, "body") else request.read()


def refuse_streamed_body(options: Mapping[str, Any]) -> None:
    """
    Raise ``APICassetteException`` for a request body that can be read only once.

    Looking the request up would use it up, and the server would then get an empty body.
    """
    for name in ("data", "content"):
        if not isinstance(options.get(name), (str, bytes, Mapping, list, tuple, type(None))):
            raise APICassetteException("a cassette cannot hold a request whose body is a stream")


def _request_text(headers: Mapping[str, str], body: Any) -> str:
    """The body as the text it is compared by; a multipart boundary, random per request, is levelled out."""
    if not body:
        return ""
    content = body.encode("utf-8") if isinstance(body, str) else body
    boundary = _BOUNDARY.search(headers.get("Content-Type") or "")
    if boundary is not None:
        content = content.replace(boundary.group(1).encode(), b"boundary")
    text, encoding = encode_body(content)
    return f"{encoding}|{text}" if encoding else text


def _stored_headers(response: Any) -> Dict[str, str]:
    stored = {name: value for name, value in response.headers.items()
              if name.lower() not in _TRANSFER_HEADERS and name.lower() != _SET_COOKIE}
    names = list(dict.fromkeys(response.cookies.keys()))
    if names:
        stored[_SET_COOKIE] = ", ".join(f"{name}={REDACTED}" for name in names)
    return stored


def replayed_headers(record: CassetteRecord) -> List[Tuple[str, str]]:
    """The stored headers, with one ``Set-Cookie`` per cookie."""
    headers = []
    for name, value in record.response_headers.items():
        parts = _NEXT_COOKIE.split(value) if name.lower() == _SET_COOKIE else [value]
        headers += [(name, part) for part in parts if name.lower() not in _TRANSFER_HEADERS]
    return headers


def reason_phrase(status: int) -> str:
    """The standard phrase of a status code, or nothing for one that has none."""
    return HTTPStatus(status).phrase if status in HTTPStatus._value2member_map_ else ""


class _Slot:
    """Holds the cassette in use, for the whole process."""

    active: Optional[ActiveCassette] = None


def active_cassette() -> Optional[ActiveCassette]:
    """Return the cassette in use, if any."""
    return _Slot.active


def use_cassette(file_path: str, mode: str = AUTO) -> None:
    """Send every following request through the cassette at ``file_path`` (``auto``, ``replay`` or ``record``)."""
    _Slot.active = ActiveCassette(file_path, mode)
    apitestka_logger.info(f"cassette_session use_cassette file_path: {file_path} mode: {mode}")


def stop_cassette() -> None:
    """Send requests to the network again."""
    _Slot.active = None


@contextmanager
def cassette_in_use(file_path: str, mode: str = AUTO) -> Iterator[ActiveCassette]:
    """Use a cassette for one block and return to the previous one afterwards."""
    previous = _Slot.active
    use_cassette(file_path, mode)
    try:
        yield _Slot.active
    finally:
        _Slot.active = previous
