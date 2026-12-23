import json
from threading import Lock
from typing import Any, Dict, Mapping, Tuple

from je_api_testka.utils.exception.exception_tags import cant_save_json_report_record_us_null
from je_api_testka.utils.exception.exceptions import APIJsonReportException
from je_api_testka.utils.generate_report.report_path import report_path
from je_api_testka.utils.generate_report.report_records import content_text, failure_records, success_records
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

SUCCESS_FIELDS = ("status_code", "text", "content", "headers", "history", "encoding", "cookies", "elapsed",
                  "request_time_sec", "request_method", "request_url", "request_body", "start_time", "end_time")
FAILURE_FIELDS = ("http_method", "test_url", "soap", "record_request_info", "clean_record", "result_check_dict")

# 確保多執行緒寫檔安全 / Ensures thread-safe file writing
_write_lock = Lock()


def _success_entry(record: Mapping[str, Any]) -> Dict[str, str]:
    entry = {name: str(record.get(name)) for name in SUCCESS_FIELDS}
    entry["content"] = content_text(record.get("content"))
    return entry


def generate_json() -> Tuple[Dict, Dict]:
    """
    生成 JSON 格式的測試紀錄，分為成功與失敗
    Generate JSON formatted test records, separated into success and failure

    :return: (success_dict, failure_dict)
    """
    apitestka_logger.info("json_report.py generate_json")
    successes, failures = success_records(), failure_records()

    # 若成功與失敗紀錄皆為空，拋出例外
    # Raise exception if both success and failure records are empty
    if not successes and not failures:
        raise APIJsonReportException(cant_save_json_report_record_us_null)
    success_dict = {f"Success_Test{number}": _success_entry(record) for number, record in enumerate(successes, 1)}
    failure_dict = {
        f"Failure_Test{number}": {**{name: str(request.get(name)) for name in FAILURE_FIELDS}, "error": error}
        for number, (request, error) in enumerate(failures, 1)}
    return success_dict, failure_dict


def generate_json_report(json_file_name: str = "default_name") -> None:
    """
    生成 JSON 報告檔案，分別輸出成功與失敗紀錄
    Generate JSON report files, outputting success and failure records separately

    :param json_file_name: 儲存的檔案名稱 (不含副檔名)
                           File name to save (without extension)
    :raises OSError: 無法寫入檔案 / when a file cannot be written
    """
    apitestka_logger.info(f"json_report.py generate_json_report json_file_name: {json_file_name}")
    success_dict, failure_dict = generate_json()
    for suffix, entries in (("_failure.json", failure_dict), ("_success.json", success_dict)):
        with _write_lock, open(report_path(json_file_name + suffix), "w", encoding="utf-8") as file_to_write:
            json.dump(entries, file_to_write, indent=4)
