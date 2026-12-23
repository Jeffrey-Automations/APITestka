"""Tests for the HTTP mock that runs in the background and can be stopped."""
from __future__ import annotations

import socket

import pytest
import requests

from je_api_testka.utils.exception.exceptions import MockServerException
from je_api_testka.utils.mock_server.dynamic_router import static_response
from je_api_testka.utils.mock_server.flask_mock_server import FlaskMockServer

TIMEOUT = 10


@pytest.fixture
def server():
    created = FlaskMockServer("127.0.0.1", 0)
    yield created
    created.stop()


def test_start_stop_and_start_again(server):
    server.add_template_route("/hello", {"a": 1})
    for _ in range(2):
        address = server.start_in_background()
        assert server.is_running
        assert server.port != 0
        assert requests.get(f"{address}/hello", timeout=TIMEOUT).json() == {"a": 1}
        assert requests.get(address, timeout=TIMEOUT).status_code == 200
        server.stop()
        assert not server.is_running
        with socket.socket() as probe:
            assert probe.connect_ex((server.host, server.port)) != 0
    server.stop()


def test_it_runs_once(server):
    server.start_in_background()
    with pytest.raises(MockServerException, match="already runs"):
        server.start_in_background()


def test_a_taken_port_raises_instead_of_ending_the_process():
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        server = FlaskMockServer("127.0.0.1", taken.getsockname()[1])
        with pytest.raises(MockServerException, match="port in use"):
            server.start_in_background()
    assert not server.is_running


def test_one_path_answers_each_method_in_its_own_way(server):
    server.add_template_route("/items", {"list": True}, methods=["GET"])
    server.add_template_route("/items", {"made": True}, status=201, methods=["POST"])
    server.dynamic_router.add(lambda _request: True, static_response({"changed": True}))
    server.add_dynamic_route("/items", methods=["PUT"])
    server.add_dynamic_route("/items", methods=["PATCH"])
    client = server.app.test_client()
    assert client.get("/items").get_json() == {"list": True}
    assert client.post("/items").status_code == 201
    assert client.put("/items").get_json() == {"changed": True}
