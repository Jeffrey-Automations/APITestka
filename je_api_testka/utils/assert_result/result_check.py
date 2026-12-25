from typing import Any, Mapping, Optional

from je_api_testka.utils.assert_result.matchers import mismatch
from je_api_testka.utils.assert_result.response_path import resolve_path
from je_api_testka.utils.exception.exceptions import APIAssertException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

STATUS_FIELD: str = "status_code"


def field_mismatch(result_dict: Mapping[str, Any], path: str, expected: Any) -> Optional[str]:
    """
    檢查單一欄位，回傳不符合的原因，符合時回傳 None
    Check one ``result_check_dict`` entry; return why it does not hold, or ``None`` when it does.

    ``path`` is a recorded field, a dotted path or a JSONPath (see ``response_path``); ``expected`` is a
    literal or an operator object (see ``matchers``).
    """
    problem = mismatch(resolve_path(result_dict, path), expected)
    return None if problem is None else f"{path}: {problem}"


def check_result(result_dict: dict, result_check_dict: dict) -> None:
    """
    檢查回應資料是否符合預期
    Check if response data matches expected values

    :param result_dict: 回應結果字典 (get_api_response_data 的回傳資料)
                        Response result dictionary (returned from get_api_response_data)
    :param result_check_dict: 包含要檢查的 key 與預期值的字典
                              Dictionary with keys and expected values to validate result_dict
    :return: 無回傳值，若檢查失敗則拋出例外
             No return value, raises exception if validation fails
    """
    # 只記錄欄位名稱，回應內容可能含有憑證
    # Only the field names are logged: a response can carry credentials
    apitestka_logger.info(f"result_check.py check_result fields: {sorted(result_check_dict)}")
    for key, value in result_check_dict.items():
        message = field_mismatch(result_dict, key, value)
        if message is not None:
            apitestka_logger.error(f"result_check.py check_result failed on field: {key}")
            raise APIAssertException(message)


def status_is_expected(status_code: int, result_check_dict: Optional[Mapping[str, Any]]) -> bool:
    """
    檢查是否明確預期這個狀態碼
    True when ``result_check_dict`` names this status, so a 4xx or 5xx response is what the test wants.
    """
    if not result_check_dict or STATUS_FIELD not in result_check_dict:
        return False
    return mismatch(status_code, result_check_dict[STATUS_FIELD]) is None
