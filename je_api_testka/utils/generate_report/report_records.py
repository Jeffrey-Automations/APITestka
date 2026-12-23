"""
The test record as the reports show it: one shape for every protocol, with the credentials masked.

A record of a protocol other than HTTP has no ``request_url`` and may have no ``content``, or a list of
messages in it; :func:`success_records` and :func:`failure_records` level that out for the report writers.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Tuple

from je_api_testka.utils.logging.redaction import REDACTED, mask_secrets
from je_api_testka.utils.test_record.test_record_class import test_record_instance

#: Shown for a target or method the record does not name.
UNKNOWN: str = "?"
_URL_FIELDS = ("request_url", "test_url", "url")


class _Masking:
    """Whether reports mask credentials, for the whole process."""

    enabled: bool = True


def set_report_masking(enabled: bool) -> None:
    """
    Mask credentials in reports (the default) or show them.

    For whoever runs the tests, from Python or with ``apitestka run --show-secrets``; there is no action command.
    """
    _Masking.enabled = enabled


def shown_in_report(value: Any) -> Any:
    """Return ``value`` as a report may show it."""
    return mask_secrets(value) if _Masking.enabled else value


def record_target(record: Mapping[str, Any]) -> str:
    """Return the URL a success or failure record is about, whatever protocol wrote it, or ``""``."""
    return str(next((record[name] for name in _URL_FIELDS if record.get(name)), ""))


def _cookies(cookies: Any) -> Any:
    """Cookie values are credentials whatever their name is."""
    return {name: REDACTED for name in cookies} if _Masking.enabled and isinstance(cookies, Mapping) else cookies


def content_text(content: Any) -> str:
    """Return a response body as text: bytes that are not UTF-8 lose what cannot be shown, a stream is joined."""
    if isinstance(content, (list, tuple)):
        return "\n".join(content_text(item) for item in content)
    if isinstance(content, (bytes, bytearray)):
        return bytes(content).decode("utf-8", errors="replace")
    return "" if content is None else str(content)


def success_records() -> List[Dict[str, Any]]:
    """Return a copy of every success record, with ``request_url`` and ``request_method`` for every protocol."""
    records = []
    for record in list(test_record_instance.test_record_list):
        shown = {**shown_in_report(dict(record)), "cookies": _cookies(record.get("cookies"))}
        shown["request_url"] = shown_in_report(record_target(record)) or UNKNOWN
        shown["request_method"] = record.get("request_method") or UNKNOWN
        records.append(shown)
    return records


def failure_records() -> List[Tuple[Dict[str, Any], str]]:
    """Return ``(request, error)`` for every failure, with ``test_url`` and ``http_method`` for every protocol."""
    failures = []
    for record in list(test_record_instance.error_record_list):
        request = dict(record[0]) if record and isinstance(record[0], Mapping) else {}
        shown = shown_in_report(request)
        shown["test_url"] = shown_in_report(record_target(request)) or UNKNOWN
        shown["http_method"] = request.get("http_method") or UNKNOWN
        failures.append((shown, shown_in_report(str(record[1])) if len(record) > 1 else ""))
    return failures
