from collections.abc import Mapping
from datetime import datetime
from typing import Dict, Union

import requests
from requests import Response, Session, delete, get, head, options, patch, post, put
from requests.structures import CaseInsensitiveDict

from je_api_testka.connection.cassette_session import active_cassette
from je_api_testka.connection.connection_options import with_auth_pair
from je_api_testka.requests_wrapper.requests_cassette import SESSION_PREFIX, send_through_cassette
from je_api_testka.requests_wrapper.requests_data import get_requests_data
from je_api_testka.utils.exception.exception_tags import (
    http_method_have_wrong_type,
    wrong_http_method_error_message,
)
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import option_names, scrub
from je_api_testka.utils.observability.otel_hooks import note_status, trace_request
from je_api_testka.utils.test_record.request_capture import (
    capture_api_request,
    note_response,
    note_response_received,
)
from je_api_testka.utils.test_record.response_outcome import accept_response, record_failure

SOAP_CONTENT_TYPE: str = "application/soap+xml"

# 建立 Session 物件，用於持久化連線
# Create Session object for persistent connections
_session = Session()

# 定義 HTTP 方法字典，包含 requests 與 session 方法
# Define HTTP method dictionary including requests and session methods
http_method_dict = {
    "get": get,
    "put": put,
    "patch": patch,
    "post": post,
    "head": head,
    "delete": delete,
    "options": options,
    "session_get": _session.get,
    "session_put": _session.put,
    "session_patch": _session.patch,
    "session_post": _session.post,
    "session_head": _session.head,
    "session_delete": _session.delete,
    "session_options": _session.options,
}


def get_http_method(http_method: str):
    """
    根據字串取得對應的 HTTP 方法，若不存在則拋出例外
    Get corresponding HTTP method from string, raise exception if not exists
    """
    apitestka_logger.info("request_method.py get_http_method")
    if not isinstance(http_method, str):
        apitestka_logger.error(
            f"requests get_http_method failed. {wrong_http_method_error_message}"
        )
        raise APITesterException(wrong_http_method_error_message)
    http_method = http_method.lower()
    if http_method not in http_method_dict:
        apitestka_logger.error(
            f"requests get_http_method failed. {http_method_have_wrong_type}"
        )
        raise APITesterException(http_method_have_wrong_type)
    return http_method_dict[http_method]


def send_requests(http_method: str, test_url: str, verify: bool = True, timeout: int = 5,
                  allow_redirects: bool = False, **kwargs) -> requests.Response:
    """
    發送 HTTP 請求，支援多種方法 (GET, POST, PUT...)
    Send HTTP request with multiple methods (GET, POST, PUT...)
    :param http_method: 使用的 HTTP 方法 / HTTP method used
    :param test_url: 測試的 URL / URL to test
    :param verify: 是否驗證 SSL / Whether to verify SSL
    :param timeout: 請求逾時秒數 / Request timeout in seconds
    :param allow_redirects: 是否允許重導 / Allow redirects
    :param kwargs: 其他參數 / Additional parameters
    :return: Response 物件 / Response object
    """
    apitestka_logger.info(
        "request_method.py send_requests "
        f"http_method: {http_method} test_url: {scrub(test_url)} verify: {verify} "
        f"timeout: {timeout} allow_redirects: {allow_redirects} options: {option_names(kwargs)}"
    )
    method = get_http_method(http_method)
    call = {"verify": verify, "timeout": timeout, "allow_redirects": allow_redirects, **with_auth_pair(kwargs)}
    cassette = active_cassette()
    with trace_request(http_method.lower().removeprefix(SESSION_PREFIX), test_url) as span:
        if cassette is None:
            response = method(test_url, **call)
        else:
            shared = _session if http_method.lower().startswith(SESSION_PREFIX) else None
            response = send_through_cassette(cassette, method, http_method.lower(), shared, test_url, call)
        note_status(span, response.status_code)
    return response


def get_response(response: requests.Response,
                 start_time: Union[str, float, int, datetime],
                 end_time: Union[str, float, int, datetime]) -> Dict[str, str]:
    """
    將 requests Response 轉換成字典，包含狀態碼、內容、標頭、cookies 等資訊
    Convert requests Response into dictionary including status code, content, headers, cookies, etc.
    """
    apitestka_logger.info(
        "request_method.py get_response "
        f"response: {response} start_time: {start_time} end_time: {end_time}"
    )
    return get_requests_data(response, start_time, end_time)


def _soap_headers(headers: Mapping[str, str] | None) -> CaseInsensitiveDict:
    """The caller's headers, with the SOAP content type unless the caller chose one."""
    merged = CaseInsensitiveDict(headers or {})
    merged.setdefault("Content-Type", SOAP_CONTENT_TYPE)
    return merged


@capture_api_request
def test_api_method_requests(http_method: str, test_url: str,
                             soap: bool = False, record_request_info: bool = True,
                             clean_record: bool = False, result_check_dict: dict = None,
                             verify: bool = True, timeout: int = 5, allow_redirects: bool = False,
                             **kwargs) -> None | Response | dict[str, str] | dict[str, Response | dict[str, str]]:
    """
    Send a request with ``requests``, check the answer and record it.

    :param http_method: ``get``, ``post``, ``put``, ``patch``, ``delete``, ``head`` or ``options``; with the prefix
        ``session_`` the connection and the cookies are kept for the next request.
    :param test_url: the URL to send the request to.
    :param soap: send ``Content-Type: application/soap+xml`` unless ``headers`` sets one.
    :param record_request_info: keep a passed request in the test record; failures are always kept.
    :param clean_record: empty the test record first.
    :param result_check_dict: what must hold, see the guide on checks. A status of 400 or more is a failure
        unless ``status_code`` expects it.
    :param verify: check the server's certificate, or a file with the certificates to trust.
    :param timeout: seconds to wait.
    :param allow_redirects: follow redirects.
    :param kwargs: any option of ``requests.request``, such as ``headers``, ``params``, ``json`` or ``data``.
    :return: ``{"response": ..., "response_data": {...}}``, or ``None`` when the request or a check failed; the
        reason is then in the test record.
    """
    settings = {"record_request_info": record_request_info, "clean_record": clean_record,
                "result_check_dict": result_check_dict}
    try:
        if soap:
            kwargs["headers"] = _soap_headers(kwargs.get("headers"))
        start_time: datetime = datetime.now()
        response = send_requests(http_method, test_url=test_url, verify=verify, timeout=timeout,
                                 allow_redirects=allow_redirects, **kwargs)
        note_response_received(response.status_code, response.content)
        response_data = get_response(response, start_time, datetime.now())
        note_response(response_data)
        return accept_response(response, response_data, settings)
    except Exception as error:
        record_failure("requests", {"http_method": http_method, "test_url": test_url, "soap": soap, **settings}, error)
