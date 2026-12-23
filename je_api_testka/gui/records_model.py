"""Qt-free model behind the GUI's records page: every recorded request as one row, and two of them compared."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping

from je_api_testka.diff.sla_check import record_latency_ms
from je_api_testka.gui.diff_viewer import render_side_by_side
from je_api_testka.gui.request_model import pretty_body
from je_api_testka.utils.generate_report.report_records import content_text, failure_records, success_records

ALL, PASSED, FAILED = "all", "passed", "failed"
RECORD_FILTERS = (ALL, FAILED, PASSED)
#: Shown as the body, or the same thing in another form.
_BODY_FIELDS = ("text", "content", "json")


@dataclass
class RecordRow:
    """One recorded request as the page shows it."""

    ok: bool
    method: str
    url: str
    status: str = ""
    time: str = ""
    body: str = ""
    error: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def matches(self, outcome: str, text: str) -> bool:
        """True when the row passes the page's filter and holds ``text``."""
        if outcome != ALL and self.ok != (outcome == PASSED):
            return False
        return text.lower() in f"{self.method} {self.url} {self.status} {self.error}".lower()

    def render(self) -> str:
        """Everything about the request as text."""
        details = json.dumps(self.details, indent=2, ensure_ascii=False, default=str)
        return "\n\n".join(part for part in (self.error, self.body, details) if part)


def _success_row(record: Mapping[str, Any]) -> RecordRow:
    latency = record_latency_ms(dict(record))
    body = pretty_body(str(record.get("text") or "") or content_text(record.get("content")))
    details = {name: value for name, value in record.items() if name not in _BODY_FIELDS and value not in (None, "")}
    return RecordRow(True, str(record["request_method"]), str(record["request_url"]),
                     str(record.get("status_code") or ""), "" if latency is None else f"{latency:.1f}", body,
                     details=details)


def record_rows() -> List[RecordRow]:
    """Return the test record, failures first; credentials are masked as in the reports."""
    failures = [RecordRow(False, str(request["http_method"]).upper(), str(request["test_url"]), error=error,
                          details=request) for request, error in failure_records()]
    return failures + [_success_row(record) for record in success_records()]


def _payload(row: RecordRow) -> Any:
    try:
        return json.loads(row.body)
    except ValueError:
        return row.body


def compare_rows(left: RecordRow, right: RecordRow) -> str:
    """Return the differences between two answers."""
    return render_side_by_side({"status": left.status, "body": _payload(left)},
                               {"status": right.status, "body": _payload(right)})
