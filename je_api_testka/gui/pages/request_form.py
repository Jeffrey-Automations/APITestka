"""The tabs in which a request is put together: params, headers, body, authorization, checks and options."""
from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from je_api_testka.gui.check_model import checks_to_rows, rows_to_checks
from je_api_testka.gui.request_model import (
    AUTH_BASIC,
    AUTH_BEARER,
    AUTH_KINDS,
    AUTH_NONE,
    BODY_FORM,
    BODY_JSON,
    BODY_MODES,
    BODY_NONE,
    BODY_TEXT,
    DEFAULT_TIMEOUT_SECONDS,
    RequestAuth,
    RequestSpec,
    parse_json_field,
    pretty_body,
)
from je_api_testka.gui.tables import CheckTable, PairTable
from je_api_testka.gui.widgets import code_editor, muted_label, quiet_button, tr

_MAX_TIMEOUT_SECONDS: int = 600


def _choice(names: Tuple[str, ...], prefix: str) -> QComboBox:
    combo = QComboBox()
    for name in names:
        combo.addItem(tr(f"{prefix}_{name}"), name)
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
    return combo


def _choose(combo: QComboBox, name: str) -> None:
    combo.setCurrentIndex(max(combo.findData(name), 0))


class BodyEditor(QWidget):
    """The body: none, JSON, a form or plain text."""

    def __init__(self) -> None:
        super().__init__()
        self.mode_combo = _choice(BODY_MODES, "body")
        self.mode_combo.setAccessibleName(tr("body"))
        self.json_input = code_editor('{"name": "{{name}}"}')
        self.form_table = PairTable()
        self.text_input = code_editor()
        self.format_button = quiet_button(tr("format"), self.format_json)
        self._editors = {BODY_NONE: muted_label(tr("no_body")), BODY_JSON: self.json_input,
                         BODY_FORM: self.form_table, BODY_TEXT: self.text_input}
        self._stack = QStackedWidget()
        for mode in BODY_MODES:
            self._stack.addWidget(self._editors[mode])
        self.mode_combo.currentIndexChanged.connect(self._show_mode)
        top = QHBoxLayout()
        top.addWidget(self.mode_combo)
        top.addStretch(1)
        top.addWidget(self.format_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.addLayout(top)
        layout.addWidget(self._stack, stretch=1)
        self._show_mode(0)

    @property
    def mode(self) -> str:
        """The chosen mode, one of ``BODY_MODES``."""
        return self.mode_combo.currentData()

    def _show_mode(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        self.format_button.setVisible(self.mode == BODY_JSON)

    def format_json(self) -> None:
        """Indent the JSON body; text that is not JSON stays as it is."""
        self.json_input.setPlainText(pretty_body(self.json_input.toPlainText()))

    def value(self) -> Any:
        """
        Return the body of the chosen mode.

        :raises ValueError: when the JSON does not parse.
        """
        if self.mode == BODY_JSON:
            return parse_json_field(self.json_input.toPlainText(), tr("body"))
        if self.mode == BODY_FORM:
            return self.form_table.pairs()
        return self.text_input.toPlainText() if self.mode == BODY_TEXT else None

    def load(self, spec: RequestSpec) -> None:
        """Show the body of ``spec``."""
        _choose(self.mode_combo, spec.body_mode)
        self.json_input.setPlainText(json.dumps(spec.body, indent=2, ensure_ascii=False)
                                     if spec.body_mode == BODY_JSON and spec.body is not None else "")
        self.form_table.set_pairs(spec.body if spec.body_mode == BODY_FORM else {})
        self.text_input.setPlainText(spec.body if spec.body_mode == BODY_TEXT else "")


class AuthEditor(QWidget):
    """The authorization: a kind, and the one or two fields it needs."""

    def __init__(self) -> None:
        super().__init__()
        self.kind_combo = _choice(AUTH_KINDS, "auth")
        self.name_input = QLineEdit()
        self.secret_input = QLineEdit()
        self.secret_input.setPlaceholderText("{{token}}")
        self.show_check = QCheckBox(tr("show_secret"))
        self.show_check.toggled.connect(self._show_secret)
        self._form = QFormLayout(self)
        self._form.setContentsMargins(0, 8, 0, 0)
        self._form.addRow(tr("auth_kind"), self.kind_combo)
        self._form.addRow(tr("auth_name_basic"), self.name_input)
        self._form.addRow(tr("auth_secret_basic"), self.secret_input)
        self._form.addRow("", self.show_check)
        self.kind_combo.currentIndexChanged.connect(self._show_kind)
        self._show_secret(False)
        self._show_kind()

    def _show_secret(self, shown: bool) -> None:
        self.secret_input.setEchoMode(QLineEdit.EchoMode.Normal if shown else QLineEdit.EchoMode.Password)

    def _show_kind(self, _index: int = 0) -> None:
        kind = self.kind_combo.currentData()
        self._form.setRowVisible(self.name_input, kind not in (AUTH_NONE, AUTH_BEARER))
        self._form.setRowVisible(self.secret_input, kind != AUTH_NONE)
        self._form.setRowVisible(self.show_check, kind != AUTH_NONE)
        if kind != AUTH_NONE:
            self._form.labelForField(self.name_input).setText(
                tr("auth_name_basic" if kind == AUTH_BASIC else "auth_name_key"))
            self._form.labelForField(self.secret_input).setText(
                tr({AUTH_BASIC: "auth_secret_basic", AUTH_BEARER: "auth_secret_bearer"}.get(kind, "auth_secret_key")))

    def value(self) -> RequestAuth:
        """
        Return what was entered.

        :raises ValueError: when the header or parameter has no name.
        """
        kind = self.kind_combo.currentData()
        if kind == AUTH_NONE:
            return RequestAuth()
        name = self.name_input.text().strip()
        if not name and kind != AUTH_BEARER:
            label = tr("auth_name_basic" if kind == AUTH_BASIC else "auth_name_key")
            raise ValueError(tr("fill_in").format(names=f"{tr('auth')} › {label}"))
        return RequestAuth(kind, name, self.secret_input.text())

    def load(self, auth: RequestAuth) -> None:
        """Show ``auth``."""
        _choose(self.kind_combo, auth.kind)
        self.name_input.setText(auth.name)
        self.secret_input.setText(auth.secret)


class OptionsEditor(QWidget):
    """Timeout, TLS, redirects and SOAP."""

    def __init__(self) -> None:
        super().__init__()
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(1, _MAX_TIMEOUT_SECONDS)
        self.timeout_spin.setValue(DEFAULT_TIMEOUT_SECONDS)
        self.timeout_spin.setMaximumWidth(120)
        self.verify_check = QCheckBox(tr("verify_ssl"))
        self.verify_check.setChecked(True)
        self.redirect_check = QCheckBox(tr("allow_redirects"))
        self.soap_check = QCheckBox(tr("soap"))
        self.soap_check.setToolTip(tr("soap_tip"))
        form = QFormLayout(self)
        form.setContentsMargins(0, 8, 0, 0)
        form.addRow(tr("timeout"), self.timeout_spin)
        for check in (self.verify_check, self.redirect_check, self.soap_check):
            form.addRow("", check)

    def values(self) -> Dict[str, Any]:
        """Return the options as :class:`RequestSpec` arguments."""
        return {"timeout": self.timeout_spin.value(), "verify": self.verify_check.isChecked(),
                "allow_redirects": self.redirect_check.isChecked(), "soap": self.soap_check.isChecked()}

    def load(self, spec: RequestSpec) -> None:
        """Show the options of ``spec``."""
        timeout = spec.timeout if isinstance(spec.timeout, (int, float)) else DEFAULT_TIMEOUT_SECONDS
        self.timeout_spin.setValue(max(int(timeout), 1))
        self.verify_check.setChecked(spec.verify)
        self.redirect_check.setChecked(spec.allow_redirects)
        self.soap_check.setChecked(spec.soap)


class RequestForm(QTabWidget):
    """All tabs of a request; a tab with content says how much."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.params_table = PairTable(repeat=True)
        self.headers_table = PairTable()
        self.body_editor = BodyEditor()
        self.auth_editor = AuthEditor()
        self.checks_table = CheckTable()
        self.options_editor = OptionsEditor()
        self._tabs = {"params": self.params_table, "headers": self.headers_table, "body": self.body_editor,
                      "auth": self.auth_editor, "checks": self.checks_table, "options": self.options_editor}
        for key, tab in self._tabs.items():
            self.addTab(tab, tr(key))
        for table in (self.params_table, self.headers_table, self.checks_table):
            table.edited.connect(self._show_counts)
        for combo in (self.body_editor.mode_combo, self.auth_editor.kind_combo):
            combo.currentIndexChanged.connect(lambda _index: self._show_counts())

    def _show_counts(self) -> None:
        counts = {"params": len(self.params_table.pairs()), "headers": len(self.headers_table.pairs()),
                  "checks": len(self.checks_table.rows())}
        marks = {key: f" ({count})" for key, count in counts.items() if count}
        if self.body_editor.mode != BODY_NONE:
            marks["body"] = " •"
        if self.auth_editor.kind_combo.currentData() != AUTH_NONE:
            marks["auth"] = " •"
        for key, tab in self._tabs.items():
            self.setTabText(self.indexOf(tab), tr(key) + marks.get(key, ""))

    def fill_spec(self, method: str, url: str, backend: str) -> RequestSpec:
        """
        Return the request with everything the tabs hold.

        :raises ValueError: saying which field cannot be read.
        """
        return RequestSpec(method=method, url=url, backend=backend, params=self.params_table.pairs(),
                           headers=self.headers_table.pairs(), body_mode=self.body_editor.mode,
                           body=self.body_editor.value(), auth=self.auth_editor.value(),
                           checks=rows_to_checks(self.checks_table.rows()), **self.options_editor.values())

    def load(self, spec: RequestSpec) -> None:
        """Show everything of ``spec`` that belongs in the tabs."""
        self.params_table.set_pairs(spec.params)
        self.headers_table.set_pairs(spec.headers)
        self.body_editor.load(spec)
        self.auth_editor.load(spec.auth)
        self.checks_table.set_rows(checks_to_rows(spec.checks))
        self.options_editor.load(spec)
        self._show_counts()
