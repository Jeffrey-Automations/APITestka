"""Run the actions of an action file, and its ``teardown`` actions after them."""
from __future__ import annotations

from typing import List

from je_api_testka.runner.suite import SuiteOptions, run_suite
from je_api_testka.utils.executor.action_executor import executor
from je_api_testka.utils.executor.action_step import REQUEST_COMMANDS


def run_actions(actions: List[list], teardown: List[list], options: SuiteOptions) -> int:
    """
    Run the actions ``options`` select and return how many that were.

    ``teardown`` runs last, whatever happened, unless nothing was selected.
    """
    count = None
    try:
        count = run_suite(actions, options, executor.execute_action, REQUEST_COMMANDS.__contains__)
    finally:
        if teardown and count != 0:
            executor.execute_action(teardown)
    return count
