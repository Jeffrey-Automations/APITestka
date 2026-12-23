"""Helpers shared by the ``apitestka`` subcommands."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from threading import Lock
from types import TracebackType
from typing import Any, List, Tuple

from je_action_core import ExecutionReporter

from je_api_testka.runner.suite import SuiteOptions, run_suite
from je_api_testka.utils.executor.action_executor import execute_action, execute_files, executor, teardown_actions
from je_api_testka.utils.executor.action_step import REQUEST_COMMANDS
from je_api_testka.utils.file_process.get_dir_file_list import get_dir_files_as_list
from je_api_testka.utils.json.json_file.json_file import read_action_json
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import describe_action, mask_secrets, scrub
from je_api_testka.utils.test_record.test_record_class import RECORDED_ATTRIBUTE, test_record_instance

EXIT_OK: int = 0
EXIT_FAILED: int = 1
EXIT_USAGE: int = 2
_SHOWN_ERROR_LENGTH: int = 500


class _CountingReporter(ExecutionReporter):
    """The executor's reporter for one CLI run: passes every event on and counts the actions that raised."""

    def __init__(self, delegate: ExecutionReporter) -> None:
        self._delegate = delegate
        self._lock = Lock()
        self.raised: List[Tuple[Any, Exception]] = []

    def on_start(self, action_list: Any) -> None:
        self._delegate.on_start(action_list)

    def on_event(self, action: Any) -> None:
        self._delegate.on_event(action)

    def on_success(self, action: Any) -> None:
        self._delegate.on_success(action)

    def on_failure(self, action: Any, error: Exception) -> None:
        # AT_run_actions_parallel runs actions on several threads.
        with self._lock:
            self.raised.append((action, error))
        self._delegate.on_failure(action, error)

    def on_empty(self, action_list: Any) -> None:
        self._delegate.on_empty(action_list)

    def on_records(self, records: Mapping[str, Any]) -> None:
        self._delegate.on_records(records)


class FailureCount:
    """
    Counts what fails while its ``with`` block runs.

    The executor records a failed action and goes on, and a request that fails is kept in the
    test record without raising, so a run that failed returns like one that passed. ``failed``
    adds the two up: the actions that raised, and the requests added to the failure record. A
    failure that did both (it is marked, see ``RECORDED_ATTRIBUTE``) counts once.
    """

    def __init__(self) -> None:
        self._settings = executor.settings
        self._reporter = _CountingReporter(self._settings.reporter)
        self._recorded_before = 0

    def __enter__(self) -> FailureCount:
        self._settings = executor.settings
        self._reporter = _CountingReporter(self._settings.reporter)
        self._recorded_before = len(test_record_instance.error_record_list)
        executor.settings = replace(self._settings, reporter=self._reporter)
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None,
                 trace: TracebackType | None) -> None:
        executor.settings = self._settings

    @property
    def _recorded(self) -> List[list]:
        return test_record_instance.error_record_list[self._recorded_before:]

    @property
    def failed(self) -> int:
        """How many actions raised or requests were recorded as failed since the block was entered."""
        both = sum(1 for _action, error in self._reporter.raised if getattr(error, RECORDED_ATTRIBUTE, False))
        return len(self._reporter.raised) + max(len(self._recorded) - both, 0)

    def descriptions(self) -> List[str]:
        """One line per failure, with the credentials in URLs and error texts masked."""
        marked = {repr(error) for _action, error in self._reporter.raised if getattr(error, RECORDED_ATTRIBUTE, False)}
        lines = [f"{describe_action(action)}: {_shown(repr(error))}" for action, error in self._reporter.raised]
        for request, error in self._recorded:
            if error not in marked:
                target = scrub(request.get("test_url") or request.get("url") or "")
                lines.append(f"{str(request.get('http_method') or '').upper()} {target}: {_shown(error)}".strip())
        return lines


def run_action_file(file: str, options: SuiteOptions | None = None) -> int:
    """:func:`run_action_document` for a file."""
    return run_action_document(read_action_json(file), options)


def run_action_document(document: Any, options: SuiteOptions | None = None) -> int:
    """
    Run the actions ``options`` select from the content of an action file and return how many that were.

    Its ``teardown`` actions run last, whatever happened, unless nothing was selected.
    """
    actions, teardown = executor.settings.rules.extract(document), teardown_actions(document)
    count = None
    try:
        count = run_suite(actions, options or SuiteOptions(), executor.execute_action, REQUEST_COMMANDS.__contains__)
    finally:
        if teardown and count != 0:
            executor.execute_action(teardown)
    return count


def _shown(error: str) -> str:
    text = mask_secrets(scrub(error))
    return text if len(text) <= _SHOWN_ERROR_LENGTH else f"{text[:_SHOWN_ERROR_LENGTH]}..."


def run_action_path(target: Path) -> int:
    """Execute an action JSON file, or every JSON file in a directory; return 2 when ``target`` is missing."""
    if target.is_dir():
        execute_files(get_dir_files_as_list(str(target)))
    elif target.is_file():
        execute_action(read_action_json(str(target)))
    else:
        apitestka_logger.error(f"cli: path not found: {target}")
        return EXIT_USAGE
    return EXIT_OK
