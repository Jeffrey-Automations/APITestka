"""Run something without leaving variables or test records behind."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from je_api_testka.data.variable_store import variable_store
from je_api_testka.utils.test_record.test_record_class import test_record_instance


@contextmanager
def isolated_run() -> Iterator[None]:
    """Start with an empty test record; afterwards clear it and set the variables back to what they were."""
    before = variable_store.snapshot()
    test_record_instance.clean_record()
    try:
        yield
    finally:
        test_record_instance.clean_record()
        variable_store.clear()
        for name, value in before.items():
            variable_store.set(name, value)
