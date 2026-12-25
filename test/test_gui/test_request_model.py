"""Tests for the Qt-free model behind the request page."""
from __future__ import annotations

import pytest

from je_api_testka.gui import request_model
from je_api_testka.gui.request_model import (
    RequestAuth,
    RequestSpec,
    describe_response,
    parse_json_field,
    pretty_body,
    readable_size,
    request_options,
    send_request,
    spec_from_action,
    spec_to_action,
)
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.test_record.test_record_class import test_record_instance


def test_parse_json_field():
    assert parse_json_field("  ", "Params") is None
    assert parse_json_field('{"a": 1}', "Params") == {"a": 1}
    with pytest.raises(ValueError, match="Params: not valid JSON"):
        parse_json_field("{a", "Params")


@pytest.mark.parametrize(("auth", "expected"), [
    (RequestAuth(), {}),
    (RequestAuth("basic", "u", "p"), {"auth": ["u", "p"]}),
    (RequestAuth("bearer", "", "t"), {"headers": {"Authorization": "Bearer t"}}),
    (RequestAuth("header", "X-Key", "k"), {"headers": {"X-Key": "k"}}),
    (RequestAuth("query", "key", "k"), {"params": {"key": "k"}}),
])
def test_authorization_goes_where_its_kind_says(auth, expected):
    assert request_options(RequestSpec("get", "u", auth=auth)) == expected


@pytest.mark.parametrize(("mode", "body", "expected"), [
    ("none", None, {}), ("json", {"a": 1}, {"json": {"a": 1}}), ("json", [], {"json": []}),
    ("form", {"a": "1"}, {"data": {"a": "1"}}), ("text", "plain", {"data": "plain"}), ("text", "", {}),
])
def test_body_modes(mode, body, expected):
    assert request_options(RequestSpec("post", "u", body_mode=mode, body=body)) == expected


def test_a_secret_is_not_in_the_repr():
    assert "hunter2" not in repr(RequestSpec("get", "u", auth=RequestAuth("basic", "u", "hunter2")))


@pytest.mark.parametrize("backend", ["requests", "httpx", "httpx_async"])
def test_send_request_fills_in_variables(mock_url, variables, backend):
    variables.set("base", mock_url)
    variables.set("page", "3")
    outcome = send_request(RequestSpec("get", "{{base}}/get", backend, {"page": "{{page}}"}, {"X-Test": "1"},
                                       checks={"status_code": 200, "json.args.page": "{{page}}"}))
    view = describe_response(outcome.data)
    assert (view.status, view.status_class) == (200, "success")
    assert '"page": "3"' in view.body
    assert "content-type" in view.headers.lower()
    assert [check.field for check in outcome.checks] == ["status_code", "json.args.page"]
    assert outcome.problems == []
    assert len(test_record_instance.test_record_list) == 1


@pytest.mark.parametrize("backend", ["requests", "httpx", "httpx_async"])
def test_an_error_status_is_shown_and_counts_as_a_failure(mock_url, backend):
    outcome = send_request(RequestSpec("get", f"{mock_url}/status/404", backend))
    assert describe_response(outcome.data).status == 404
    assert "reasons" in describe_response(outcome.data).body
    assert test_record_instance.test_record_list == []
    assert "404" in str(test_record_instance.error_record_list[0][1])


def test_an_expected_error_status_passes(mock_url):
    outcome = send_request(RequestSpec("get", f"{mock_url}/status/404", checks={"status_code": 404}))
    assert outcome.problems == []
    assert len(test_record_instance.test_record_list) == 1
    assert test_record_instance.error_record_list == []


def test_every_failed_check_is_reported_and_the_failure_recorded_once(mock_url):
    outcome = send_request(RequestSpec("get", f"{mock_url}/get",
                                       checks={"status_code": 201, "json.method": "GET",
                                               "json.none": {"$exists": True}}))
    assert [bool(check.problem) for check in outcome.checks] == [True, False, True]
    assert len(outcome.problems) == 2
    assert len(test_record_instance.error_record_list) == 1
    assert test_record_instance.test_record_list == []


def test_send_request_errors(mock_url, variables):
    with pytest.raises(APITesterException, match="URL is empty"):
        send_request(RequestSpec("get", "  "))
    with pytest.raises(APITesterException, match="unknown backend"):
        send_request(RequestSpec("get", f"{mock_url}/get", backend="curl"))
    with pytest.raises(APITesterException, match="missing"):
        send_request(RequestSpec("get", "{{missing}}/get"))
    assert test_record_instance.error_record_list == []


def test_no_response_is_an_error_and_in_the_record():
    with pytest.raises(APITesterException):
        send_request(RequestSpec("get", "http://127.0.0.1:1/", timeout=2))
    assert len(test_record_instance.error_record_list) == 1


@pytest.mark.parametrize("backend, function", [("httpx", "test_api_method_httpx"),
                                               ("httpx_async", "test_api_method_httpx_async")])
def test_tls_and_redirect_switches_reach_the_httpx_backends(monkeypatch, backend, function):
    seen = {}

    def _sync(**kwargs):
        seen.update(kwargs)
        return {"response_data": {}}

    async def _async(**kwargs):
        return _sync(**kwargs)

    monkeypatch.setattr(request_model, function, _async if backend == "httpx_async" else _sync)
    send_request(RequestSpec("get", "https://api.invalid", backend, verify=False, allow_redirects=True))
    assert (seen["verify"], seen["follow_redirects"]) == (False, True)


def test_an_action_and_the_page_say_the_same():
    spec = RequestSpec("post", "{{base}}/items", "requests", {"q": ["1", "2"]}, {"A": "b"}, "json", {"n": 1},
                       RequestAuth("basic", "u", "{{password}}"), 30, False, True, True, {"status_code": 201})
    action = spec_to_action(spec)
    assert action == ["AT_test_api_method", {
        "http_method": "post", "test_url": "{{base}}/items", "params": {"q": ["1", "2"]}, "headers": {"A": "b"},
        "auth": ["u", "{{password}}"], "json": {"n": 1}, "timeout": 30, "verify": False, "allow_redirects": True,
        "soap": True, "result_check_dict": {"status_code": 201}}]
    assert spec_from_action(action) == spec


def test_defaults_are_left_out_of_an_action():
    command, options = spec_to_action(RequestSpec("get", " https://api.invalid "))
    assert command == "AT_test_api_method_httpx"
    assert options == {"http_method": "get", "test_url": "https://api.invalid", "timeout": 10}
    with pytest.raises(APITesterException, match="URL is empty"):
        spec_to_action(RequestSpec("get", ""))


@pytest.mark.parametrize("action", [[], ["AT_sleep", {}], ["AT_test_api_method"], ["AT_test_api_method", ["get"]]])
def test_other_actions_are_not_requests(action):
    with pytest.raises(APITesterException):
        spec_from_action(action)


@pytest.mark.parametrize(("status", "status_class"), [(204, "success"), (302, "redirect"), (404, "client-error"),
                                                      (503, "server-error")])
def test_describe_response_status_classes(status, status_class):
    view = describe_response({"status_code": status, "text": "not json", "headers": {"A": "b"}, "content": b"xy"})
    assert (view.status_class, view.body, view.headers, view.size) == (status_class, "not json", "A: b", "2 B")


def test_sizes_and_bodies():
    assert [readable_size(size) for size in (0, 1536, 2 * 1024 * 1024)] == ["0 B", "1.5 KB", "2.0 MB"]
    assert pretty_body('{"名": 1}') == '{\n  "名": 1\n}'
    assert pretty_body("") == ""
