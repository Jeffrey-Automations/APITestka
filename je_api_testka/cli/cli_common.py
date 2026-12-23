"""Helpers shared by the ``apitestka`` subcommands."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Tuple

from je_api_testka.data.env_profile import load_env_profile
from je_api_testka.data.variable_store import variable_store
from je_api_testka.runner.action_run import run_actions
from je_api_testka.runner.suite import SuiteOptions
from je_api_testka.utils.executor.action_executor import execute_action, execute_files, executor, teardown_actions
from je_api_testka.utils.file_process.get_dir_file_list import get_dir_files_as_list
from je_api_testka.utils.json.json_file.json_file import read_action_json
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

EXIT_OK: int = 0
EXIT_FAILED: int = 1
EXIT_USAGE: int = 2


def run_action_file(file: str, options: SuiteOptions | None = None) -> int:
    """:func:`run_action_document` for a file."""
    return run_action_document(read_action_json(file), options)


def run_action_document(document: Any, options: SuiteOptions | None = None) -> int:
    """
    Run the actions ``options`` select from the content of an action file and return how many that were.

    Its ``teardown`` actions run last, whatever happened, unless nothing was selected.
    """
    return run_actions(executor.settings.rules.extract(document), teardown_actions(document),
                       options or SuiteOptions())


def name_and_value(text: str) -> Tuple[str, str]:
    """Split ``NAME=VALUE``; the ``type`` of an option that takes one."""
    name, separator, value = text.partition("=")
    if not separator or not name.strip():
        raise argparse.ArgumentTypeError(f"expected NAME=VALUE, got {text!r}")
    return name.strip(), value


def add_variable_options(parser: argparse.ArgumentParser) -> None:
    """Add ``--env`` and ``--var``, which :func:`load_variables` reads."""
    parser.add_argument("--env", action="append", default=[], metavar="FILE",
                        help="Environment profile (JSON object of variables) to load first; repeatable")
    parser.add_argument("--var", action="append", default=[], type=name_and_value, metavar="NAME=VALUE",
                        help="Set one variable, over the profiles; repeatable")


def load_variables(args: argparse.Namespace) -> None:
    """Set the variables of the ``--env`` files, then those of ``--var``."""
    for profile in args.env:
        load_env_profile(profile)
    for name, value in args.var:
        variable_store.set(name, value)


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
