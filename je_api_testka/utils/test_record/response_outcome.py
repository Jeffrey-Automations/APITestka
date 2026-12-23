"""What every HTTP wrapper does once a response arrives or a request fails: judge it, then record it."""
from __future__ import annotations

from typing import Any, Mapping, Optional

from je_api_testka.utils.assert_result.result_check import check_result, status_is_expected
from je_api_testka.utils.exception.exceptions import APIAssertException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import describe_error, scrub
from je_api_testka.utils.test_record.request_capture import note_error
from je_api_testka.utils.test_record.test_record_class import test_record_instance


def accept_response(response: Any, response_data: dict, settings: Mapping[str, Any]) -> dict:
    """
    Judge ``response`` and record it as a success; raise when it is not one.

    A 4xx or 5xx status raises the library's own error unless ``result_check_dict`` names that
    status, so a test can expect an error response and check its body.

    :param settings: the wrapper's ``record_request_info``, ``clean_record`` and ``result_check_dict``.
    """
    checks: Optional[dict] = settings["result_check_dict"]
    if not status_is_expected(response.status_code, checks):
        response.raise_for_status()
    if settings["clean_record"]:
        test_record_instance.clean_record()
    if checks is not None:
        check_result(response_data, checks)
    if settings["record_request_info"]:
        test_record_instance.test_record_list.append(response_data)
    return {"response": response, "response_data": response_data}


def record_failure(backend: str, request: Mapping[str, Any], error: Exception) -> None:
    """Log a failed request without its payload and keep it, as ``[request, repr(error)]``, in the record."""
    note_error(error)
    apitestka_logger.error(
        f"{backend} request failed, http_method: {request.get('http_method')}, "
        f"test_url: {scrub(request.get('test_url'))}, failed: {_logged_error(error)}")
    test_record_instance.add_failure([dict(request), repr(error)])


def _logged_error(error: Exception) -> str:
    """An assertion message quotes the response, which can hold credentials, so only its type is logged."""
    return type(error).__name__ if isinstance(error, APIAssertException) else describe_error(error)
