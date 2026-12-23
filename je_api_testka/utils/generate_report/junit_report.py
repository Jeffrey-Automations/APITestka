"""
JUnit XML report generator for CI integration (GitHub Actions, Jenkins, etc).
"""
from __future__ import annotations

from pathlib import Path

# Element/SubElement/ElementTree are write-only in this module - no parsing of
# untrusted XML happens, so the defusedxml replacement does not apply here.
# nosemgrep: python.lang.security.use-defused-xml.use-defused-xml
from xml.etree.ElementTree import Element, ElementTree, SubElement  # noqa: S405

from je_api_testka.utils.generate_report.report_path import report_path
from je_api_testka.utils.generate_report.report_records import UNKNOWN, failure_records, success_records
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

DEFAULT_JUNIT_FILENAME: str = "apitestka_junit.xml"
DEFAULT_TEST_SUITE_NAME: str = "APITestka"


def _case_name(target: str, fallback: str) -> str:
    return fallback if target == UNKNOWN else target


def generate_junit_report(file_name: str = DEFAULT_JUNIT_FILENAME,
                          suite_name: str = DEFAULT_TEST_SUITE_NAME) -> Path:
    """Write the global test record into a JUnit XML file and return its path."""
    apitestka_logger.info(
        f"junit_report.py generate_junit_report file_name: {file_name} suite_name: {suite_name}"
    )
    successes, failures = success_records(), failure_records()
    total = len(successes) + len(failures)

    suite = Element(
        "testsuite",
        attrib={
            "name": suite_name,
            "tests": str(total),
            "failures": str(len(failures)),
            "errors": "0",
        },
    )
    for index, record in enumerate(successes, start=1):
        case = SubElement(
            suite,
            "testcase",
            attrib={
                "classname": suite_name,
                "name": _case_name(record["request_url"], f"success_{index}"),
                "time": str(record.get("request_time_sec") or 0),
            },
        )
        SubElement(case, "system-out").text = str(record.get("status_code"))
    for index, (meta, message) in enumerate(failures, start=1):
        case = SubElement(
            suite,
            "testcase",
            attrib={
                "classname": suite_name,
                "name": _case_name(meta["test_url"], f"failure_{index}"),
                "time": "0",
            },
        )
        SubElement(case, "failure", attrib={"message": message}).text = str(meta)

    output = Path(report_path(file_name))
    ElementTree(suite).write(output, encoding="utf-8", xml_declaration=True)
    return output
