"""
The embeddable APITestka GUI.

:class:`APITestkaWidget` is a sidebar of pages, grouped by what one does with them, next to the open page and a
log panel that stays closed until it is wanted. It takes no required arguments, which PyBreeze relies on when it
embeds it (``architecture.md`` §6); the standalone window :class:`~je_api_testka.gui.main_window.APITestkaUI`
adds menus and a theme.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.gui.env_manager_model import EnvManagerModel
from je_api_testka.gui.history_panel import HistoryPanelModel
from je_api_testka.gui.message_queue import api_testka_ui_queue
from je_api_testka.gui.pages.contract_page import ContractPage
from je_api_testka.gui.pages.environment_page import EnvironmentPage
from je_api_testka.gui.pages.executor_page import ExecutorPage
from je_api_testka.gui.pages.import_page import ImportPage
from je_api_testka.gui.pages.load_page import LoadPage
from je_api_testka.gui.pages.mock_page import MockPage
from je_api_testka.gui.pages.openapi_page import OpenAPIPage
from je_api_testka.gui.pages.records_page import RecordsPage
from je_api_testka.gui.pages.request_page import RequestPage
from je_api_testka.gui.pages.tools_page import ToolsPage
from je_api_testka.gui.pages.trends_page import TrendsPage
from je_api_testka.gui.request_model import RequestSpec
from je_api_testka.gui.widgets import BasePage, heading, muted_label, quiet_button, tr
from je_api_testka.utils.exception.exceptions import APITesterException

PAGE_GROUPS = (
    ("group_explore", ("page_request", "page_environments")),
    ("group_test", ("page_executor", "page_import", "page_records")),
    ("group_design", ("page_openapi", "page_contracts", "page_mock")),
    ("group_speed", ("page_load", "page_trends")),
    ("group_more", ("page_tools",)),
)
PAGE_KEYS = tuple(key for _group, keys in PAGE_GROUPS for key in keys)
SIDEBAR_WIDTH: int = 200
LOG_POLL_MS: int = 100
MAX_CONSOLE_BLOCKS: int = 5000
_KEY_ROLE = Qt.ItemDataRole.UserRole
_NUMBERED_PAGES: int = 9


@dataclass
class Session:
    """What a rebuild of the widget, for another language, takes along."""

    page: str = PAGE_KEYS[0]
    request: Optional[RequestSpec] = None
    actions: str = ""
    routes: List[Tuple[str, ...]] = field(default_factory=list)
    log_shown: bool = False


class APITestkaWidget(QWidget):
    """Sidebar navigation over the feature pages, with the log underneath."""

    #: Fires when the log panel is shown or hidden.
    log_toggled = Signal(bool)

    def __init__(self, parent: Optional[QWidget] = None, *, history: Optional[HistoryPanelModel] = None,
                 environments: Optional[EnvManagerModel] = None) -> None:
        """
        :param history: request history to show and extend (default: a new, empty one).
        :param environments: environments to edit and use (default: a new, empty set). The standalone window
            passes the same two models to every rebuild, so a language switch keeps them.
        """
        super().__init__(parent)
        self.history = history if history is not None else HistoryPanelModel()
        self.environments = environments if environments is not None else EnvManagerModel()
        self.pages: Dict[str, BasePage] = self._build_pages()
        self.stack = QStackedWidget()
        for key in PAGE_KEYS:
            self.stack.addWidget(self.pages[key])
        self.log_panel = self._build_log()
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.stack)
        splitter.addWidget(self.log_panel)
        splitter.setSizes([640, 180])
        splitter.setStretchFactor(0, 1)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_sidebar())
        layout.addWidget(splitter, stretch=1)
        self._connect_pages()
        self._add_shortcuts()
        self.refresh_environments()
        self.show_page(PAGE_KEYS[0])
        self.pull_log_timer = QTimer(self)
        self.pull_log_timer.setInterval(LOG_POLL_MS)
        self.pull_log_timer.timeout.connect(self.pull_log)
        self.pull_log_timer.start()

    # ---- building ----
    def _build_pages(self) -> Dict[str, BasePage]:
        return {
            "page_request": RequestPage(self.history),
            "page_environments": EnvironmentPage(self.environments),
            "page_executor": ExecutorPage(),
            "page_import": ImportPage(),
            "page_records": RecordsPage(),
            "page_openapi": OpenAPIPage(),
            "page_contracts": ContractPage(),
            "page_mock": MockPage(),
            "page_load": LoadPage(),
            "page_trends": TrendsPage(),
            "page_tools": ToolsPage(),
        }

    def _build_sidebar(self) -> QWidget:
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setAccessibleName(tr("pages"))
        self.sidebar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sidebar.setTextElideMode(Qt.TextElideMode.ElideRight)
        for group, keys in PAGE_GROUPS:
            title = QListWidgetItem(tr(group))
            title.setFlags(Qt.ItemFlag.NoItemFlags)
            self.sidebar.addItem(title)
            for key in keys:
                item = QListWidgetItem(tr(key))
                item.setData(_KEY_ROLE, key)
                self.sidebar.addItem(item)
        self.sidebar.currentItemChanged.connect(lambda item, _previous: self._open(item))
        self.environment_combo = QComboBox()
        self.environment_combo.setAccessibleName(tr("environment"))
        self.environment_combo.setToolTip(tr("environment_tip"))
        self.environment_combo.activated.connect(self._on_environment_chosen)
        self.log_button = QPushButton(tr("log"))
        self.log_button.setCheckable(True)
        self.log_button.setToolTip(tr("log_tip"))
        self.log_button.toggled.connect(self.show_log)
        panel = QWidget()
        panel.setObjectName("sidebarPanel")
        panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        panel.setFixedWidth(SIDEBAR_WIDTH)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.addWidget(muted_label(tr("environment")))
        layout.addWidget(self.environment_combo)
        layout.addWidget(self.sidebar, stretch=1)
        layout.addWidget(self.log_button)
        return panel

    def _build_log(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 4, 20, 10)
        header = QHBoxLayout()
        header.addWidget(heading(tr("log")))
        header.addStretch(1)
        self.console = QPlainTextEdit()
        self.console.setObjectName("console")
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(MAX_CONSOLE_BLOCKS)
        header.addWidget(quiet_button(tr("clear"), self.console.clear))
        header.addWidget(quiet_button(tr("hide"), lambda: self.log_button.setChecked(False)))
        layout.addLayout(header)
        layout.addWidget(self.console)
        panel.hide()
        return panel

    def _connect_pages(self) -> None:
        executor, request = self.pages["page_executor"], self.pages["page_request"]
        importer, environments = self.pages["page_import"], self.pages["page_environments"]
        environments.changed.connect(self.refresh_environments)
        request.action_ready.connect(lambda action: self._hand_over("page_executor", executor.add_action, action))
        for page in (importer, self.pages["page_openapi"]):
            page.run_wanted.connect(lambda actions: self._hand_over("page_executor", executor.set_actions, actions))
        importer.request_wanted.connect(lambda action: self._hand_over("page_request", request.load_action, action))
        importer.variables_found.connect(self._add_environment)
        executor.records_wanted.connect(lambda: self.show_page("page_records"))

    def _add_shortcuts(self) -> None:
        """Only while the focus is inside this widget, so an embedding application keeps its own keys."""
        handlers = {"Ctrl+Return": self._run_primary, "Ctrl+Enter": self._run_primary, "Ctrl+L": self.focus_url,
                    "Ctrl+J": self.log_button.toggle}
        for number, key in enumerate(PAGE_KEYS[:_NUMBERED_PAGES], 1):
            handlers[f"Ctrl+{number}"] = lambda page=key: self.show_page(page)
        for keys, handler in handlers.items():
            QShortcut(QKeySequence(keys), self, context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
                      activated=handler)

    # ---- pages ----
    def _open(self, item: Optional[QListWidgetItem]) -> None:
        key = item.data(_KEY_ROLE) if item is not None else None
        if key is None:
            return
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def show_page(self, key: str) -> None:
        """Switch to the page named by ``key`` (one of :data:`PAGE_KEYS`)."""
        for row in range(self.sidebar.count()):
            if self.sidebar.item(row).data(_KEY_ROLE) == key:
                self.sidebar.setCurrentRow(row)

    def current_page(self) -> str:
        """Return the key of the open page."""
        return self.sidebar.currentItem().data(_KEY_ROLE)

    def page_titles(self) -> List[str]:
        """Return the names of the pages in order."""
        items = [self.sidebar.item(row) for row in range(self.sidebar.count())]
        return [item.text() for item in items if item.data(_KEY_ROLE)]

    def _hand_over(self, key: str, receive, content: object) -> None:
        self.show_page(key)
        receive(content)

    def _run_primary(self) -> None:
        primary = self.pages[self.current_page()].primary
        if primary is not None:
            primary()

    def focus_url(self) -> None:
        """Go to the URL of the request page."""
        self.show_page("page_request")
        url = self.pages["page_request"].url_input
        url.setFocus()
        url.selectAll()

    # ---- environments ----
    def refresh_environments(self) -> None:
        """Reload the environment list (after the Environments page changed it)."""
        self.environment_combo.clear()
        self.environment_combo.addItem(tr("no_environment"), "")
        for environment in self.environments.list_envs():
            self.environment_combo.addItem(environment.name, environment.name)
        self.environment_combo.setCurrentIndex(max(self.environment_combo.findData(self.environments.active), 0))

    def _on_environment_chosen(self, _index: int) -> None:
        name, page = self.environment_combo.currentData(), self.pages["page_environments"]
        if name:
            try:
                self.environments.activate(name)
            except APITesterException as error:
                self.pages[self.current_page()].fail(error)
        else:
            self.environments.deactivate()
        page.reload(name)

    def _add_environment(self, name: str, values: dict) -> None:
        names = {environment.name for environment in self.environments.list_envs()}
        free = next(candidate for candidate in (name, *(f"{name} {number}" for number in range(2, len(names) + 3)))
                    if candidate not in names)
        self.environments.upsert(free, values)
        self.pages["page_environments"].reload(free)
        self.show_page("page_environments")

    # ---- the log ----
    def show_log(self, shown: bool) -> None:
        """Open or close the log panel."""
        self.log_panel.setVisible(shown)
        self.log_button.setChecked(shown)
        self.log_toggled.emit(shown)

    def pull_log(self) -> None:
        """Move queued log messages into the log panel."""
        while not api_testka_ui_queue.empty():
            self.console.appendPlainText(str(api_testka_ui_queue.get_nowait()))

    # ---- a rebuild ----
    def session(self) -> Session:
        """Return what is typed and open, for :meth:`restore`."""
        try:
            request = self.pages["page_request"].build_spec()
        except ValueError:  # a half-typed JSON body
            request = None
        return Session(self.current_page(), request, self.pages["page_executor"].actions_editor.toPlainText(),
                       self.pages["page_mock"].route_table.routes(), self.log_button.isChecked())

    def restore(self, session: Session) -> None:
        """Show what :meth:`session` returned."""
        if session.request is not None:
            self.pages["page_request"].load_spec(session.request)
        self.pages["page_executor"].actions_editor.setPlainText(session.actions)
        self.pages["page_mock"].route_table.set_routes(session.routes)
        self.log_button.setChecked(session.log_shown)
        self.show_page(session.page)
