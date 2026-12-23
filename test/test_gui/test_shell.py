"""Offscreen tests of the shell: sidebar, shortcuts, log, languages, themes and settings."""
from __future__ import annotations

import inspect

import pytest

from .qt import QtWidgets  # isort: skip

from PySide6.QtCore import QSettings, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from je_api_testka.gui.language_wrapper.multi_language_wrapper import language_wrapper  # noqa: E402
from je_api_testka.gui.main_widget import PAGE_KEYS, APITestkaWidget  # noqa: E402
from je_api_testka.gui.main_window import MINIMUM_SIZE, APITestkaUI  # noqa: E402
from je_api_testka.gui.message_queue import api_testka_ui_queue  # noqa: E402
from je_api_testka.gui.request_model import RequestAuth, RequestSpec  # noqa: E402

CONTROL = Qt.KeyboardModifier.ControlModifier


def test_pybreeze_creates_the_widget_without_arguments():
    parameters = inspect.signature(APITestkaWidget).parameters.values()
    assert all(parameter.default is not parameter.empty for parameter in parameters)


def test_shell_has_every_page_and_switches(widget):
    assert set(widget.pages) == set(PAGE_KEYS)
    assert len(widget.page_titles()) == widget.stack.count() == len(PAGE_KEYS)
    for key in PAGE_KEYS:
        widget.show_page(key)
        assert widget.stack.currentWidget() is widget.pages[key]
        assert widget.current_page() == key


def test_group_titles_cannot_be_chosen(widget):
    titles = [widget.sidebar.item(row) for row in range(widget.sidebar.count())]
    groups = [item for item in titles if item.flags() == Qt.ItemFlag.NoItemFlags]
    assert [item.text() for item in groups] == ["Explore", "Test", "API design", "Performance", "More"]


def test_the_log_opens_on_request_and_gets_every_message(widget):
    assert widget.log_panel.isHidden()
    api_testka_ui_queue.put("hello console")
    widget.pull_log()
    assert "hello console" in widget.console.toPlainText()
    widget.log_button.click()
    assert not widget.log_panel.isHidden()
    widget.show_log(False)
    assert widget.log_panel.isHidden()
    assert not widget.log_button.isChecked()


def test_shortcuts(window, qapp):
    window.show()
    window.activateWindow()
    widget = window.api_testka_widget
    qapp.processEvents()
    if not QTest.qWaitForWindowActive(window, 2000):
        pytest.skip("this platform does not activate the window")
    QTest.keyClick(window, Qt.Key.Key_3, CONTROL)
    assert widget.current_page() == PAGE_KEYS[2]
    QTest.keyClick(window, Qt.Key.Key_Return, CONTROL)
    assert "Actions" in widget.pages[PAGE_KEYS[2]].notice.label.text()
    QTest.keyClick(window, Qt.Key.Key_J, CONTROL)
    assert window.log_action.isChecked()
    assert not widget.log_panel.isHidden()
    QTest.keyClick(window, Qt.Key.Key_L, CONTROL)
    assert widget.current_page() == "page_request"
    assert widget.pages["page_request"].url_input.hasFocus()


def test_themes(window):
    assert "#f6f8fa" in window.styleSheet()
    window.apply_theme("dark")
    assert "#0d1117" in window.styleSheet()
    assert window.palette().window().color().name() == "#0d1117"


@pytest.mark.parametrize(("language", "first_page", "menus"), [
    ("Traditional_Chinese", "請求", ["檢視", "語言", "主題"]), ("Simplified_Chinese", "请求", ["查看", "语言", "主题"]),
    ("Japanese", "リクエスト", ["表示", "言語", "テーマ"])])
def test_languages(window, language, first_page, menus):
    window.switch_language(language)
    assert window.api_testka_widget.page_titles()[0] == first_page
    assert [action.text() for action in window.menuBar().actions()] == menus


def test_a_language_switch_keeps_what_was_typed(window):
    spec = RequestSpec("put", "https://api.invalid/a", headers={"A": "b"}, auth=RequestAuth("bearer", "", "t"))
    window.environments.upsert("staging", {"base": "https://staging.invalid"})
    before = window.api_testka_widget
    before.pages["page_request"].load_spec(spec)
    before.pages["page_executor"].actions_editor.setPlainText("[half typed")
    before.pages["page_mock"].route_table.set_routes([("GET", "/mine", "200", "x")])
    before.show_page("page_executor")
    before.show_log(True)
    window.switch_language("Japanese")
    after = window.api_testka_widget
    assert after is not before
    assert after.current_page() == "page_executor"
    assert after.pages["page_request"].build_spec() == spec
    assert after.pages["page_executor"].actions_editor.toPlainText() == "[half typed"
    assert after.pages["page_mock"].route_table.routes() == [("GET", "/mine", "200", "x")]
    assert after.environment_combo.findData("staging") > 0
    assert window.log_action.isChecked()
    assert not after.log_panel.isHidden()


def test_a_half_typed_body_does_not_stop_a_language_switch(window):
    editor = window.api_testka_widget.pages["page_request"].form.body_editor
    editor.mode_combo.setCurrentIndex(editor.mode_combo.findData("json"))
    editor.json_input.setPlainText("{half")
    window.switch_language("Japanese")
    assert window.api_testka_widget.current_page() == "page_request"


def test_settings_keep_the_look_but_nothing_that_was_typed(qapp, variables, tmp_path):
    path = str(tmp_path / "gui.ini")
    first = APITestkaUI(settings=QSettings(path, QSettings.Format.IniFormat))
    try:
        first.apply_theme("dark")
        first.switch_language("Japanese")
        first.environments.upsert("staging", {"password": "hunter2"})
        first.api_testka_widget.pages["page_request"].url_input.setText("https://hunter2.invalid")
        first.close()
        first.settings.sync()
        language_wrapper.reset_language("English")
        second = APITestkaUI(settings=QSettings(path, QSettings.Format.IniFormat))
        assert (second.theme, language_wrapper.language) == ("dark", "Japanese")
        second.close()
        assert "hunter2" not in (tmp_path / "gui.ini").read_text(encoding="utf-8")
    finally:
        language_wrapper.reset_language("English")


def test_unknown_settings_are_ignored(qapp, variables, tmp_path):
    settings = QSettings(str(tmp_path / "gui.ini"), QSettings.Format.IniFormat)
    settings.setValue("theme", "sepia")
    settings.setValue("language", "Klingon")
    window = APITestkaUI(settings=settings)
    assert (window.theme, language_wrapper.language) == ("system", "English")
    window.close()


@pytest.mark.parametrize("language", ["English", "Traditional_Chinese", "Simplified_Chinese", "Japanese"])
def test_every_page_fits_the_smallest_window(window, qapp, language):
    window.switch_language(language)
    window.show()
    window.resize(*MINIMUM_SIZE)
    for key in PAGE_KEYS:
        window.api_testka_widget.show_page(key)
        qapp.processEvents()
        assert window.size().toTuple() == MINIMUM_SIZE, key
    assert isinstance(window.centralWidget(), QtWidgets.QWidget)
