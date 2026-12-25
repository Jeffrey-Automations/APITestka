from typing import Dict, Union

from httpx import Response

from je_api_testka.utils.logging.loggin_instance import apitestka_logger


def get_httpx_data(response: Response,
                   start_time: Union[str, float, int],
                   end_time: Union[str, float, int]) -> Dict[str, str]:
    """
    將 HTTPX Response 轉換成字典，包含狀態碼、內容、標頭、cookies 等資訊
    Convert HTTPX Response into dictionary including status code, content, headers, cookies, etc.
    """
    apitestka_logger.info(
        "httpx_data.py get_httpx_data "
        f"response: {response} "
        f"start_time:{start_time} "
        f"end_time: {end_time}"
    )

    # 建立回應資料字典
    # Build response data dictionary
    response_data = {
        "status_code": response.status_code,   # 狀態碼 / HTTP status code
        "text": response.text,                 # 回應文字 / Response text
        "content": response.content,           # 回應內容 (bytes) / Response content (bytes)
        "headers": response.headers,           # 回應標頭 / Response headers
        "history": response.history,           # 請求歷史紀錄 / Request history
        "encoding": response.encoding,         # 編碼方式 / Response encoding
        "cookies": dict(response.cookies),  # Cookies 轉換成 dict / Convert cookies to dict
        "elapsed": response.elapsed,           # 請求耗時 / Request elapsed time
        "request_time_sec": response.elapsed.total_seconds(),  # 耗時秒數 / Elapsed time in seconds
        "request_method": response.request.method,  # 請求方法 / Request method
        "request_url": str(response.request.url),   # 請求 URL（文字）/ Request URL as text, like requests
        "request_body": "",                         # 請求 Body (預設空) / Request body (default empty)
        "start_time": start_time,                   # 測試開始時間 / Test start time
        "end_time": end_time                        # 測試結束時間 / Test end time
    }

    try:
        # 任何狀態碼都解析 JSON：201 或 4xx 的內容也需要檢查
        # Parsed for every status: a 201 or an error response has a body to check too
        response_data.update({"json": response.json()})
    except ValueError:  # not JSON, or not text at all
        response_data.update({"json": None})
    return response_data
