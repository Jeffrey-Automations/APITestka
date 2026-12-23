"""Answer and record the ``requests`` backend's calls through the cassette in use."""
from __future__ import annotations

from email.message import Message
from io import BytesIO
from typing import Any, Callable, Mapping, Optional

import requests
from requests.adapters import HTTPAdapter
from requests.utils import guess_filename
from urllib3 import HTTPHeaderDict, HTTPResponse

from je_api_testka.connection.cassette_session import (
    ActiveCassette,
    reason_phrase,
    refuse_streamed_body,
    replayed_headers,
)
from je_api_testka.utils.exception.exceptions import APICassetteException

SESSION_PREFIX: str = "session_"


class _StoredMessage:
    """The part of ``http.client.HTTPResponse`` requests reads cookies from."""

    def __init__(self, headers: list) -> None:
        self.msg = Message()
        for name, value in headers:
            self.msg.add_header(name, value)

    def isclosed(self) -> bool:
        """The stored response has no connection."""
        return True

    def close(self) -> None:
        """Nothing to release."""


class _ReplayAdapter(HTTPAdapter):
    """Answers from the cassette; a request it does not hold raises ``APICassetteException``."""

    def __init__(self, active: ActiveCassette) -> None:
        super().__init__()
        self._active = active

    def send(self, request: requests.PreparedRequest, *_args: Any, **_options: Any) -> requests.Response:
        """Build the response the cassette holds for ``request``."""
        record = self._active.find(request.method, request.url, request.headers, request.body)
        headers = replayed_headers(record)
        raw = HTTPResponse(
            body=BytesIO(record.content()), headers=HTTPHeaderDict(headers), status=record.response_status,
            reason=reason_phrase(record.response_status), preload_content=False,
            original_response=_StoredMessage(headers))
        return self.build_response(request, raw)


def _read_uploads(files: Any) -> Any:
    """
    Return ``files`` with the content of each file object in its place, under the name requests gives it.

    Looking the request up reads the files, and requests does not rewind them before it sends.
    """
    def _content(field: str, value: Any) -> Any:
        if isinstance(value, (tuple, list)):
            name, body, *rest = value
            return (name, body.read(), *rest) if hasattr(body, "read") else value
        return (guess_filename(value) or field, value.read()) if hasattr(value, "read") else value

    if not files:
        return files
    pairs = files.items() if isinstance(files, Mapping) else files
    return [(field, _content(field, value)) for field, value in pairs]


def send_through_cassette(active: ActiveCassette, live: Callable[..., requests.Response], http_method: str,
                          shared: Optional[requests.Session], url: str, options: dict) -> requests.Response:
    """
    Answer from ``active``, or send with ``live`` and store the response.

    :param shared: the session of the ``session_*`` methods, whose cookies and headers apply to a replay too.
    """
    refuse_streamed_body(options)
    if "files" in options:
        options = {**options, "files": _read_uploads(options["files"])}
    if active.replays:
        try:
            with requests.Session() as session:
                if shared is not None:
                    session.headers, session.cookies = shared.headers, shared.cookies
                for scheme in ("https://", "http://"):
                    session.mount(scheme, _ReplayAdapter(active))
                return session.request(http_method.removeprefix(SESSION_PREFIX).upper(), url, **options)
        except APICassetteException:
            if not active.sends:
                raise
    response = live(url, **options)
    active.keep(response)
    return response
