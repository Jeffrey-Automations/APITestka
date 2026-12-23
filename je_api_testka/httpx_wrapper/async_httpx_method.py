import asyncio
from datetime import datetime
from typing import Dict, Union

from httpx import AsyncClient, AsyncHTTPTransport, Response

from je_api_testka.connection.cassette_session import active_cassette, refuse_streamed_body
from je_api_testka.httpx_wrapper.client_options import split_options
from je_api_testka.httpx_wrapper.httpx_cassette import replay_options
from je_api_testka.httpx_wrapper.httpx_data import get_httpx_data
from je_api_testka.utils.exception.exception_tags import (
    http_method_have_wrong_type,
    wrong_http_method_error_message,
)
from je_api_testka.utils.exception.exceptions import APICassetteException, APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import option_names, scrub
from je_api_testka.utils.observability.otel_hooks import note_status, trace_request
from je_api_testka.utils.test_record.request_capture import (
    capture_api_request,
    note_response,
    note_response_received,
)
from je_api_testka.utils.test_record.response_outcome import accept_response, record_failure

# 定義 HTTP 方法字典，對應到 AsyncClient 的方法
# Define HTTP method dictionary mapping to AsyncClient methods
http_method_dict = {
    "get": AsyncClient.get,
    "put": AsyncClient.put,
    "patch": AsyncClient.patch,
    "post": AsyncClient.post,
    "head": AsyncClient.head,
    "delete": AsyncClient.delete,
    "options": AsyncClient.options,
}


def get_http_method_httpx_async(http_method: str):
    """
    根據字串取得對應的 HTTP 方法，若不存在則拋出例外
    Get corresponding HTTP method from string, raise exception if not exists
    """
    apitestka_logger.info(f"async_httpx_method.py get_http_method_httpx_async http_method: {http_method}")
    if not isinstance(http_method, str):
        apitestka_logger.error(
            f"httpx get_http_method_httpx_async failed. {wrong_http_method_error_message}")
        raise APITesterException(wrong_http_method_error_message)
    http_method = http_method.lower()
    if http_method not in http_method_dict:
        apitestka_logger.error(
            f"httpx get_http_method_httpx_async failed. {http_method_have_wrong_type}")
        raise APITesterException(http_method_have_wrong_type)
    return http_method_dict[http_method]


def get_httpx_response_async(
    response: Response, start_time: Union[str, float, int, datetime], end_time: Union[str, float, int, datetime]
) -> Dict[str, str]:
    """
    將 HTTPX Response 轉換成字典，包含狀態碼、內容、標頭等資訊
    Convert HTTPX Response into dictionary including status code, content, headers, etc.
    """
    apitestka_logger.info(
        "async_httpx_method.py get_httpx_response_async "
        f"response: {response} start_time: {start_time} end_time: {end_time}"
    )
    return get_httpx_data(response, start_time, end_time)


async def _request(client_options: dict, http_method: str, test_url: str, request_options: dict) -> Response:
    async with AsyncClient(**client_options) as client:
        return await asyncio.wait_for(client.request(http_method.upper(), test_url, **request_options),
                                      timeout=client_options["timeout"])


async def _request_or_replay(client_options: dict, http_method: str, test_url: str,
                             request_options: dict) -> Response:
    """Send the request, through the cassette in use if there is one."""
    cassette = active_cassette()
    if cassette is None:
        return await _request(client_options, http_method, test_url, request_options)
    refuse_streamed_body(request_options)
    if cassette.replays:
        try:
            return await _request(replay_options(client_options, cassette), http_method, test_url, request_options)
        except APICassetteException:
            if not cassette.sends:
                raise
    response = await _request(client_options, http_method, test_url, request_options)
    cassette.keep(response)
    return response


async def send_httpx_requests_async(
    http_method: str,
    test_url: str,
    timeout: int = 5,  # NOSONAR S7483: httpx's own limit for each network operation as well.
    http2: bool = False,
    verify: bool = True,
    **kwargs
) -> Response:
    """
    發送 HTTP 請求，支援多種方法 (GET, POST, PUT...)
    Send HTTP request with multiple methods (GET, POST, PUT...)

    ``timeout`` is httpx's limit for each network operation and the limit for the whole request.
    ``cert`` and ``proxies`` go to the client, as in the sync wrapper.
    """
    apitestka_logger.info(
        "async_httpx_method.py send_httpx_requests_async "
        f"http_method: {http_method} test_url: {scrub(test_url)} timeout: {timeout} http2: {http2} "
        f"verify: {verify} options: {option_names(kwargs)}"
    )
    get_http_method_httpx_async(http_method)
    client_kwargs, request_kwargs = split_options({**kwargs, "http2": http2}, verify, AsyncHTTPTransport)
    with trace_request(http_method, test_url) as span:
        response = await _request_or_replay({"timeout": timeout, **client_kwargs}, http_method, test_url,
                                            request_kwargs)
        note_status(span, response.status_code)
    return response


@capture_api_request
async def test_api_method_httpx_async(
    http_method: str,
    test_url: str,
    record_request_info: bool = True,
    clean_record: bool = False,
    result_check_dict: dict = None,
    timeout: int = 5,
    http2: bool = False,
    **kwargs,
) -> dict[str, Response | dict[str, str]] | None:
    """
    Send a request with ``httpx.AsyncClient``, check the answer and record it.

    :param http_method: ``get``, ``post``, ``put``, ``patch``, ``delete``, ``head`` or ``options``.
    :param test_url: the URL to send the request to.
    :param record_request_info: keep a passed request in the test record; failures are always kept.
    :param clean_record: empty the test record first.
    :param result_check_dict: what must hold, see the guide on checks. A status of 400 or more is a failure
        unless ``status_code`` expects it.
    :param timeout: seconds to wait.
    :param http2: use HTTP/2 when the server offers it; needs ``httpx[http2]``.
    :param kwargs: any option of ``httpx.request``; also ``verify``, ``cert`` and ``proxies``.
    :return: ``{"response": ..., "response_data": {...}}``, or ``None`` when the request or a check failed; the
        reason is then in the test record.
    """
    settings = {"record_request_info": record_request_info, "clean_record": clean_record,
                "result_check_dict": result_check_dict}
    try:
        start_time: datetime = datetime.now()
        response = await send_httpx_requests_async(
            http_method, test_url=test_url, timeout=timeout, http2=http2, **kwargs
        )
        note_response_received(response.status_code, response.content)
        response_data = get_httpx_response_async(response, start_time, datetime.now())
        note_response(response_data)
        return accept_response(response, response_data, settings)
    except Exception as error:
        record_failure("httpx async", {"http_method": http_method, "test_url": test_url, **settings}, error)


def delegate_async_httpx(
    http_method: str,
    test_url: str,
    record_request_info: bool = True,
    clean_record: bool = False,
    result_check_dict: dict = None,
    timeout: int = 5,
    **kwargs,
) -> dict[str, Response | dict[str, str]] | None:
    """
    同步呼叫非同步 API 測試方法，方便在非 async 環境使用
    Run async API test method synchronously, useful in non-async environments
    """
    return asyncio.run(
        test_api_method_httpx_async(
            http_method, test_url, record_request_info, clean_record, result_check_dict, timeout, **kwargs
        )
    )
