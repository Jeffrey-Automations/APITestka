"""``apitestka validate``: find the mistakes in action files without running them."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

from je_api_testka.cli.cli_common import EXIT_FAILED, EXIT_OK, EXIT_USAGE
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.file_process.get_dir_file_list import get_dir_files_as_list
from je_api_testka.validation.action_checker import ERROR, ActionChecker, ActionProblem, profile_variables
from je_api_testka.validation.action_schema import action_file_schema


def _check_file(checker: ActionChecker, file: str) -> List[ActionProblem]:
    try:
        return checker.check(json.loads(Path(file).read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        return [ActionProblem("file", f"cannot be read as JSON: {error}")]


def _write_schema(output: str | None) -> int:
    text = json.dumps(action_file_schema(), indent=2, ensure_ascii=False)
    if output:
        Path(output).write_text(text, encoding="utf-8")
    else:
        print(text)
    return EXIT_OK


def _tell(message: str) -> int:
    print(f"apitestka validate: {message}", file=sys.stderr)
    return EXIT_USAGE


def _show(found: Dict[str, List[ActionProblem]], as_json: bool) -> None:
    if as_json:
        print(json.dumps([{"file": file, "where": problem.where, "level": problem.level, "message": problem.message}
                          for file, problems in found.items() for problem in problems], indent=2, ensure_ascii=False))
        return
    for file, problems in found.items():
        for problem in problems:
            print(f"{file}: {problem}")
    levels = [problem.level for problems in found.values() for problem in problems]
    errors = levels.count(ERROR)
    print(f"{len(found)} file(s) checked, {errors} error(s), {len(levels) - errors} warning(s)")


def cmd_validate(args: argparse.Namespace) -> int:
    """Return 0 when no file has an error, 1 when one has, and 2 when there was nothing to check."""
    if args.schema:
        return _write_schema(args.output)
    if not args.paths:
        return _tell("give an action file or a directory, or --schema")
    missing = [path for path in args.paths if not Path(path).exists()]
    if missing:
        return _tell(f"path not found: {', '.join(missing)}")
    try:
        variables = [name for profile in args.env for name in profile_variables(profile)]
    except APITesterException as error:
        return _tell(str(error))
    checker = ActionChecker([*variables, *(text.partition("=")[0].strip() for text in args.var)])
    files = [file for path in args.paths
             for file in (get_dir_files_as_list(path) if Path(path).is_dir() else [path])]
    found = {file: _check_file(checker, file) for file in files}
    _show(found, args.json)
    failing = (problem for problems in found.values() for problem in problems if args.strict or problem.level == ERROR)
    return EXIT_FAILED if any(failing) else EXIT_OK


def configure_validate_parser(parser: argparse.ArgumentParser) -> None:
    """Add the arguments of ``apitestka validate``."""
    parser.add_argument("paths", nargs="*", metavar="path", help="JSON file or directory of JSON files, in run order")
    parser.add_argument("--env", action="append", default=[], metavar="FILE",
                        help="Environment profile the run will load; its variables count as set; repeatable")
    parser.add_argument("--var", action="append", default=[], metavar="NAME[=VALUE]",
                        help="A variable the run will be given; repeatable")
    parser.add_argument("--strict", action="store_true", help="Fail on warnings too")
    parser.add_argument("--json", action="store_true", help="Print the problems as JSON")
    parser.add_argument("--schema", action="store_true", help="Print a JSON Schema of action files for your editor")
    parser.add_argument("-o", "--output", metavar="FILE", help="With --schema: write it to this file")
    parser.set_defaults(func=cmd_validate)
