"""Offscreen tests of the shared building blocks: notice, page, file field and background tasks."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from .qt import QtWidgets  # isort: skip

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent  # noqa: E402

from je_api_testka.gui import tasks  # noqa: E402
from je_api_testka.gui.message_queue import api_testka_ui_queue  # noqa: E402
from je_api_testka.gui.widgets import BasePage, FileField, code_editor, plain_button  # noqa: E402
from je_api_testka.utils.exception.exceptions import APITesterException  # noqa: E402

pytestmark = pytest.mark.usefixtures("qapp")


@pytest.fixture
def page(qapp):
    created = BasePage("Title", "What it does")
    yield created
    created.deleteLater()
    qapp.processEvents()


def test_a_notice_says_it_on_the_page_and_in_the_log(page):
    while not api_testka_ui_queue.empty():
        api_testka_ui_queue.get_nowait()
    clicked = []
    page.notify("Wrote it", action=("Open", lambda: clicked.append(1)))
    assert not page.notice.isHidden()
    assert page.notice.property("level") == "success"
    page.notice.action_button.click()
    assert clicked == [1]
    page.fail("Broken")
    assert page.notice.label.text() == "Broken"
    assert page.notice.property("level") == "error"
    assert page.notice.action_button.isHidden()
    assert [api_testka_ui_queue.get_nowait() for _ in range(2)] == ["Wrote it", "Error: Broken"]


def test_missing_fields_are_named_together(page):
    assert page.filled(("Host", "x"))
    assert not page.filled(("Host", ""), ("Port", "1"), ("Path", ""))
    assert "Host, Path" in page.notice.label.text()


def test_a_task_disables_its_button_and_shows_that_it_works(page, settle):
    release, results = threading.Event(), []
    button = plain_button("Go", lambda: None)
    page.run_task(lambda: release.wait(20), results.append, button=button)
    assert not button.isEnabled()
    assert not page.busy.isHidden()
    release.set()
    settle(page)
    assert results == [True]
    assert button.isEnabled()
    assert page.busy.isHidden()


@pytest.mark.parametrize(("error", "traceback_logged"), [(APITesterException("expected"), False),
                                                         (RuntimeError("a bug"), True)])
def test_a_failed_task_is_shown_and_only_a_bug_gets_a_traceback(page, settle, monkeypatch, error, traceback_logged):
    logged = []
    monkeypatch.setattr(tasks.apitestka_logger, "error", logged.append)

    def _fail():
        raise error

    page.run_task(_fail, print)
    settle(page)
    assert str(error) in page.notice.label.text()
    assert bool(logged) == traceback_logged


def test_a_file_can_be_dropped_on_a_path_field(tmp_path):
    field = FileField()
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(tmp_path / "a.json"))])
    copy, button, keys = Qt.DropAction.CopyAction, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
    enter = QDragEnterEvent(QPoint(1, 1), copy, data, button, keys)
    field.line_edit.dragEnterEvent(enter)
    move = QDragMoveEvent(QPoint(2, 2), copy, data, button, keys)
    field.line_edit.dragMoveEvent(move)
    assert enter.isAccepted()
    assert move.isAccepted()
    field.line_edit.dropEvent(QDropEvent(QPointF(2, 2), copy, data, button, keys))
    assert Path(field.path()) == tmp_path / "a.json"


def test_json_is_coloured_and_tab_leaves_the_editor(qapp):
    editor = code_editor()
    editor.setPlainText('{"name": "{{user}}", "n": 1}')
    qapp.processEvents()
    formats = editor.document().firstBlock().layout().formats()
    assert len({piece.format.foreground().color().name() for piece in formats}) >= 4
    assert editor.tabChangesFocus()


_PAGE_DELETED_WHILE_TASK_RUNS = """
import threading
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication
from je_api_testka.gui.widgets import BasePage

app = QApplication([])
page = BasePage("t")
release = threading.Event()
task = page.run_task(release.wait, print)
page.deleteLater()
app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
release.set()
task._worker.join(5)
app.processEvents()
page = BasePage("t")
page.run_task(threading.Event().wait, print)
print("survived")
"""


def test_deleting_a_page_with_a_running_task_does_not_abort(tmp_path):
    """A language switch deletes the pages and closing the window ends the process mid-task; with a QThread
    worker both aborted the process."""
    repository = Path(__file__).resolve().parents[2]
    environment = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(repository)}
    completed = subprocess.run([sys.executable, "-c", _PAGE_DELETED_WHILE_TASK_RUNS], cwd=tmp_path,
                               env=environment, capture_output=True, text=True, timeout=60, check=False)
    assert completed.returncode == 0, completed.stderr[-2000:]
    assert "survived" in completed.stdout


def test_a_dialogless_page_scrolls_when_it_is_small(page):
    assert page.findChild(QtWidgets.QScrollArea) is not None
    assert BasePage("t", scroll=False).findChild(QtWidgets.QScrollArea) is None
