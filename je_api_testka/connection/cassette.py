"""
VCR-style cassette: record HTTP request/response pairs to a JSON file and
replay them on subsequent runs to keep tests offline-deterministic.

The cassette stores a list of ``CassetteRecord``. Records with the same method, URL and body are the
answers to one request in the order they came, for example the states a polled job went through.
"""
from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import RLock
from typing import Any, Callable, Dict, List, Optional, Tuple

BASE64: str = "base64"
_ENCODING_KEY: str = "response_body_encoding"


@dataclass
class CassetteRecord:
    """
    One stored request/response pair.

    ``response_body`` is text, or base64 when ``response_body_encoding`` says so (a body that is not UTF-8).
    """

    method: str
    url: str
    request_body: str
    response_status: int
    response_body: str
    response_headers: Dict[str, str] = field(default_factory=dict)
    response_body_encoding: str = ""

    def content(self) -> bytes:
        """Return the response body as the bytes the server sent."""
        if self.response_body_encoding == BASE64:
            return base64.b64decode(self.response_body)
        return self.response_body.encode("utf-8")


def encode_body(content: bytes) -> Tuple[str, str]:
    """Return ``(text, encoding)`` for a body: UTF-8 as it is, anything else as base64."""
    try:
        return content.decode("utf-8"), ""
    except UnicodeDecodeError:
        return base64.b64encode(content).decode("ascii"), BASE64


def _as_json(record: CassetteRecord) -> dict:
    """The stored form; the encoding is left out of text records, as in files written before it existed."""
    stored = asdict(record)
    if not record.response_body_encoding:
        stored.pop(_ENCODING_KEY)
    return stored


def _record_key(method: str, url: str, body: str) -> str:
    raw = f"{method.upper()}|{url}|{body}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _same_answer(one: CassetteRecord, other: CassetteRecord) -> bool:
    return (one.response_status, one.response_body) == (other.response_status, other.response_body)


class Cassette:
    """
    JSON-backed store of the responses to each request; safe to share between threads.

    A replay repeats the last response, so equal ones at the end of a sequence are not written.
    """

    def __init__(self, file_path: str) -> None:
        self._lock = RLock()
        self.path = Path(file_path)
        self._entries: Dict[str, List[CassetteRecord]] = {}
        self._unwritten: Dict[str, List[CassetteRecord]] = {}
        if self.path.exists():
            for raw in json.loads(self.path.read_text(encoding="utf-8")):
                record = CassetteRecord(**raw)
                key = _record_key(record.method, record.url, record.request_body)
                self._entries.setdefault(key, []).append(record)

    def responses(self, method: str, url: str, body: str = "") -> List[CassetteRecord]:
        """Return the responses to one request, in the order they were recorded."""
        with self._lock:
            return list(self._entries.get(_record_key(method, url, body), ()))

    def get(self, method: str, url: str, body: str = "") -> Optional[CassetteRecord]:
        """Return the last response to one request, or ``None``."""
        recorded = self.responses(method, url, body)
        return recorded[-1] if recorded else None

    def put(self, record: CassetteRecord) -> None:
        """Store ``record`` as the only response to its request."""
        with self._lock:
            key = _record_key(record.method, record.url, record.request_body)
            self._entries[key] = [record]
            self._unwritten.pop(key, None)
            self._flush()

    def append(self, record: CassetteRecord) -> None:
        """Store ``record`` as the next response to its request."""
        with self._lock:
            key = _record_key(record.method, record.url, record.request_body)
            recorded = self._entries.setdefault(key, [])
            repeats = self._unwritten.setdefault(key, [])
            if recorded and _same_answer(recorded[-1], record):
                repeats.append(record)
                return
            recorded += [*repeats, record]
            repeats.clear()
            self._flush()

    def items(self) -> List[CassetteRecord]:
        """Return every stored response."""
        with self._lock:
            return [record for recorded in self._entries.values() for record in recorded]

    def _flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [_as_json(record) for record in self.items()]
        self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def replay_or_record(
    cassette: Cassette,
    method: str,
    url: str,
    body: str,
    perform_request: Callable[[], Any],
    extract_response: Callable[[Any], CassetteRecord],
) -> CassetteRecord:
    """Return the cassette entry if present; otherwise call the live request and store it."""
    cached = cassette.get(method, url, body)
    if cached is not None:
        return cached
    live = perform_request()
    record = extract_response(live)
    cassette.put(record)
    return record
