"""Mock server page: answer requests on this machine, from a table of routes and an optional config file."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QLineEdit, QSpinBox, QTableWidgetItem, QWidget

from je_api_testka.gui.tables import EditTable
from je_api_testka.gui.widgets import (
    BasePage,
    FileField,
    form_group,
    heading,
    plain_button,
    primary_button,
    set_style_property,
    tr,
)
from je_api_testka.utils.exception.exceptions import MockServerException
from je_api_testka.utils.mock_server.flask_mock_server import FlaskMockServer
from je_api_testka.utils.mock_server.mock_config import apply_mock_config, read_mock_config, stop_protocol_mocks

DEFAULT_MOCK_HOST: str = "127.0.0.1"
DEFAULT_MOCK_PORT: int = 8090
_MAX_PORT: int = 65535
_OK: str = "200"
_EXAMPLE = ("GET", "/items/1", _OK, '{"id": 1, "name": "pen"}')
Route = Sequence[str]


@dataclass
class RunningMock:
    """The servers one start brought up, and where they listen."""

    server: FlaskMockServer
    addresses: Dict[str, str] = field(default_factory=dict)


# The mock outlives the page (a language switch rebuilds it), so a rebuilt page still shows and stops it.
_running: List[RunningMock] = []


def _body(text: str) -> object:
    try:
        return json.loads(text)
    except ValueError:
        return text


def add_routes(server: FlaskMockServer, routes: Sequence[Route]) -> None:
    """
    Add ``(method, path, status, body)`` routes; a JSON body is sent as JSON.

    :raises MockServerException: naming the route that is wrong or there twice.
    """
    seen = set()
    for method, path, status, body in routes:
        methods = tuple(part.strip().upper() for part in (method or "GET").replace("/", ",").split(",") if part.strip())
        name = f"{','.join(methods)} {path}"
        if not path.startswith("/") or not (status or _OK).isdigit() or (methods, path) in seen:
            raise MockServerException(tr("bad_route").format(route=name))
        seen.add((methods, path))
        server.add_template_route(path, _body(body), status=int(status or _OK), methods=list(methods))


def start_mock(host: str, port: int, routes: Sequence[Route] = (), config_path: str = "") -> RunningMock:
    """
    Start the HTTP mock, and with a config file the WebSocket and gRPC mocks it describes.

    :raises MockServerException: when a route or the file is wrong, or the port is in use.
    """
    server = FlaskMockServer(host, port)
    add_routes(server, routes)
    addresses: Dict[str, str] = {}
    if config_path:
        addresses = apply_mock_config(read_mock_config(config_path), server,
                                      base_dir=str(Path(config_path).resolve().parent))
    try:
        addresses = {"http": server.start_in_background(), **addresses}
    except MockServerException:
        if config_path:
            stop_protocol_mocks()
        raise
    running = RunningMock(server, addresses)
    _running.append(running)
    return running


def stop_mocks() -> None:
    """Stop everything :func:`start_mock` started."""
    while _running:
        _running.pop().server.stop()
    stop_protocol_mocks()


class RouteTable(EditTable):
    """Method, path, status and body of each route."""

    def __init__(self) -> None:
        super().__init__([tr("column_method"), tr("route_path"), tr("column_status"), tr("body")])
        header = self.horizontalHeader()
        for column, width in ((0, 90), (1, 220), (2, 90)):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
            self.setColumnWidth(column, width)
        self.setToolTip(tr("routes_tip"))
        self.set_routes([_EXAMPLE])

    def set_routes(self, routes: Sequence[Route]) -> None:
        """Show ``(method, path, status, body)`` routes in place of what is there."""
        self.blockSignals(True)
        self.setRowCount(len(routes))
        for row, route in enumerate(routes):
            for column, text in enumerate(route):
                self.setItem(row, column, QTableWidgetItem(text))
        self.blockSignals(False)
        self.tidy()

    def routes(self) -> List[Tuple[str, ...]]:
        """Return the rows that have a path."""
        return [tuple(self.text(row, column).strip() for column in range(self.columnCount()))
                for row in range(self.rowCount()) if self.text(row, 1).strip()]


class MockPage(BasePage):
    """Start and stop the mock."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(tr("page_mock"), tr("mock_help"), parent)
        self.primary = self.toggle
        self.status_label = QLabel()
        self.copy_button = plain_button(tr("copy_address"), self.copy_address)
        self.start_button = primary_button(tr("start"), self.toggle, "Ctrl+Enter")
        state = QHBoxLayout()
        state.addWidget(self.status_label, stretch=1)
        state.addWidget(self.copy_button)
        state.addWidget(self.start_button)
        self.body.addLayout(state)
        self.host_input = QLineEdit(DEFAULT_MOCK_HOST)
        self.port_input = QSpinBox()
        self.port_input.setRange(1, _MAX_PORT)
        self.port_input.setValue(DEFAULT_MOCK_PORT)
        self.config_field = FileField()
        self.settings = form_group(tr("address"), [
            (tr("host"), self.host_input), (tr("port"), self.port_input),
            (tr("mock_config_file"), self.config_field)])
        self.body.addWidget(self.settings)
        self.body.addWidget(heading(tr("routes")))
        self.route_table = RouteTable()
        self.route_table.setMinimumHeight(220)
        self.body.addWidget(self.route_table, stretch=1)
        self._show_state()

    def _show_state(self) -> None:
        running = _running[-1] if _running else None
        self.status_label.setText(tr("mock_running").format(address="  ·  ".join(running.addresses.values()))
                                  if running else tr("mock_stopped"))
        set_style_property(self.status_label, "status", "success" if running else "")
        self.start_button.setText(tr("stop" if running else "start"))
        self.copy_button.setEnabled(running is not None)
        for part in (self.settings, self.route_table):
            part.setEnabled(running is None)

    def toggle(self) -> None:
        """Start the mock, or stop it when it runs."""
        if not self.start_button.isEnabled():
            return
        if _running:
            self.run_task(stop_mocks, lambda _result: self._show_state(), button=self.start_button)
            return
        host, port = self.host_input.text().strip(), self.port_input.value()
        routes, config_path = self.route_table.routes(), self.config_field.path()
        if self.filled((tr("host"), host)):
            self.run_task(lambda: start_mock(host, port, routes, config_path), lambda _mock: self._show_state(),
                          button=self.start_button)

    def copy_address(self) -> None:
        """Put the HTTP address on the clipboard."""
        if _running:
            QGuiApplication.clipboard().setText(_running[-1].addresses["http"])
            self.notify(tr("copied"))
