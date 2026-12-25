"""Count what fails in a run of actions, which returns like one that passed."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from threading import Lock
from types import TracebackType
from typing import Any, List, Tuple

from je_action_core import ExecutionReporter

from je_api_testka.utils.executor.action_executor import executor
from je_api_testka.utils.logging.redaction import describe_action, mask_secrets, scrub
from je_api_testka.utils.test_record.test_record_class import RECORDED_ATTRIBUTE, test_record_instance

_SHOWN_ERROR_LENGTH: int = 500


def _shown(error: str) -> str:
    text = mask_secrets(scrub(error))
    return text if len(text) <= _SHOWN_ERROR_LENGTH else f"{text[:_SHOWN_ERROR_LENGTH]}..."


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
