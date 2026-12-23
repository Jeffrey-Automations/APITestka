"""Offscreen tests of the mock server page: it can be started, asked, stopped and started again."""
from __future__ import annotations

import socket

import pytest
import requests

from .qt import QtWidgets  # noqa: F401  isort: skip

from je_api_testka.gui.pages import mock_page  # noqa: E402
from je_api_testka.utils.exception.exceptions import MockServerException  # noqa: E402

TIMEOUT = 10


@pytest.fixture(autouse=True)
def no_mock_left():
    yield
    mock_page.stop_mocks()


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def test_start_answer_stop_and_start_again(widget, settle):
    page = widget.pages["page_mock"]
    page.port_input.setValue(_free_port())
    page.route_table.set_routes([("GET", "/items/<id>", "", '{"id": 1}'), ("POST,PUT", "/items/<id>", "201", "made")])
    for _ in range(2):
        page.toggle()
        settle(page)
        address = mock_page._running[-1].addresses["http"]
        assert address in page.status_label.text()
        assert page.start_button.text() == "Stop"
        assert not page.route_table.isEnabled()
        assert requests.get(f"{address}/items/1", timeout=TIMEOUT).json() == {"id": 1}
        made = requests.put(f"{address}/items/1", timeout=TIMEOUT)
        assert (made.status_code, made.text) == (201, "made")
        page.toggle()
        settle(page)
        assert page.status_label.text() == "Stopped"
        assert page.route_table.isEnabled()
        with pytest.raises(requests.ConnectionError):
            requests.get(address, timeout=TIMEOUT)


def test_a_rebuilt_page_shows_and_stops_the_running_mock(widget, settle):
    running = mock_page.start_mock("127.0.0.1", 0)
    page = mock_page.MockPage()
    assert running.addresses["http"] in page.status_label.text()
    page.copy_address()
    page.toggle()
    settle(page)
    assert mock_page._running == []
    assert not running.server.is_running


def test_a_taken_port_is_said_on_the_page(widget, settle):
    page = widget.pages["page_mock"]
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        page.port_input.setValue(taken.getsockname()[1])
        page.toggle()
        settle(page)
    assert "port in use" in page.notice.label.text()
    assert mock_page._running == []
    assert page.start_button.text() == "Start"


@pytest.mark.parametrize("route", [("GET", "items", "200", ""), ("GET", "/a", "ok", ""), ("GET", "/taken", "200", "")])
def test_a_wrong_route_is_named(route):
    with pytest.raises(MockServerException, match=route[1]):
        mock_page.start_mock("127.0.0.1", 0, [("GET", "/taken", "200", "x"), route])
    assert mock_page._running == []


def test_a_config_file_adds_routes(tmp_path):
    config = tmp_path / "mock.json"
    config.write_text('{"http": {"routes": [{"rule": "/from-file", "body": {"a": 1}}]}}', encoding="utf-8")
    address = mock_page.start_mock("127.0.0.1", 0, config_path=str(config)).addresses["http"]
    assert requests.get(f"{address}/from-file", timeout=TIMEOUT).json() == {"a": 1}
