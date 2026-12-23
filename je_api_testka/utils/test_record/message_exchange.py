"""Judge and record an exchange of messages (SSE, WebSocket) the way the HTTP wrappers do a response."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Mapping, Optional

from je_api_testka.utils.assert_result.result_check import check_result
from je_api_testka.utils.exception.exceptions import APIAssertException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import describe_error
from je_api_testka.utils.test_record.test_record_class import test_record_instance


def _parsed(message: str) -> Any:
    try:
        return json.loads(message)
    except ValueError:
        return message


def message_fields(messages: List[Any]) -> Dict[str, Any]:
    """Return ``json``, a list with every message parsed (or as text when it is not JSON), and ``text``."""
    texts = [message.decode("utf-8", errors="replace") if isinstance(message, bytes) else message
             for message in messages]
    return {"json": [_parsed(text) for text in texts], "text": "\n".join(texts)}


def accept_exchange(record: Dict[str, Any], checks: Optional[Mapping[str, Any]], keep: bool) -> Dict[str, Any]:
    """Check ``record`` and keep it as a success when ``keep``; raise ``APIAssertException`` when a check fails."""
    if checks is not None:
        check_result(record, dict(checks))
    if keep:
        test_record_instance.test_record_list.append(record)
    return record


def record_exchange_failure(backend: str, request: Mapping[str, Any], error: Exception) -> None:
    """Log a failed exchange without its messages and keep it in the failure record."""
    # An assertion message quotes what was received, which can hold credentials.
    shown = type(error).__name__ if isinstance(error, APIAssertException) else describe_error(error)
    apitestka_logger.error(f"{backend} failed: {shown}")
    test_record_instance.add_failure([dict(request), repr(error)])
