"""
Collect ``*.apitestka.json`` action files as pytest tests, one test per file.

A test starts with an empty test record and with the variables of the profiles in ``--apitestka-env`` and the
``apitestka_env`` ini option. Afterwards the record is cleared and the variables are as they were, so files do
not depend on each other. It fails with one line per failed action or request.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Tuple

import pytest

from je_api_testka.cli.cli_common import FailureCount, run_action_file
from je_api_testka.data.env_profile import load_env_profile
from je_api_testka.data.variable_store import variable_store
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.test_record.test_record_class import test_record_instance

ACTION_FILE_SUFFIX: str = ".apitestka.json"
ENV_OPTION: str = "--apitestka-env"
ENV_INI: str = "apitestka_env"


class ActionFileFailed(Exception):
    """What went wrong in one action file, one line each."""


class ActionFile(pytest.File):
    """An action file; it holds one test."""

    def collect(self) -> Iterable[pytest.Item]:
        """Yield the test that runs the whole file."""
        yield ActionItem.from_parent(self, name=self.path.name.removesuffix(ACTION_FILE_SUFFIX))


class ActionItem(pytest.Item):
    """Runs one action file."""

    def _profiles(self) -> List[str]:
        return [*map(str, self.config.getini(ENV_INI)), *self.config.getoption(ENV_OPTION)]

    def runtest(self) -> None:
        """Run the file; raise ``ActionFileFailed`` when an action or a request in it failed."""
        before = variable_store.snapshot()
        test_record_instance.clean_record()
        try:
            for profile in self._profiles():
                load_env_profile(profile)
            with FailureCount() as failures:
                count = run_action_file(str(self.path))
            if failures.failed:
                raise ActionFileFailed("\n".join(failures.descriptions()))
            if not count:
                raise ActionFileFailed("the file has no actions")
        finally:
            test_record_instance.clean_record()
            variable_store.clear()
            for name, value in before.items():
                variable_store.set(name, value)

    def repr_failure(self, excinfo: pytest.ExceptionInfo[BaseException], style: Optional[str] = None) -> object:
        """Show what failed in the file rather than a traceback through this plugin."""
        if excinfo.errisinstance((ActionFileFailed, APITesterException, OSError)):
            return str(excinfo.value)
        return super().repr_failure(excinfo, style)

    def reportinfo(self) -> Tuple[Path, Optional[int], str]:
        """Name the file in failure headers."""
        return self.path, None, f"action file {self.path.name}"


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add ``--apitestka-env`` and the ``apitestka_env`` ini option."""
    text = "environment profile (JSON object of variables) for *.apitestka.json files"
    parser.getgroup("apitestka").addoption(ENV_OPTION, action="append", default=[], metavar="FILE", help=text)
    parser.addini(ENV_INI, text, type="paths", default=[])


def pytest_collect_file(file_path: Path, parent: pytest.Collector) -> Optional[Iterator[pytest.Collector]]:
    """Collect files whose name ends in ``.apitestka.json``."""
    if file_path.name.endswith(ACTION_FILE_SUFFIX):
        return ActionFile.from_parent(parent, path=file_path)
    return None
