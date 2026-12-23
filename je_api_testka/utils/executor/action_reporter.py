"""What the executor writes to the log: which command ran against what, never its payload or result."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from je_action_core import ExecutionReporter

from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import describe_action, describe_error


class ActionLogReporter(ExecutionReporter):
    """Events at DEBUG, successes and the record count at INFO, failures at ERROR; credentials stay out."""

    def on_event(self, action: Any) -> None:
        apitestka_logger.debug(f"Execute event {describe_action(action)}")

    def on_success(self, action: Any) -> None:
        apitestka_logger.info(f"Execute {describe_action(action)}")

    def on_failure(self, action: Any, error: Exception) -> None:
        apitestka_logger.error(f"Execute {describe_action(action)} failed. {describe_error(error)}")

    def on_empty(self, action_list: Any) -> None:
        apitestka_logger.error("Execute failed. action list is empty")

    def on_records(self, records: Mapping[str, Any]) -> None:
        apitestka_logger.info(f"Executed {len(records)} action(s)")
