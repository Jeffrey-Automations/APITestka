"""
Run a list of actions once per row of a data set.

``AT_for_each_row`` is the action form::

    ["AT_for_each_row", {"data_file": "users.csv", "actions": [
        ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.invalid/users/{{id}}"}]
    ]}]

The columns of a row are variables while its actions run and are gone afterwards. Rows run one after the
other; a failing row does not stop the next one.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from je_api_testka.data.iter_data_rows import iter_csv_rows, iter_json_rows
from je_api_testka.data.variable_store import variable_store
from je_api_testka.utils.exception.exceptions import APITesterExecuteException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

CSV_SUFFIXES = (".csv", ".tsv")
_TAB: str = "\t"


def read_rows(data_file: str, delimiter: Optional[str] = None) -> List[dict]:
    """Read every row of a CSV, TSV or JSON file; the suffix says which."""
    suffix = Path(data_file).suffix.lower()
    if suffix in CSV_SUFFIXES:
        return list(iter_csv_rows(data_file, delimiter=delimiter or (_TAB if suffix == ".tsv" else ",")))
    if suffix == ".json":
        return list(iter_json_rows(data_file))
    raise APITesterExecuteException(f"data_file must be a .csv, .tsv or .json file, not {data_file}")


def _checked(rows: Any) -> List[dict]:
    if not isinstance(rows, list) or not rows:
        raise APITesterExecuteException("there are no rows to run the actions for")
    for number, row in enumerate(rows, start=1):
        # csv.DictReader files the cells beyond the last header under the key None.
        if not isinstance(row, dict) or None in row:
            raise APITesterExecuteException(f"row {number} does not match the columns")
    return rows


def run_for_each_row(actions: List[list], data_file: Optional[str] = None, rows: Optional[List[dict]] = None,
                     delimiter: Optional[str] = None,
                     runner: Optional[Callable[[list], Any]] = None) -> List[Dict[str, Any]]:
    """
    Run ``actions`` for every row of ``data_file`` or of ``rows`` and return the records of each row.

    :param runner: runs an action list; the executor's ``execute_action`` by default.
    :raises APITesterExecuteException: unless exactly one source is given and it holds at least one row.
    """
    if (data_file is None) == (rows is None):
        raise APITesterExecuteException("give either data_file or rows")
    if runner is None:
        # The executor imports this package, so the import has to wait.
        from je_api_testka.utils.executor.action_executor import executor
        runner = executor.execute_action
    data = _checked(read_rows(data_file, delimiter) if data_file is not None else rows)
    apitestka_logger.info(f"data_driven run_for_each_row rows: {len(data)} actions: {len(actions)}")
    results = []
    for number, row in enumerate(data, start=1):
        with variable_store.scope(row):
            results.append({"row": number, "records": runner(actions)})
    return results
