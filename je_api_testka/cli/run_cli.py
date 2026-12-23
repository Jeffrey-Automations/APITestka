"""``apitestka run``: execute action files, with variables, a selection of actions, workers and reports."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from je_api_testka.cli.cli_common import EXIT_FAILED, EXIT_OK, EXIT_USAGE, FailureCount, run_action_file
from je_api_testka.connection.cassette_session import AUTO, CASSETTE_MODES, stop_cassette, use_cassette
from je_api_testka.connection.dns_override import clear_dns_override, set_dns_override
from je_api_testka.data.env_profile import load_env_profile
from je_api_testka.data.variable_store import variable_store
from je_api_testka.runner.suite import SuiteOptions
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.executor.action_executor import executor
from je_api_testka.utils.file_process.get_dir_file_list import get_dir_files_as_list
from je_api_testka.utils.generate_report.allure_report import generate_allure_report
from je_api_testka.utils.generate_report.html_report_generate import generate_html_report
from je_api_testka.utils.generate_report.json_report import generate_json_report
from je_api_testka.utils.generate_report.junit_report import generate_junit_report
from je_api_testka.utils.generate_report.markdown_report import generate_markdown_report
from je_api_testka.utils.generate_report.report_records import set_report_masking
from je_api_testka.utils.generate_report.xml_report import generate_xml_report
from je_api_testka.utils.logging.loggin_instance import apitestka_logger


def _without_suffix(generate: Callable[[str], object], suffix: str) -> Callable[[str], object]:
    """These generators add ``suffix`` themselves, so ``report.html`` and ``report`` name the same file."""
    return lambda path: generate(path.removesuffix(suffix))


REPORTS: Dict[str, Callable[[str], object]] = {
    "html": _without_suffix(generate_html_report, ".html"),
    "json": _without_suffix(generate_json_report, ".json"),
    "xml": _without_suffix(generate_xml_report, ".xml"),
    "junit": generate_junit_report,
    "markdown": generate_markdown_report,
    "allure": generate_allure_report,
}


def _variable(text: str) -> Tuple[str, str]:
    name, separator, value = text.partition("=")
    if not separator or not name.strip():
        raise argparse.ArgumentTypeError(f"expected NAME=VALUE, got {text!r}")
    return name.strip(), value


def _host(text: str) -> Tuple[str, str]:
    name, value = _variable(text)
    if not value.strip():
        raise argparse.ArgumentTypeError(f"expected HOST=ADDRESS, got {text!r}")
    return name, value.strip()


def _report(text: str) -> Tuple[str, str]:
    kind, separator, path = text.partition(":")
    if kind not in REPORTS or not separator or not path:
        raise argparse.ArgumentTypeError(f"expected FORMAT:PATH with FORMAT one of {', '.join(REPORTS)}, got {text!r}")
    return kind, path


def _workers(text: str) -> int:
    if not text.isdigit() or int(text) < 1:
        raise argparse.ArgumentTypeError(f"expected a number of at least 1, got {text!r}")
    return int(text)


def _action_files(target: Path) -> List[str]:
    return get_dir_files_as_list(str(target)) if target.is_dir() else [str(target)]


def _run_files(files: List[str], options: SuiteOptions) -> int:
    """Run every file and return how many actions were selected."""
    return sum(run_action_file(file, options) for file in files)


class _PreparationError(Exception):
    """An option of the run names something that cannot be used."""


def _prepare(args: argparse.Namespace) -> None:
    try:
        _apply_options(args)
    except (APITesterException, OSError, TypeError, ValueError) as error:
        raise _PreparationError(str(error)) from error


def _apply_options(args: argparse.Namespace) -> None:
    executor.allow_packages(*args.allow_package)
    if args.show_secrets:
        set_report_masking(False)
    for profile in args.env:
        load_env_profile(profile)
    for name, value in args.var:
        variable_store.set(name, value)
    if args.dns:
        set_dns_override(dict(args.dns))
    if args.cassette:
        use_cassette(args.cassette, args.cassette_mode)


def _tidy_up(args: argparse.Namespace) -> None:
    if args.show_secrets:
        set_report_masking(True)
    if args.dns:
        clear_dns_override()
    if args.cassette:
        stop_cassette()


def _write_reports(reports: List[Tuple[str, str]]) -> int:
    status = EXIT_OK
    for kind, path in reports:
        try:
            REPORTS[kind](path)
        except (APITesterException, OSError) as error:
            _tell(f"the {kind} report {path} was not written: {error}")
            status = EXIT_FAILED
    return status


def _tell(message: str) -> None:
    """stdout stays free for what the actions print; what went wrong is for the person or the CI log."""
    print(f"apitestka run: {message}", file=sys.stderr)


def cmd_run(args: argparse.Namespace) -> int:
    """Return 0 when everything passed, 1 when something failed and 2 when there was nothing to run."""
    target = Path(args.path)
    if not target.exists():
        apitestka_logger.error(f"cli run: path not found: {target}")
        _tell(f"path not found: {target}")
        return EXIT_USAGE
    try:
        _prepare(args)
        return _run_and_report(args, target)
    except _PreparationError as error:
        _tell(str(error))
        return EXIT_USAGE
    finally:
        _tidy_up(args)


def _run_and_report(args: argparse.Namespace, target: Path) -> int:
    options = SuiteOptions(tuple(args.tag), args.include_untagged, args.parallel)
    with FailureCount() as failures:
        count = _run_files(_action_files(target), options)
    if args.tag and not count:
        _tell(f"no action has a tag of {', '.join(args.tag)}")
        return EXIT_USAGE
    for line in failures.descriptions():
        _tell(f"FAILED {line}")
    status = _write_reports(args.report)
    if failures.failed:
        apitestka_logger.error(f"cli run: {failures.failed} action(s) failed")
        return EXIT_FAILED
    return status


def configure_run_parser(parser: argparse.ArgumentParser) -> None:
    """Add the arguments of ``apitestka run``."""
    parser.add_argument("path", help="JSON file or directory of JSON files")
    parser.add_argument("--env", action="append", default=[], metavar="FILE",
                        help="Environment profile (JSON object of variables) to load first; repeatable")
    parser.add_argument("--var", action="append", default=[], type=_variable, metavar="NAME=VALUE",
                        help="Set one variable, over the profiles; repeatable")
    parser.add_argument("--tag", action="append", default=[], metavar="TAG",
                        help="Run only actions with this tag, and what they depend on; repeatable")
    parser.add_argument("--include-untagged", action="store_true", help="With --tag, also run untagged actions")
    parser.add_argument("--parallel", type=_workers, default=1, metavar="N",
                        help="Send up to N independent requests at the same time")
    parser.add_argument("--report", action="append", default=[], type=_report, metavar="FORMAT:PATH",
                        help=f"Write a report after the run ({', '.join(REPORTS)}); repeatable")
    parser.add_argument("--show-secrets", action="store_true",
                        help="Do not mask passwords, tokens and cookies in the reports")
    parser.add_argument("--cassette", metavar="FILE",
                        help="Answer HTTP requests from this recording, and record what it does not hold")
    parser.add_argument("--cassette-mode", choices=CASSETTE_MODES, default=AUTO,
                        help="replay: never use the network; record: send everything again (default: auto)")
    parser.add_argument("--dns", action="append", default=[], type=_host, metavar="HOST=ADDRESS",
                        help="Connect to this address for the host; repeatable")
    parser.add_argument("--allow-package", action="append", default=[], metavar="NAME",
                        help="Let AT_add_package_to_executor load this package; repeatable")
    parser.set_defaults(func=cmd_run)
