"""Expected error statuses, JSON bodies of any status and SOAP headers, on every HTTP backend."""
from __future__ import annotations

import pytest

from je_api_testka import test_api_method_httpx as httpx_request
from je_api_testka import test_api_method_requests as requests_request
from je_api_testka import test_record_instance as record
from je_api_testka.httpx_wrapper.async_httpx_method import delegate_async_httpx

BACKENDS = pytest.mark.parametrize("send", [requests_request, httpx_request, delegate_async_httpx],
                                   ids=["requests", "httpx", "httpx_async"])


@BACKENDS
@pytest.mark.parametrize("status", [404, 500, {"$in": [404, 410]}])
def test_an_expected_error_status_passes(send, status, mock_url):
    code = status if isinstance(status, int) else 404
    result = send("get", f"{mock_url}/status/{code}", timeout=30, result_check_dict={
        "status_code": status, "json.error.code": code, "json.error.reasons": {"$length": 2}})
    assert result["response_data"]["status_code"] == code
    assert len(record.test_record_list) == 1
    assert record.error_record_list == []


@BACKENDS
@pytest.mark.parametrize("checks", [None, {"status_code": 200}, {"json.error.code": 404}])
def test_an_unexpected_error_status_still_fails(send, checks, mock_url):
    assert send("get", f"{mock_url}/status/404", timeout=30, result_check_dict=checks) is None
    assert record.test_record_list == []
    assert "404" in record.error_record_list[0][1]
    assert "Error(" in record.error_record_list[0][1]


@BACKENDS
def test_the_json_body_is_recorded_for_a_created_response(send, mock_url):
    result = send("post", f"{mock_url}/status/201", timeout=30)
    assert result["response_data"]["json"]["error"]["code"] == 201


def test_soap_keeps_the_callers_headers_and_checks(mock_url):
    result = requests_request("post", f"{mock_url}/post", soap=True, timeout=30, data="<a/>",
                              headers={"SOAPAction": "urn:x"}, result_check_dict={"status_code": 200})
    sent = {name.lower(): value for name, value in result["response_data"]["json"]["headers"].items()}
    assert sent["soapaction"] == "urn:x"
    assert sent["content-type"] == "application/soap+xml"


def test_soap_content_type_can_be_chosen(mock_url):
    result = requests_request("post", f"{mock_url}/post", soap=True, timeout=30, data="<a/>",
                              headers={"content-type": "text/xml"})
    sent = {name.lower(): value for name, value in result["response_data"]["json"]["headers"].items()}
    assert sent["content-type"] == "text/xml"


def test_soap_checks_are_not_dropped(mock_url):
    assert requests_request("post", f"{mock_url}/post", soap=True, timeout=30,
                            result_check_dict={"status_code": 201}) is None
    assert "status_code: value should be 201" in record.error_record_list[0][1]


@BACKENDS
@pytest.mark.parametrize("auth", [["ann", "secret"], ("ann", "secret")], ids=["from JSON", "from Python"])
def test_basic_authorization_as_a_pair(send, auth, mock_url):
    sent = send("get", f"{mock_url}/get", timeout=30, auth=auth)["response_data"]["json"]["headers"]
    assert sent["Authorization"] == "Basic YW5uOnNlY3JldA=="
