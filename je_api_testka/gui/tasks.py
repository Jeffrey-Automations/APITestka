"""Run work in the background and hand the result to the UI thread."""
from __future__ import annotations

import threading
import traceback
from typing import Callable, Optional

import shiboken6
from PySide6.QtCore import QObject, Signal, SignalInstance
from PySide6.QtWidgets import QWidget

from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import scrub


class TaskThread(QObject):
    """
    Run ``function`` on a daemon worker thread; ``succeeded`` carries its result, ``failed`` the error
    text, and ``finished`` follows either. The signals are delivered on the UI thread.

    The worker is a daemon ``threading.Thread``, not a ``QThread``: a language switch rebuilds the pages and
    closing the window destroys them while a task may still run, and destroying a running ``QThread`` aborts the
    process. When the owning page is gone, the results are dropped.
    """

    succeeded = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, function: Callable[[], object], parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._function = function
        self._worker = threading.Thread(target=self._run, name="apitestka-gui-task", daemon=True)

    def start(self) -> None:
        """Start the worker."""
        self._worker.start()

    def wait(self, timeout_ms: int) -> bool:
        """Block up to ``timeout_ms`` for the worker; True when it has finished."""
        self._worker.join(timeout_ms / 1000)
        return not self._worker.is_alive()

    def _run(self) -> None:
        # A worker must never die silently: every error is logged and handed back to the page.
        try:
            result = self._function()
        except APITesterException as error:  # what the page can expect; the message says it all
            self._emit(self.failed, str(error) or repr(error))
        except Exception as error:  # noqa: BLE001 - reported to the UI and the log below
            apitestka_logger.error(f"GUI task failed: {scrub(repr(error))}\n{scrub(traceback.format_exc())}")
            self._emit(self.failed, str(error) or repr(error))
        else:
            self._emit(self.succeeded, result)
        self._emit(self.finished)

    def _emit(self, signal: SignalInstance, *args: object) -> None:
        if not shiboken6.isValid(self):
            return
        try:
            signal.emit(*args)
        except RuntimeError:
            # The page, and this object with it, was deleted between the check and the emit.
            apitestka_logger.info("GUI task finished after its page was closed; result dropped")
