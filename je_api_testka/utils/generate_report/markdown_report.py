"""
Markdown report renderer.

Suitable for pasting into GitHub issues, PR descriptions, or Slack threads.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from je_api_testka.utils.generate_report.report_path import report_path
from je_api_testka.utils.generate_report.report_records import UNKNOWN, failure_records, success_records

DEFAULT_MARKDOWN_FILENAME: str = "apitestka_report.md"


def _cell(value: object) -> str:
    """One table cell: a pipe or a line break in it would end the cell or the row."""
    return UNKNOWN if value is None else " ".join(str(value).split()).replace("|", "\\|")


def _row(*values: object) -> str:
    return f"| {' | '.join(map(_cell, values))} |"


def _format_success_row(record: dict) -> str:
    return _row(record["request_method"], record["request_url"], record.get("status_code"),
                record.get("request_time_sec"))


def render_markdown(title: str = "APITestka Report") -> str:
    """Render the global test record into a markdown string."""
    lines: List[str] = [f"# {title}", ""]
    successes, failures = success_records(), failure_records()

    lines.append(f"**Successes:** {len(successes)}  ")
    lines.append(f"**Failures:** {len(failures)}")
    lines.append("")

    if successes:
        lines.append("## Successful requests")
        lines.append("| Method | URL | Status | Elapsed (s) |")
        lines.append("|---|---|---|---|")
        lines.extend(_format_success_row(record) for record in successes)
        lines.append("")
    if failures:
        lines.append("## Failed requests")
        lines.append("| Method | URL | Error |")
        lines.append("|---|---|---|")
        lines.extend(_row(meta["http_method"], meta["test_url"], message) for meta, message in failures)
        lines.append("")
    return "\n".join(lines)


def generate_markdown_report(file_name: str = DEFAULT_MARKDOWN_FILENAME,
                             title: Optional[str] = None) -> Path:
    """Write the markdown report to disk and return the path."""
    target = Path(report_path(file_name))
    target.write_text(render_markdown(title or "APITestka Report"), encoding="utf-8")
    return target
