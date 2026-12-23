"""
Small Qt building blocks shared by the GUI pages.

* :func:`tr` looks a key up in the active language.
* :class:`Notice` tells on the page itself what worked or failed; :func:`log` keeps it in the log panel.
* :class:`FileField`, :func:`code_editor`, the buttons and :func:`form_group` keep the pages short and alike.
* :class:`BasePage` gives every page a title, a notice, a busy line and ``run_task``.
"""
from __future__ import annotations

from typing import Callable, Iterable, List, Optional, Sequence, Tuple

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent, QFontDatabase
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.gui.json_highlighter import JsonHighlighter
from je_api_testka.gui.language_wrapper.multi_language_wrapper import language_wrapper
from je_api_testka.gui.message_queue import api_testka_ui_queue
from je_api_testka.gui.tasks import TaskThread

JSON_FILTER: str = "JSON (*.json)"
SPEC_FILTER: str = "OpenAPI (*.json *.yaml *.yml)"
ANY_FILTER: str = "All files (*)"
OPEN_FILE: str = "open"
SAVE_FILE: str = "save"
DIRECTORY: str = "directory"

INFO: str = "info"
SUCCESS: str = "success"
ERROR: str = "error"
NoticeAction = Tuple[str, Callable[[], object]]
_BUSY_LINE_HEIGHT: int = 3


def tr(key: str) -> str:
    """Return the active language's text for ``key`` (the key itself when missing)."""
    return language_wrapper.language_word_dict.get(key, key)


def log(message: str) -> None:
    """Append ``message`` to the log panel."""
    api_testka_ui_queue.put(message)


def set_style_property(widget: QWidget, name: str, value: str) -> None:
    """Set a property the style sheet selects on, and apply it at once."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def page_title(text: str) -> QLabel:
    """Return a page heading label."""
    label = QLabel(text)
    label.setObjectName("pageTitle")
    return label


def muted_label(text: str) -> QLabel:
    """Return a secondary-text label that wraps."""
    label = QLabel(text)
    label.setProperty("role", "muted")
    label.setWordWrap(True)
    return label


def heading(text: str) -> QLabel:
    """Return the title of a part of a page."""
    label = QLabel(text)
    label.setProperty("role", "heading")
    return label


def plain_button(text: str, handler: Callable[[], object], tip: str = "") -> QPushButton:
    """Return a normal button wired to ``handler``."""
    button = QPushButton(text)
    button.clicked.connect(lambda _checked=False: handler())
    button.setToolTip(tip)
    return button


def primary_button(text: str, handler: Callable[[], object], tip: str = "") -> QPushButton:
    """Return the accent button of a page or group; there should be one."""
    button = plain_button(text, handler, tip)
    button.setProperty("role", "primary")
    return button


def quiet_button(text: str, handler: Callable[[], object], tip: str = "") -> QPushButton:
    """Return a button without a frame, for a minor action."""
    button = plain_button(text, handler, tip)
    button.setProperty("role", "quiet")
    return button


class _CodeEditor(QPlainTextEdit):
    """A monospaced text box that colours JSON and follows the theme."""

    def __init__(self, placeholder: str) -> None:
        super().__init__()
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.setPlaceholderText(placeholder)
        self.setTabChangesFocus(True)
        self._highlighter = JsonHighlighter(self.document(), self.palette())

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._highlighter.use_palette(self.palette())


def code_editor(placeholder: str = "") -> QPlainTextEdit:
    """Return an editable text box for JSON; Tab moves on to the next field."""
    return _CodeEditor(placeholder)


def monospace_view(placeholder: str = "") -> QPlainTextEdit:
    """Return a read-only text box for reports and responses."""
    view = _CodeEditor(placeholder)
    view.setReadOnly(True)
    return view


class _PathEdit(QLineEdit):
    """A path box that also takes a file dropped on it."""

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 - Qt's name
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 - Qt's name
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 - Qt's name
        files = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if files:
            self.setText(files[0])
            event.acceptProposedAction()
        else:
            super().dropEvent(event)


class FileField(QWidget):
    """A path box with a browse button (``open``, ``save`` or ``directory`` mode)."""

    def __init__(self, mode: str = OPEN_FILE, file_filter: str = JSON_FILTER, text: str = "",
                 parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._mode = mode
        self._filter = file_filter
        self.line_edit = _PathEdit(text)
        self.line_edit.setPlaceholderText(tr("drop_folder" if mode == DIRECTORY else "drop_file")
                                          if mode != SAVE_FILE else "")
        self.setFocusProxy(self.line_edit)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.line_edit, stretch=1)
        layout.addWidget(plain_button(tr("browse"), self._browse))

    def path(self) -> str:
        """Return the entered path, stripped."""
        return self.line_edit.text().strip()

    def set_path(self, path: str) -> None:
        """Show ``path``."""
        self.line_edit.setText(path)

    def _browse(self) -> None:
        if self._mode == DIRECTORY:
            chosen = QFileDialog.getExistingDirectory(self, tr("browse"), self.path())
        elif self._mode == SAVE_FILE:
            chosen, _selected = QFileDialog.getSaveFileName(self, tr("browse"), self.path(), self._filter)
        else:
            chosen, _selected = QFileDialog.getOpenFileName(self, tr("browse"), self.path(),
                                                            f"{self._filter};;{ANY_FILTER}")
        if chosen:
            self.line_edit.setText(chosen)


def button_row(buttons: Iterable[QWidget]) -> QHBoxLayout:
    """Return the buttons side by side, at the right."""
    row = QHBoxLayout()
    row.addStretch(1)
    for button in buttons:
        row.addWidget(button)
    return row


def form_group(title: str, rows: Sequence[Tuple[str, QWidget]], buttons: Iterable[QPushButton] = ()) -> QGroupBox:
    """Return a titled group with labelled rows and a right-aligned button row."""
    group = QGroupBox(title)
    form = QFormLayout(group)
    form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
    for label, widget in rows:
        form.addRow(label, widget)
        widget.setAccessibleName(label)
    button_list: List[QPushButton] = list(buttons)
    if button_list:
        form.addRow(button_row(button_list))
    return group


class Notice(QFrame):
    """A line at the top of a page that says what worked or failed, until the next one or until it is closed."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("notice")
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.label.setTextFormat(Qt.TextFormat.PlainText)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.action_button = quiet_button("", self._act)
        self._action: Callable[[], object] = self.hide
        close = quiet_button("\u00d7", self.hide, tr("dismiss"))
        close.setAccessibleName(tr("dismiss"))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 4, 4)
        layout.addWidget(self.label, stretch=1)
        layout.addWidget(self.action_button)
        layout.addWidget(close)
        self.hide()

    def show_message(self, text: str, level: str = INFO, action: Optional[NoticeAction] = None) -> None:
        """Show ``text``; ``action`` is ``(button text, handler)`` for the obvious next step."""
        self.label.setText(text)
        self.setAccessibleName(text)
        self.action_button.setVisible(action is not None)
        if action is not None:
            self.action_button.setText(action[0])
            self._action = action[1]
        set_style_property(self, "level", level)
        self.show()

    def _act(self) -> None:
        self._action()


class BasePage(QWidget):
    """
    A page with a title, a notice, a busy line and a body layout (``self.body``).

    ``primary`` is what Ctrl+Enter does on the page. A page that fills its height with a splitter passes
    ``scroll=False``; the others scroll when the window is small.
    """

    def __init__(self, title: str = "", description: str = "", parent: Optional[QWidget] = None, *,
                 scroll: bool = True) -> None:
        super().__init__(parent)
        self._tasks: List[TaskThread] = []
        self.primary: Optional[Callable[[], object]] = None
        self.notice = Notice()
        self.busy = QProgressBar()
        self.busy.setRange(0, 0)
        self.busy.setTextVisible(False)
        self.busy.setFixedHeight(_BUSY_LINE_HEIGHT)
        policy = self.busy.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.busy.setSizePolicy(policy)
        self.busy.hide()
        content = QWidget()
        self.body = QVBoxLayout(content)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(10)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 12, 20, 12)
        if title:
            outer.addWidget(page_title(title))
        if description:
            outer.addWidget(muted_label(description))
        outer.addWidget(self.busy)
        outer.addWidget(self.notice)
        outer.addWidget(self._scrolled(content) if scroll else content, stretch=1)

    @staticmethod
    def _scrolled(content: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setWidget(content)
        return area

    def notify(self, text: str, level: str = SUCCESS, action: Optional[NoticeAction] = None) -> None:
        """Say ``text`` on the page and in the log."""
        self.notice.show_message(text, level, action)
        log(f"{tr('error')}: {text}" if level == ERROR else text)

    def fail(self, error: object) -> None:
        """Show an error."""
        self.notify(str(error), ERROR)

    def filled(self, *fields: Tuple[str, str]) -> bool:
        """True when every ``(label, value)`` has a value; otherwise say which are missing."""
        missing = [label for label, value in fields if not value]
        if missing:
            self.notify(tr("fill_in").format(names=", ".join(missing)), ERROR)
        return not missing

    def run_task(self, function: Callable[[], object], on_success: Callable[[object], None],
                 on_failure: Optional[Callable[[str], None]] = None,
                 button: Optional[QPushButton] = None) -> TaskThread:
        """Run ``function`` in the background, with ``button`` disabled meanwhile, and call back on the UI thread."""
        task = TaskThread(function, self)
        task.succeeded.connect(on_success)
        task.failed.connect(on_failure or self.fail)
        task.finished.connect(lambda: self._task_done(task, button))
        self._tasks.append(task)
        self.notice.hide()
        self.busy.show()
        if button is not None:
            button.setEnabled(False)
        task.start()
        return task

    def _task_done(self, task: TaskThread, button: Optional[QPushButton]) -> None:
        self._tasks.remove(task)
        self.busy.setVisible(bool(self._tasks))
        if button is not None:
            button.setEnabled(True)
