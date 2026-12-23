"""Qt-free model behind the GUI's run page: read action files, check them and run them with options."""
from __future__ import annotations

import json
from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

from je_api_testka.cli.cli_common import run_action_document
from je_api_testka.connection.cassette_session import AUTO, cassette_in_use
from je_api_testka.data.variable_store import variable_store
from je_api_testka.runner.failure_count import FailureCount
from je_api_testka.runner.suite import SuiteOptions
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.file_process.get_dir_file_list import get_dir_files_as_list
from je_api_testka.utils.generate_report.report_records import success_records
from je_api_testka.utils.json.json_file.json_file import read_action_json
from je_api_testka.utils.test_record.test_record_class import test_record_instance
from je_api_testka.validation import ActionChecker, ActionProblem

NamedDocument = Tuple[str, Any]


@dataclass(frozen=True)
class RunOptions:
    """What ``apitestka run`` offers and the page has a place for."""

    suite: SuiteOptions = SuiteOptions()
    cassette: str = ""
    cassette_mode: str = AUTO


@dataclass
class RunOutcome:
    """How many actions ran, the successful requests (credentials masked) and one line per failure."""

    actions: int = 0
    passed: List[Dict[str, Any]] = field(default_factory=list)
    failures: List[str] = field(default_factory=list)


def read_text(text: str) -> List[NamedDocument]:
    """
    Read the content of the editor.

    :raises APITesterException: with the line and column when it is not JSON.
    """
    try:
        return [("", json.loads(text))]
    except json.JSONDecodeError as error:
        raise APITesterException(f"not valid JSON: {error.msg} (line {error.lineno}, column {error.colno})") from error


def read_path(path: str) -> List[NamedDocument]:
    """
    Read an action file, or every JSON file in a folder in the order they run.

    :raises APITesterException: when there is nothing to read.
    """
    target = Path(path)
    if not target.exists():
        raise APITesterException(f"path not found: {path}")
    files = get_dir_files_as_list(path) if target.is_dir() else [path]
    if not files:
        raise APITesterException(f"no JSON files in {path}")
    return [(Path(file).name, read_action_json(file)) for file in files]


def check_documents(documents: List[NamedDocument]) -> List[Tuple[str, ActionProblem]]:
    """Return ``(file, problem)`` for every mistake; the current variables count as set."""
    checker = ActionChecker(variable_store.snapshot())
    return [(name, problem) for name, document in documents for problem in checker.check(document)]


def run_documents(documents: List[NamedDocument], options: RunOptions = RunOptions()) -> RunOutcome:
    """
    Run the documents one after the other and collect what passed and failed.

    :raises APITesterException: when the options select no action.
    """
    before = len(test_record_instance.test_record_list)
    cassette = cassette_in_use(options.cassette, options.cassette_mode) if options.cassette else nullcontext()
    with cassette, FailureCount() as failures:
        count = sum(run_action_document(document, options.suite) for _name, document in documents)
    if not count:
        raise APITesterException("no action has one of these tags")
    # An action can clear the record, so there may be fewer entries than before.
    passed = success_records()[min(before, len(test_record_instance.test_record_list)):]
    return RunOutcome(count, passed, failures.descriptions())
