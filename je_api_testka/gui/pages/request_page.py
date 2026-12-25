"""Request page: put a request together, send it, read the answer; what was sent is in the history."""
from __future__ import annotations

import json
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.gui.history_panel import HistoryEntry, HistoryPanelModel
from je_api_testka.gui.import_model import import_curl
from je_api_testka.gui.pages.request_form import RequestForm
from je_api_testka.gui.pages.response_view import ResponsePanel
from je_api_testka.gui.request_model import (
    BACKENDS,
    HTTP_METHODS,
    SESSION_METHODS,
    RequestOutcome,
    RequestSpec,
    send_request,
    spec_from_action,
    spec_to_action,
)
from je_api_testka.gui.tables import outcome_colour
from je_api_testka.gui.widgets import BasePage, heading, plain_button, primary_button, quiet_button, tr
from je_api_testka.utils.exception.exceptions import APITesterException

_CURL_START: str = "curl "
_CLIENT_ERROR: int = 400


class _UrlInput(QLineEdit):
    """The URL; a cURL command pasted here becomes the whole request."""

    curl_pasted = Signal(str)

    def paste_text(self, text: str) -> None:
        """Insert ``text`` as a paste does."""
        if text.lstrip().startswith(_CURL_START):
            self.curl_pasted.emit(text)
        else:
            self.insert(" ".join(text.split()))

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Look at what is pasted before it goes in."""
        if event.matches(QKeySequence.StandardKey.Paste):
            self.paste_text(QApplication.clipboard().text())
        else:
            super().keyPressEvent(event)


class RequestPage(BasePage):
    """Request builder, response viewer and history."""

    #: The request as an action, for the run page.
    action_ready = Signal(list)

    def __init__(self, history: HistoryPanelModel, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent=parent, scroll=False)
        self._history = history
        self.primary = self.send
        self.body.addLayout(self._build_address())
        self.form = RequestForm()
        self.response = ResponsePanel()
        exchange = QSplitter(Qt.Orientation.Vertical)
        exchange.addWidget(self.form)
        exchange.addWidget(self.response)
        exchange.setSizes([270, 430])
        splitter = QSplitter()
        splitter.addWidget(self._build_history())
        splitter.addWidget(exchange)
        splitter.setSizes([210, 860])
        splitter.setStretchFactor(1, 1)
        self.body.addWidget(splitter, stretch=1)
        self._refresh_history()

    def _build_address(self) -> QVBoxLayout:
        self.method_combo = QComboBox()
        for method in (*HTTP_METHODS, *SESSION_METHODS):
            self.method_combo.addItem(method.upper(), method)
        self.method_combo.setAccessibleName(tr("column_method"))
        self.url_input = _UrlInput()
        self.url_input.setPlaceholderText(tr("url_placeholder"))
        self.url_input.setAccessibleName(tr("column_url"))
        self.url_input.returnPressed.connect(self.send)
        self.url_input.curl_pasted.connect(self.load_curl)
        self.send_button = primary_button(tr("send"), self.send, "Ctrl+Enter")
        self.backend_combo = QComboBox()
        for backend in BACKENDS:
            self.backend_combo.addItem(tr(f"backend_{backend}"), backend)
        self.backend_combo.setCurrentIndex(BACKENDS.index("httpx"))
        self.backend_combo.setToolTip(tr("backend_tip"))
        self.backend_combo.setAccessibleName(tr("backend_tip"))
        address, more = QHBoxLayout(), QHBoxLayout()
        address.addWidget(self.method_combo)
        address.addWidget(self.url_input, stretch=1)
        address.addWidget(self.backend_combo)
        address.addWidget(self.send_button)
        more.addWidget(quiet_button(tr("paste_curl"), self.paste_curl, tr("paste_curl_tip")))
        more.addWidget(quiet_button(tr("copy_as_action"), self.copy_as_action, tr("copy_as_action_tip")))
        more.addWidget(quiet_button(tr("add_to_run"), self.add_to_run, tr("add_to_run_tip")))
        more.addStretch(1)
        rows = QVBoxLayout()
        rows.addLayout(address)
        rows.addLayout(more)
        return rows

    def _build_history(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.history_list = QListWidget()
        self.history_list.setAccessibleName(tr("history"))
        self.history_list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.history_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.history_list.itemActivated.connect(self._load_history_item)
        self.history_list.itemClicked.connect(self._load_history_item)
        layout.addWidget(heading(tr("history")))
        layout.addWidget(self.history_list, stretch=1)
        layout.addWidget(plain_button(tr("clear"), self._clear_history))
        return panel

    # ---- the request ----
    def build_spec(self) -> RequestSpec:
        """Collect the page into a :class:`RequestSpec`; raises ``ValueError`` for a field that cannot be read."""
        return self.form.fill_spec(self.method_combo.currentData(), self.url_input.text().strip(),
                                   self.backend_combo.currentData())

    def load_spec(self, spec: RequestSpec) -> None:
        """Show a request."""
        index = self.method_combo.findData(spec.method)
        self.method_combo.setCurrentIndex(max(index, 0))
        self.url_input.setText(spec.url)
        self.backend_combo.setCurrentIndex(max(self.backend_combo.findData(spec.backend), 0))
        self.form.load(spec)

    def load_action(self, action: list) -> None:
        """Show the request an action sends."""
        try:
            self.load_spec(spec_from_action(action))
        except APITesterException as error:
            self.fail(error)

    def load_curl(self, command: str) -> None:
        """Show the request a cURL command sends."""
        try:
            action = import_curl(command).actions[0]
        except APITesterException as error:
            self.fail(error)
            return
        self.load_action(action)
        self.notify(tr("curl_loaded"))

    def paste_curl(self) -> None:
        """Load the cURL command on the clipboard."""
        self.load_curl(QApplication.clipboard().text())

    def _action(self) -> Optional[list]:
        try:
            return spec_to_action(self.build_spec())
        except (ValueError, APITesterException) as error:
            self.fail(error)
            return None

    def copy_as_action(self) -> None:
        """Put the request as an action on the clipboard."""
        action = self._action()
        if action is not None:
            QApplication.clipboard().setText(json.dumps(action, indent=2, ensure_ascii=False))
            self.notify(tr("copied_action").format(command=action[0]))

    def add_to_run(self) -> None:
        """Hand the request to the run page."""
        action = self._action()
        if action is not None:
            self.action_ready.emit(action)

    # ---- sending ----
    def send(self) -> None:
        """Send the request in the background and show the response."""
        if not self.send_button.isEnabled() or not self.filled((tr("column_url"), self.url_input.text().strip())):
            return
        try:
            spec = self.build_spec()
        except ValueError as error:
            self.fail(error)
            return
        self.response.show_sending()
        self.run_task(lambda: send_request(spec), lambda outcome: self._show_outcome(spec, outcome),
                      lambda message: self._show_failure(spec, message), self.send_button)

    def _show_outcome(self, spec: RequestSpec, outcome: RequestOutcome) -> None:
        view = self.response.show_outcome(outcome)
        self._remember(spec, view.status, f"{view.elapsed_ms:.0f} ms")

    def _show_failure(self, spec: RequestSpec, message: str) -> None:
        self.response.show_failure(message)
        self._remember(spec, None, message)

    def _remember(self, spec: RequestSpec, status: Optional[int], summary: str) -> None:
        self._history.push(HistoryEntry(spec.method, spec.url, status, summary, spec))
        self._refresh_history()

    # ---- the history ----
    def _refresh_history(self) -> None:
        self.history_list.clear()
        for entry in reversed(self._history.all()):
            item = QListWidgetItem(f"{entry.status or '!'}  {entry.method.upper()}  {entry.url}")
            item.setForeground(QColor(outcome_colour(bool(entry.status) and entry.status < _CLIENT_ERROR,
                                                     self.palette())))
            item.setToolTip(f"{entry.method.upper()} {entry.url}\n{entry.summary}")
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.history_list.addItem(item)

    def _load_history_item(self, item: QListWidgetItem) -> None:
        entry: HistoryEntry = item.data(Qt.ItemDataRole.UserRole)
        self.load_spec(entry.spec or RequestSpec(entry.method, entry.url))

    def _clear_history(self) -> None:
        self._history.clear()
        self._refresh_history()
