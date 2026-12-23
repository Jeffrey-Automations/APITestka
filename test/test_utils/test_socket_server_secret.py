"""The socket server asks for its secret, and does not log what it was sent."""
from __future__ import annotations

import logging
import socket

import pytest

from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.socket_server import api_testka_socket_server as server_module
from je_api_testka.utils.socket_server.api_testka_socket_server import (
    SECRET_VARIABLE,
    start_apitestka_socket_server,
)

SECRET = "correct-horse"  # nosec B105 - test value
ACTION = '[["AT_basic_auth_header", {"username": "u", "password": "private-password"}]]'


@pytest.fixture
def start():
    servers = []

    def _start(**options):
        servers.append(start_apitestka_socket_server("127.0.0.1", 0, **options))
        return servers[-1]

    yield _start
    for server in servers:
        server.shutdown()
        server.server_close()


def _ask(server, text):
    with socket.create_connection(server.server_address, timeout=10) as client:
        client.sendall(text.encode("utf-8"))
        received = b""
        while b"Return_Data_Over_JE" not in received:
            part = client.recv(4096)
            if not part:
                break
            received += part
    return received.decode("utf-8")


def test_the_secret_opens_the_server(start):
    assert "Authorization" in _ask(start(secret=SECRET), f"AUTH {SECRET}\n{ACTION}")


@pytest.mark.parametrize("text", [ACTION, f"AUTH wrong\n{ACTION}", f"AUTH {SECRET}", f"{SECRET}\n{ACTION}",
                                  "quit_server"])
def test_anything_else_is_refused(start, text):
    server = start(secret=SECRET)
    assert _ask(server, text).splitlines() == ["auth error", "Return_Data_Over_JE"]
    assert not server.close_flag


def test_the_secret_comes_from_the_environment(start, monkeypatch):
    monkeypatch.setenv(SECRET_VARIABLE, SECRET)
    server = start()
    assert _ask(server, ACTION).startswith("auth error")
    assert "Authorization" in _ask(server, f"AUTH {SECRET}\n{ACTION}")


@pytest.mark.parametrize("value", [None, ""])
def test_without_a_secret_the_protocol_is_as_before(start, monkeypatch, value):
    if value is None:
        monkeypatch.delenv(SECRET_VARIABLE, raising=False)
    else:
        monkeypatch.setenv(SECRET_VARIABLE, value)
    assert "Authorization" in _ask(start(), ACTION)


@pytest.mark.parametrize("secret", ["", " ", "two words", "line\nbreak", "p\u00e4ss"])
def test_a_secret_no_client_could_send_is_refused(start, secret):
    with pytest.raises(APITesterException, match="socket secret"):
        start(secret=secret)


def test_the_request_is_not_logged(start, caplog):
    with caplog.at_level(logging.INFO, logger="APITestka"):
        _ask(start(secret=SECRET), f"AUTH {SECRET}\n{ACTION}")
    assert "socket request of" in caplog.text
    assert "private-password" not in caplog.text
    assert SECRET not in caplog.text


@pytest.mark.parametrize("host, secret, warns", [
    ("localhost", None, False), ("127.0.0.2", None, False), ("::1", None, False),
    ("0.0.0.0", None, True), ("", None, True), ("runner.invalid", None, True),  # nosec B104 - nothing is bound
    ("0.0.0.0", SECRET, False),  # nosec B104 - nothing is bound
])
def test_an_open_server_on_the_network_is_warned_about(host, secret, warns, monkeypatch, caplog):
    monkeypatch.delenv(SECRET_VARIABLE, raising=False)
    monkeypatch.setattr(server_module, "start_action_socket_server", lambda *args: args)
    with caplog.at_level(logging.WARNING, logger="APITestka"):
        start_apitestka_socket_server(host, 9939, secret)
    assert (SECRET_VARIABLE in caplog.text) is warns
