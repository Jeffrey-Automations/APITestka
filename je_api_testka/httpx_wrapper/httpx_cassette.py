"""Answer and record the ``httpx`` backends' calls through the cassette in use."""
from __future__ import annotations

from typing import Any, Mapping

import httpx

from je_api_testka.connection.cassette_session import ActiveCassette, replayed_headers

# What only matters to a real connection.
_NETWORK_OPTIONS = frozenset(("transport", "mounts", "proxy", "verify", "http1", "http2", "limits"))


def replay_options(client_options: Mapping[str, Any], active: ActiveCassette) -> dict:
    """Return the client options with the network replaced by ``active``."""

    def _answer(request: httpx.Request) -> httpx.Response:
        record = active.find(request.method, str(request.url), request.headers, request.content)
        return httpx.Response(record.response_status, headers=replayed_headers(record),
                              stream=httpx.ByteStream(record.content()))

    kept = {name: value for name, value in client_options.items() if name not in _NETWORK_OPTIONS}
    return {**kept, "transport": httpx.MockTransport(_answer)}
