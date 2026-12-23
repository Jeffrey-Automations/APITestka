"""The answer of a request: status, time, size, body, headers and the result of every check."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QTabWidget, QVBoxLayout, QWidget

from je_api_testka.gui.request_model import RequestOutcome, ResponseView, describe_response
from je_api_testka.gui.tables import ResultTable, outcome_colour
from je_api_testka.gui.widgets import log, monospace_view, muted_label, quiet_button, set_style_property, tr

_FIND_WIDTH: int = 240


class ResponsePanel(QWidget):
    """Shows one :class:`RequestOutcome`, or why there is none."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.status_label = QLabel(tr("no_response"))
        self.meta_label = muted_label("")
        self.meta_label.setWordWrap(False)
        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText(tr("find"))
        self.find_input.setClearButtonEnabled(True)
        self.find_input.setFixedWidth(_FIND_WIDTH)
        self.find_input.returnPressed.connect(self.find_next)
        header = QHBoxLayout()
        header.addWidget(self.status_label)
        header.addWidget(self.meta_label)
        header.addStretch(1)
        header.addWidget(self.find_input)
        header.addWidget(quiet_button(tr("copy"), self.copy_body, tr("copy_body_tip")))
        self.body_view = monospace_view(tr("response_hint"))
        self.headers_view = monospace_view()
        self.checks_view = ResultTable([tr("result"), tr("check_field"), tr("detail")], 2, tr("no_checks"))
        self.tabs = QTabWidget()
        self.tabs.addTab(self.body_view, tr("body"))
        self.tabs.addTab(self.headers_view, tr("headers"))
        self.tabs.addTab(self.checks_view, tr("checks"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.addLayout(header)
        layout.addWidget(self.tabs, stretch=1)

    def _set_status(self, text: str, status_class: str) -> None:
        self.status_label.setText(text)
        set_style_property(self.status_label, "status", status_class)

    def show_sending(self) -> None:
        """Say that the request is on its way."""
        self._set_status(tr("sending"), "")
        self.meta_label.setText("")

    def show_outcome(self, outcome: RequestOutcome) -> ResponseView:
        """Show the response and its checks; the checks come to the front when one failed."""
        view = describe_response(outcome.data)
        self._set_status(str(view.status), view.status_class)
        self.meta_label.setText(tr("response_meta").format(ms=view.elapsed_ms, size=view.size))
        self.body_view.setPlainText(view.body)
        self.headers_view.setPlainText(view.headers)
        checks = outcome.checks
        self.checks_view.fill(
            [[tr("failed" if check.problem else "passed"), check.field, check.problem or ""] for check in checks],
            [outcome_colour(not check.problem, self.palette()) for check in checks])
        failed = len(outcome.problems)
        counts = tr("checks_count").format(passed=len(checks) - failed, total=len(checks)) if checks else ""
        self.tabs.setTabText(2, f"{tr('checks')} {counts}".strip())
        if failed:
            self.tabs.setCurrentWidget(self.checks_view)
        elif self.tabs.currentWidget() is self.checks_view:
            self.tabs.setCurrentWidget(self.body_view)
        return view

    def show_failure(self, message: str) -> None:
        """Say why there is no response."""
        self._set_status(tr("no_response_came"), "server-error")
        self.meta_label.setText("")
        self.body_view.setPlainText(message)
        self.headers_view.clear()
        self.checks_view.fill([])
        self.tabs.setTabText(2, tr("checks"))
        self.tabs.setCurrentWidget(self.body_view)

    def find_next(self) -> None:
        """Go to the next place with the text of the search box, from the top again after the last."""
        text = self.find_input.text()
        view = self.headers_view if self.tabs.currentWidget() is self.headers_view else self.body_view
        if text and not view.find(text):
            view.moveCursor(view.textCursor().MoveOperation.Start)
            if not view.find(text):
                log(tr("not_found").format(text=text))

    def copy_body(self) -> None:
        """Put the body on the clipboard."""
        QApplication.clipboard().setText(self.body_view.toPlainText())
        log(tr("copied"))
