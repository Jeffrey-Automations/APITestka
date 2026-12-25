"""Credentials and payloads stay out of the log (code review CR-01)."""
from __future__ import annotations

import logging

import pytest

from je_api_testka import (
    XMLParser,
    execute_action,
    test_api_method_httpx as httpx_request,
    test_api_method_requests as requests_request,
)
from je_api_testka.httpx_wrapper.async_httpx_method import delegate_async_httpx
from je_api_testka.utils.logging.redaction import REDACTED, describe_action, option_names, scrub

SECRET = "fixture-value-that-must-not-be-logged"  # NOSONAR S2068 - test data


@pytest.mark.parametrize("text, kept", [
    (f"https://user:{SECRET}@api.invalid/x", "https://user:"),
    (f"https://api.invalid/x?access_token={SECRET}&page=2", "page=2"),
    (f"https://api.invalid/x?client_secret={SECRET}", "client_secret="),
    (f"InvalidHeader('Bearer {SECRET}')", "Bearer"),
])
def test_scrub_masks_credentials_and_keeps_the_rest(text, kept):
    masked = scrub(text)
    assert SECRET not in masked
    assert REDACTED in masked
    assert kept in masked


def test_scrub_leaves_ordinary_text_alone():
    assert scrub("https://api.invalid/items?page=2&sort=name") == "https://api.invalid/items?page=2&sort=name"


def test_describe_action_names_options_without_values():
    line = describe_action(["AT_test_api_method", {
        "http_method": "get", "test_url": "https://api.invalid", "headers": {"Authorization": SECRET}}])
    assert line == "AT_test_api_method http_method=get test_url=https://api.invalid options=['headers']"


@pytest.mark.parametrize("action, expected", [
    (["AT_fake_uuid"], "AT_fake_uuid"),
    (["AT_set_variable", ["token", SECRET]], "AT_set_variable (2 positional)"),
    ("not an action", "<str>"),
])
def test_describe_action_other_shapes(action, expected):
    assert describe_action(action) == expected


def test_option_names_are_sorted():
    assert option_names({"json": 1, "auth": 2}) == ["auth", "json"]


@pytest.mark.parametrize("send", [requests_request, httpx_request, delegate_async_httpx],
                         ids=["requests", "httpx", "httpx_async"])
@pytest.mark.parametrize("path", ["/post", "/status/500"])
def test_wrappers_log_no_payload(send, path, mock_url, caplog):
    with caplog.at_level(logging.DEBUG, logger="APITestka"):
        send("post", f"{mock_url}{path}", timeout=30, headers={"Authorization": f"Bearer {SECRET}"},
             json={"password": SECRET}, params={"api_key": SECRET}, result_check_dict={"text": SECRET})
    assert caplog.records
    assert SECRET not in caplog.text


def test_executor_logs_neither_arguments_nor_results(caplog):
    with caplog.at_level(logging.DEBUG, logger="APITestka"):
        execute_action([["AT_set_variable", {"name": "token", "value": SECRET}],
                        ["AT_get_variable", {"name": "token"}],
                        ["AT_clear_variables"]])
    assert "AT_set_variable" in caplog.text
    assert SECRET not in caplog.text


def test_xml_parser_does_not_log_the_document(caplog):
    with caplog.at_level(logging.DEBUG, logger="APITestka"):
        XMLParser(f"<a>{SECRET}</a>")
    assert SECRET not in caplog.text
