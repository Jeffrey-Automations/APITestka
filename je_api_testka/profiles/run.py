"""
Run a prepared script: once as a functional test, as a load test, or again and again as a monitor.

* ``functional`` runs the steps in this process and is judged by what failed, not by an exit status;
* ``load`` runs the converted steps on LoadDensity, in its own process, and is judged from its summary;
* ``synthetic`` lets WebRunner's :class:`SyntheticMonitor` repeat the functional check. It never puts load on
  the target. A failed check raises inside the monitor, so it counts towards ``failure_threshold``.
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional

from je_api_testka.integrations.load_density_runner import run_load_test
from je_api_testka.profiles.script import FUNCTIONAL, FunctionalOptions, PreparedRun
from je_api_testka.runner.failure_count import FailureCount
from je_api_testka.runner.isolation import isolated_run
from je_api_testka.runner.suite import SuiteOptions, run_suite
from je_api_testka.utils.exception.exceptions import APIAssertException, APITesterException
from je_api_testka.utils.executor.action_executor import executor
from je_api_testka.utils.executor.action_step import REQUEST_COMMANDS

WEB_RUNNER_MISSING: str = ("the synthetic profile repeats its check with WebRunner's monitor. "
                           "Install with `pip install je_web_runner`.")
AlertSink = Callable[[Dict[str, Any]], None]


@dataclass
class ProfileResult:
    """How a run ended: ``ok``, or the ``problems`` that failed it."""

    profile: str
    problems: List[str] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """True when nothing failed."""
        return not self.problems

    def to_dict(self) -> dict:
        """JSON-ready form: ``profile``, ``ok``, ``problems`` and ``summary``."""
        return {"profile": self.profile, "ok": self.ok, "problems": self.problems, "summary": self.summary}


def run_functional(prepared: PreparedRun) -> ProfileResult:
    """Run the steps once; a step that raised and a request recorded as failed both fail the run."""
    workers = prepared.options.workers if isinstance(prepared.options, FunctionalOptions) else 1
    with FailureCount() as failures:
        count = run_suite(prepared.actions, SuiteOptions(workers=workers), executor.execute_action,
                          REQUEST_COMMANDS.__contains__)
    return ProfileResult(FUNCTIONAL, failures.descriptions(), {"steps": count, "failed": failures.failed})


def run_load(prepared: PreparedRun, python: Optional[str] = None, work_dir: Optional[str] = None) -> ProfileResult:
    """
    Run the converted steps with LoadDensity and judge its summary by the ``sla`` of the profile.

    :param python: interpreter with ``je_load_density`` installed (default: this one).
    :param work_dir: folder for the action file and the summary (default: a new temporary one, kept).
    """
    result = run_load_test(prepared.load_test, prepared.options.thresholds, python=python, work_dir=work_dir)
    return ProfileResult(prepared.profile, result.problems, result.summary)


def _check(prepared: PreparedRun) -> None:
    """
    Run the steps and raise when something failed.

    Each check starts like the first one: a variable an earlier run extracted would hide that this one could
    not, and the records of a monitor that runs for weeks must not pile up.
    """
    with isolated_run():
        result = run_functional(prepared)
    if not result.ok:
        raise APIAssertException("; ".join(result.problems))


def _synthetic_monitor() -> type:
    try:
        from je_web_runner.utils.synthetic_monitoring import SyntheticMonitor
    except ImportError as error:
        raise APITesterException(WEB_RUNNER_MISSING) from error
    return SyntheticMonitor


def monitor(prepared: PreparedRun, alert_sink: AlertSink, iterations: Optional[int] = None,
            sleep: Callable[[float], None] = time.sleep) -> Iterator[Dict[str, Any]]:
    """
    Repeat the functional check every ``interval_seconds`` and yield the result of each run.

    :param alert_sink: called with WebRunner's ``synthetic.transition`` payload when the state changes.
    :param iterations: how often to check; forever by default.
    :raises APITesterException: when ``je_web_runner`` is not installed, before the first check.
    """
    options = prepared.options
    watcher = _synthetic_monitor()(alert_sink=alert_sink)
    watcher.register(Path(prepared.path).name, lambda: _check(prepared),
                     failure_threshold=options.failure_threshold, recovery_threshold=options.recovery_threshold)
    for number in itertools.count(1):
        yield from (result.to_dict() for result in watcher.tick_once())
        if number == iterations:
            return
        sleep(options.interval_seconds)
