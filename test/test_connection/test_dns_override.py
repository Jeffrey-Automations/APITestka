"""Tests for socket.getaddrinfo override."""
from __future__ import annotations

import socket

import pytest

from je_api_testka import execute_action
from je_api_testka import test_record_instance as record
from je_api_testka.connection.dns_override import clear_dns_override, dns_override, set_dns_override
from je_api_testka.utils.exception.exceptions import APITesterException


def test_dns_override_remaps_known_host():
    captured = {}
    real = socket.getaddrinfo

    def _spy(host, port, *args, **kwargs):
        captured["host"] = host
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", (host, port))]

    socket.getaddrinfo = _spy
    try:
        with dns_override({"example.invalid": "127.0.0.1"}):
            socket.getaddrinfo("example.invalid", 80)
        assert captured["host"] == "127.0.0.1"
    finally:
        socket.getaddrinfo = real


def test_dns_override_passes_through_unknown_host():
    captured = {}
    real = socket.getaddrinfo

    def _spy(host, port, *args, **kwargs):
        captured["host"] = host
        return []

    socket.getaddrinfo = _spy
    try:
        with dns_override({"example.invalid": "127.0.0.1"}):
            socket.getaddrinfo("other.invalid", 80)
        assert captured["host"] == "other.invalid"
    finally:
        socket.getaddrinfo = real


def test_dns_override_restores_after_block():
    real = socket.getaddrinfo
    with dns_override({"example.invalid": "127.0.0.1"}):
        # entering and immediately exiting is what we want to verify;
        # the assertion below proves the patch is reverted on __exit__.
        assert socket.getaddrinfo is not real
    assert socket.getaddrinfo is real


def _resolve(host):
    return socket.getaddrinfo(host, 80)[0][4][0]


def test_nested_overrides_undo_in_any_order():
    real = socket.getaddrinfo
    with dns_override({"a.invalid": "127.0.0.1"}):
        set_dns_override({"A.invalid": "127.0.0.2", "b.invalid": "127.0.0.3"})
        assert (_resolve("a.invalid"), _resolve("B.invalid")) == ("127.0.0.2", "127.0.0.3")
        clear_dns_override()
        assert _resolve("a.invalid") == "127.0.0.1"
    set_dns_override({"a.invalid": "127.0.0.4"})
    set_dns_override({"b.invalid": "127.0.0.5"})
    clear_dns_override()
    assert socket.getaddrinfo is real


@pytest.mark.parametrize("mapping", [{}, "host", None])
def test_an_empty_mapping_is_refused(mapping):
    with pytest.raises(APITesterException):
        set_dns_override(mapping)


@pytest.mark.parametrize("name", ["AT_test_api_method", "AT_test_api_method_httpx", "AT_delegate_async_httpx"])
def test_requests_go_to_the_given_address(name, mock_url):
    port = mock_url.rsplit(":", 1)[1]
    execute_action([
        ["AT_set_dns_override", {"mapping": {"staging.invalid": "127.0.0.1"}}],
        [name, {"http_method": "get", "test_url": f"http://staging.invalid:{port}/get", "timeout": 30,
                "result_check_dict": {"json.headers.Host": f"staging.invalid:{port}"}}],
        ["AT_clear_dns_override"]])
    assert record.error_record_list == []
    assert len(record.test_record_list) == 1
