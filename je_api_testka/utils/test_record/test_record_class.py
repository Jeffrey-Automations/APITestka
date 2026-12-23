from contextlib import contextmanager
from contextvars import ContextVar
from threading import RLock
from typing import Iterator, List, Optional

from je_api_testka.utils.logging.loggin_instance import apitestka_logger

#: Set on an exception whose failure is already in the test record, so a run does not count it twice.
RECORDED_ATTRIBUTE: str = "apitestka_recorded"
# Failures of the step that is running, while something (a retry) still decides whether they count.
_held_failures: ContextVar[Optional[List[list]]] = ContextVar("apitestka_held_failures", default=None)


class TestRecord:
    """
    測試紀錄資料類別，用來保存成功與失敗的測試結果
    Data class to record success and failure test results
    """

    def __init__(self):
        """
        初始化測試紀錄
        Initialize test record
        """
        # Lock protects list reassignment in clean_record against concurrent readers;
        # append is GIL-atomic but clean_record swaps the list reference.
        self._lock = RLock()
        # 成功測試紀錄清單 / List to store successful test records
        self.test_record_list: list = []
        # 失敗測試紀錄清單 / List to store failed test records
        self.error_record_list: list = []

    def add_failure(self, record: list) -> None:
        """
        新增一筆失敗紀錄；在 hold_failures 區塊內先暫存
        Add a ``[request, error]`` failure; inside :func:`hold_failures` it is held back instead
        """
        held = _held_failures.get()
        if held is not None:
            held.append(record)
            return
        with self._lock:
            self.error_record_list.append(record)

    def clean_record(self) -> None:
        """
        清除所有測試紀錄
        Clean all test records
        """
        apitestka_logger.info("TestRecord clean_record")
        with self._lock:
            self.test_record_list = []
            self.error_record_list = []


@contextmanager
def hold_failures() -> Iterator[List[list]]:
    """
    Collect the failures recorded in this context instead of adding them to the test record.

    The caller decides what to do with the yielded list: a retried step drops the failures of
    the attempts it repeats and adds only the last ones. Other threads are not affected.
    """
    held: List[list] = []
    token = _held_failures.set(held)
    try:
        yield held
    finally:
        _held_failures.reset(token)


# 建立全域測試紀錄實例，供其他模組使用
# Create global test record instance for use across modules
test_record_instance = TestRecord()
