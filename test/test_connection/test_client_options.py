"""TLS, proxy, protocol and timeout options reach the httpx client."""
from __future__ import annotations

import ssl
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx
import pytest

from je_api_testka import test_api_method_httpx as httpx_request
from je_api_testka import test_record_instance as record
from je_api_testka.connection import ConnectionOptions, apply_to_httpx_kwargs
from je_api_testka.httpx_wrapper.async_httpx_method import delegate_async_httpx
from je_api_testka.httpx_wrapper.client_options import split_options, tls_context

BACKENDS = pytest.mark.parametrize("send", [httpx_request, delegate_async_httpx], ids=["sync", "async"])


@pytest.fixture
def proxy():
    """Yield the URL of a proxy that answers every request itself, and the targets it was asked for."""
    asked: list = []

    class _Proxy(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *_args):
            """Keep the test output clean."""

    server = HTTPServer(("127.0.0.1", 0), _Proxy)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}", asked  # NOSONAR S5332 - loopback test proxy
    server.shutdown()
    server.server_close()
    thread.join(5)


@BACKENDS
@pytest.mark.parametrize("as_mapping", [True, False])
def test_proxies_from_connection_options(send, as_mapping, proxy):
    url, asked = proxy
    options = ConnectionOptions(proxies={"http": url} if as_mapping else url)
    send("get", "http://api.invalid/x", timeout=30, **apply_to_httpx_kwargs(options, {}))
    assert record.error_record_list == []
    assert asked == ["http://api.invalid/x"]


def test_client_certificate_goes_into_the_tls_context(monkeypatch):
    loaded = []
    monkeypatch.setattr(ssl.SSLContext, "load_cert_chain", lambda _self, *chain: loaded.append(chain))
    assert isinstance(tls_context(True, ("c.crt", "c.key")), ssl.SSLContext)
    unverified = tls_context(False, "both.pem")
    assert loaded == [("c.crt", "c.key"), ("both.pem",)]
    assert unverified.verify_mode is ssl.CERT_NONE


def test_verify_flag_and_context_pass_through():
    context = ssl.create_default_context()
    assert tls_context(True) is True
    assert tls_context(False) is False
    assert tls_context(context) is context


def test_a_missing_ca_bundle_is_a_recorded_failure():
    assert httpx_request("get", "https://api.invalid", verify="no-such-bundle.pem") is None
    assert "FileNotFoundError" in record.error_record_list[0][1]


def test_split_options_separates_client_and_request():
    client, request = split_options({"http2": False, "cookies": {"a": "1"}, "json": {}, "params": {"q": 1}},
                                    True, httpx.HTTPTransport)
    assert client == {"http2": False, "cookies": {"a": "1"}, "verify": True}
    assert request == {"json": {}, "params": {"q": 1}}


@BACKENDS
def test_timeout_reaches_the_transport(send):
    seen = {}

    def _answer(request):
        seen.update(request.extensions["timeout"])
        return httpx.Response(200, stream=httpx.ByteStream(b"{}"))  # unread, as from a network

    send("get", "https://api.invalid", timeout=33, transport=httpx.MockTransport(_answer))
    assert record.error_record_list == []
    assert seen["read"] == 33
