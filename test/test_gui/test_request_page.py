"""Offscreen tests of the request page."""
from __future__ import annotations

import json

import pytest

from .qt import QtWidgets  # isort: skip

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from je_api_testka.gui.check_model import CheckRow  # noqa: E402
from je_api_testka.gui.request_model import RequestAuth, RequestSpec  # noqa: E402

FULL_SPEC = RequestSpec("post", "https://api.invalid/items", "requests", {"q": ["1", "2"]}, {"A": "b"}, "json",
                        {"n": 1}, RequestAuth("header", "X-Key", "k"), 30, False, True, True,
                        {"status_code": 201, "json.id": {"$gt": 1}})


@pytest.fixture
def page(widget):
    return widget.pages["page_request"]


def test_send_shows_the_answer_and_remembers_the_request(page, settle, mock_url):
    page.url_input.setText(f"{mock_url}/get")
    page.form.params_table.set_pairs({"q": "1"})
    page.send()
    assert not page.send_button.isEnabled()
    settle(page)
    assert page.send_button.isEnabled()
    assert page.response.status_label.text() == "200"
    assert page.response.status_label.property("status") == "success"
    assert '"q": "1"' in page.response.body_view.toPlainText()
    assert "content-type" in page.response.headers_view.toPlainText().lower()
    page.load_spec(RequestSpec("post", ""))
    page._load_history_item(page.history_list.item(0))
    assert page.url_input.text() == f"{mock_url}/get"
    assert page.method_combo.currentData() == "get"
    assert page.form.params_table.pairs() == {"q": "1"}


def test_an_error_answer_is_shown_like_any_other(page, settle, mock_url):
    page.url_input.setText(f"{mock_url}/status/404")
    page.send()
    settle(page)
    assert page.response.status_label.text() == "404"
    assert page.response.status_label.property("status") == "client-error"
    assert "reasons" in page.response.body_view.toPlainText()


def test_a_failed_check_comes_to_the_front(page, settle, mock_url):
    page.url_input.setText(f"{mock_url}/get")
    page.form.checks_table.set_rows([CheckRow("status_code", "$eq", "200"), CheckRow("json.method", "$eq", "PUT")])
    page.send()
    settle(page)
    response = page.response
    assert response.tabs.currentWidget() is response.checks_view
    assert response.tabs.tabText(2) == "Checks (1/2)"
    assert [response.checks_view.item(row, 0).text() for row in range(2)] == ["Passed", "Failed"]
    page.form.checks_table.set_rows([CheckRow("status_code", "$eq", "200")])
    page.send()
    settle(page)
    assert response.tabs.currentWidget() is response.body_view


def test_no_answer_says_why(page, settle):
    page.url_input.setText("http://127.0.0.1:1/")
    page.send()
    settle(page)
    assert page.response.status_label.text() == "No response"
    assert page.response.body_view.toPlainText()
    assert page.history_list.item(0).text().startswith("!")


def test_what_is_missing_or_wrong_is_said_before_sending(page):
    page.send()
    assert "URL" in page.notice.label.text()
    page.url_input.setText("https://api.invalid")
    page.form.body_editor.mode_combo.setCurrentIndex(page.form.body_editor.mode_combo.findData("json"))
    page.form.body_editor.json_input.setPlainText("{nope")
    page.send()
    assert "Body: not valid JSON" in page.notice.label.text()
    page.form.body_editor.json_input.clear()
    kinds = page.form.auth_editor.kind_combo
    kinds.setCurrentIndex(kinds.findData("header"))
    page.send()
    assert "Name" in page.notice.label.text()
    assert page._tasks == []


def test_the_page_holds_a_whole_request(page):
    page.load_spec(FULL_SPEC)
    assert page.build_spec() == FULL_SPEC
    titles = [page.form.tabText(index) for index in range(page.form.count())]
    assert titles == ["Params (1)", "Headers (1)", "Body •", "Authorization •", "Checks (2)", "Options"]


@pytest.mark.parametrize(("mode", "body"), [("form", {"a": "1"}), ("text", "plain"), ("json", {"a": [1]}),
                                            ("json", "text"), ("none", None)])
def test_every_body_mode_round_trips(page, mode, body):
    page.load_spec(RequestSpec("post", "https://api.invalid", body_mode=mode, body=body))
    assert (page.build_spec().body_mode, page.build_spec().body) == (mode, body)


def test_the_secret_is_hidden_until_asked_for(page):
    editor, echo = page.form.auth_editor, QtWidgets.QLineEdit.EchoMode
    editor.load(RequestAuth("bearer", "", "hunter2"))
    assert editor.secret_input.echoMode() == echo.Password
    editor.show_check.setChecked(True)
    assert editor.secret_input.echoMode() == echo.Normal


def test_a_pasted_curl_command_fills_the_page(page):
    QtWidgets.QApplication.clipboard().setText("curl -X PUT https://api.invalid/a -H 'X-A: 1' -d '{\"n\": 1}'")
    QTest.keyClick(page.url_input, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
    spec = page.build_spec()
    assert (spec.method, spec.url, spec.headers["X-A"]) == ("put", "https://api.invalid/a", "1")
    page.load_curl("wget https://api.invalid")
    assert page.notice.property("level") == "error"


def test_a_pasted_url_loses_its_line_break(page):
    QtWidgets.QApplication.clipboard().setText("https://api.invalid/a\n")
    QTest.keyClick(page.url_input, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
    assert page.url_input.text() == "https://api.invalid/a"


def test_copy_as_action(page):
    page.load_spec(FULL_SPEC)
    page.copy_as_action()
    command, options = json.loads(QtWidgets.QApplication.clipboard().text())
    assert command == "AT_test_api_method"
    assert options["json"] == {"n": 1}


def test_find_goes_round(page):
    view = page.response.body_view
    view.setPlainText("one two\none three")
    page.response.find_input.setText("one")
    positions = []
    for _ in range(3):
        page.response.find_next()
        positions.append(view.textCursor().selectionStart())
    assert positions == [0, 8, 0]
