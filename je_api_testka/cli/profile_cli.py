"""
``apitestka profile``: run one script as a functional test, a load test or a monitor.

    apitestka profile check smoke.json                     # every profile the script declares, nothing is sent
    apitestka profile functional smoke.json --var base=http://localhost:8000
    apitestka profile load smoke.json --python /opt/ld/bin/python
    apitestka profile synthetic smoke.json --iterations 10

Exit status: 0 passed, 1 failed (for ``synthetic``: the state after the last check is red), 2 when the
script cannot run under the profile.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict

from je_api_testka.cli.cli_common import EXIT_FAILED, EXIT_OK, EXIT_USAGE, add_variable_options, load_variables
from je_api_testka.profiles import (
    FUNCTIONAL,
    LOAD,
    SYNTHETIC,
    ProfileResult,
    declared_profiles,
    monitor,
    prepare_run,
    run_functional,
    run_load,
)
from je_api_testka.utils.exception.exceptions import APIProfileException, APITesterException

_RED: str = "red"
_RESULT_EVENT: str = "synthetic.result"


def _tell(message: str) -> None:
    print(f"apitestka profile: {message}", file=sys.stderr)


def _guarded(args: argparse.Namespace) -> int:
    """Load the variables and run the chosen action; what cannot run is told on stderr."""
    try:
        load_variables(args)
        return args.run_profile(args)
    except APIProfileException as error:
        for problem in error.problems:
            _tell(problem)
    except (APITesterException, OSError, TypeError, ValueError) as error:
        _tell(str(error))
    return EXIT_USAGE


def _check(args: argparse.Namespace) -> int:
    status = EXIT_OK
    for profile in declared_profiles(args.path):
        try:
            prepare_run(args.path, profile)
            print(f"{profile}: ok")
        except APIProfileException as error:
            status = EXIT_USAGE
            for problem in error.problems:
                print(f"{profile}: {problem}")
    return status


def _report(result: ProfileResult, as_json: bool) -> int:
    if as_json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        for problem in result.problems:
            print(f"FAIL: {problem}")
        print(f"{result.profile}: {'passed' if result.ok else 'failed'}")
    return EXIT_OK if result.ok else EXIT_FAILED


def _functional(args: argparse.Namespace) -> int:
    return _report(run_functional(prepare_run(args.path, FUNCTIONAL)), args.json)


def _load(args: argparse.Namespace) -> int:
    return _report(run_load(prepare_run(args.path, LOAD), args.python, args.work_dir), args.json)


def _print_line(payload: Dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False), flush=True)


def _synthetic(args: argparse.Namespace) -> int:
    status = None
    try:
        for result in monitor(prepare_run(args.path, SYNTHETIC), _print_line, args.iterations):
            status = result["status"]
            _print_line({"event": _RESULT_EVENT, **result})
    except KeyboardInterrupt:
        _tell("stopped")
    return EXIT_FAILED if status == _RED else EXIT_OK


def _iterations(text: str) -> int:
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"expected a number of at least 1, got {text!r}")
    return int(text)


def configure_profile_parser(profile_parser: argparse.ArgumentParser) -> None:
    """Add ``check``, ``functional``, ``load`` and ``synthetic`` to the ``profile`` subcommand."""
    actions = profile_parser.add_subparsers(dest="profile_command", required=True)
    parsers = {}
    for name, run, text in (
        ("check", _check, "Check the script for every profile it declares, without sending a request"),
        (FUNCTIONAL, _functional, "Run the script once and check every response"),
        (LOAD, _load, "Run the script as a LoadDensity load test and judge it by its sla"),
        (SYNTHETIC, _synthetic, "Repeat the functional check and print a line when its state changes"),
    ):
        parser = parsers[name] = actions.add_parser(name, help=text)
        parser.add_argument("path", help="Action file, with execution_profiles")
        add_variable_options(parser)
        parser.set_defaults(func=_guarded, run_profile=run)
    for name in (FUNCTIONAL, LOAD):
        parsers[name].add_argument("--json", action="store_true", help="Print the result as JSON")
    parsers[LOAD].add_argument("--python", help="Interpreter with je_load_density installed (default: this one)")
    parsers[LOAD].add_argument("--work-dir",
                               help="Folder for the action file and the summary (default: a temporary one)")
    parsers[SYNTHETIC].add_argument("--iterations", type=_iterations, metavar="N",
                                    help="Stop after N checks (default: run until interrupted)")
