"""
Tiny terminal summary printer (no external TUI library).

Renders the current global test record, or a saved JSON report, as ANSI-coloured
text suitable for final-step CI output.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence, TextIO, Tuple

from je_api_testka.utils.generate_report.report_records import failure_records
from je_api_testka.utils.test_record.test_record_class import test_record_instance

GREEN: str = "\033[32m"
RED: str = "\033[31m"
RESET: str = "\033[0m"
DIM: str = "\033[2m"
SHOWN_FAILURES: int = 5


def _render(success: int, failures: Sequence[Tuple[str, str]]) -> str:
    lines = [
        f"{DIM}APITestka summary{RESET}",
        f"  {GREEN}OK    {success}{RESET}",
        f"  {RED}FAIL  {len(failures)}{RESET}",
    ]
    if failures:
        lines.append(f"{RED}Recent failures:{RESET}")
        lines.extend(f"  - {url}: {error}" for url, error in failures[-SHOWN_FAILURES:])
    return "\n".join(lines)


def render_terminal_summary() -> str:
    """Return a multi-line ANSI string summarising successes vs failures."""
    failures = [(request["test_url"], error) for request, error in failure_records()]
    return _render(len(test_record_instance.test_record_list), failures)


def render_report_summary(name: str) -> str:
    """
    Return the same summary for the report ``generate_json_report(name)`` wrote.

    :raises OSError: when ``<name>_success.json`` or ``<name>_failure.json`` cannot be read
    :raises ValueError: when one of them is not a JSON report
    """
    success, failure = (_read_report(f"{name}_{part}.json") for part in ("success", "failure"))
    return _render(len(success), [(entry.get("test_url", ""), entry.get("error", "")) for entry in failure.values()])


def _read_report(path: str) -> dict:
    report = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(report, dict) or not all(isinstance(entry, dict) for entry in report.values()):
        raise ValueError(f"{path} is not a JSON report")
    return report


def print_terminal_summary(stream: TextIO = None) -> None:
    import sys
    target = stream or sys.stdout
    print(render_terminal_summary(), file=target)
