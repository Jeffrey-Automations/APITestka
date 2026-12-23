"""
Standalone APITestka window: the embeddable widget plus View, Language and Theme menus.

Run with ``python -m je_api_testka.gui.main_window``.
"""
from __future__ import annotations

import sys
from typing import Optional

from PySide6.QtCore import QSettings, Qt, QTemporaryDir
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QGuiApplication
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu

from je_api_testka.gui.env_manager_model import EnvManagerModel
from je_api_testka.gui.history_panel import HistoryPanelModel
from je_api_testka.gui.language_wrapper.multi_language_wrapper import language_wrapper
from je_api_testka.gui.main_widget import APITestkaWidget
from je_api_testka.gui.pages.mock_page import stop_mocks
from je_api_testka.gui.theme import (
    THEME_DARK,
    THEME_LIGHT,
    THEME_SYSTEM,
    build_palette,
    build_stylesheet,
    draw_pictures,
    resolve_theme,
)
from je_api_testka.gui.widgets import tr

LANGUAGES = (("English", "menu_language_english"), ("Traditional_Chinese", "menu_language_traditional_chinese"),
             ("Simplified_Chinese", "menu_language_simplified_chinese"), ("Japanese", "menu_language_japanese"))
THEME_CHOICES = ((THEME_SYSTEM, "menu_theme_system"), (THEME_LIGHT, "menu_theme_light"),
                 (THEME_DARK, "menu_theme_dark"))
DEFAULT_SIZE = (1280, 840)
MINIMUM_SIZE = (900, 560)
_THEME_KEY, _LANGUAGE_KEY, _GEOMETRY_KEY = "theme", "language", "geometry"


class APITestkaUI(QMainWindow):
    """
    Main window; switching the language rebuilds the widget, switching the theme restyles it.

    The request history and the environments belong to the window, so a rebuild keeps them.

    :param settings: where theme, language and window size are kept between starts; nothing is kept without it.
        Requests, environments and records are never written there, because they can hold credentials.
    """

    def __init__(self, theme: str = THEME_SYSTEM, settings: Optional[QSettings] = None) -> None:
        super().__init__()
        self.settings = settings
        self._pictures = QTemporaryDir()
        self.theme = self._saved(_THEME_KEY, theme, [value for value, _key in THEME_CHOICES])
        if settings is not None:
            language_wrapper.reset_language(
                self._saved(_LANGUAGE_KEY, language_wrapper.language, [value for value, _key in LANGUAGES]))
        if sys.platform in ("win32", "cygwin", "msys"):
            from ctypes import windll  # Windows only: group the taskbar icon under this app
            windll.shell32.SetCurrentProcessExplicitAppUserModelID(tr("application_name"))
        self.setMinimumSize(*MINIMUM_SIZE)
        self.resize(*DEFAULT_SIZE)
        if settings is not None and settings.value(_GEOMETRY_KEY) is not None:
            self.restoreGeometry(settings.value(_GEOMETRY_KEY))
        self.history = HistoryPanelModel()
        self.environments = EnvManagerModel()
        self.api_testka_widget: Optional[APITestkaWidget] = None
        self.apply_theme(self.theme)
        self._rebuild()
        self.api_testka_widget.focus_url()
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._on_system_theme)

    def _saved(self, key: str, default: str, allowed: list) -> str:
        value = self.settings.value(key) if self.settings is not None else None
        return value if value in allowed else default

    def _save(self, key: str, value: object) -> None:
        if self.settings is not None:
            self.settings.setValue(key, value)

    def _rebuild(self) -> None:
        session = self.api_testka_widget.session() if self.api_testka_widget is not None else None
        self.setWindowTitle(tr("application_name"))
        self.api_testka_widget = APITestkaWidget(history=self.history, environments=self.environments)
        if session is not None:
            self.api_testka_widget.restore(session)
        self.setCentralWidget(self.api_testka_widget)
        self.menuBar().clear()
        view = self.menuBar().addMenu(tr("menu_view"))
        self.log_action = QAction(tr("show_log"), view, checkable=True)
        self.log_action.setChecked(self.api_testka_widget.log_button.isChecked())
        self.log_action.toggled.connect(self.api_testka_widget.log_button.setChecked)
        self.api_testka_widget.log_toggled.connect(self.log_action.setChecked)
        view.addAction(self.log_action)
        self._add_choice_menu(tr("menu_language"), LANGUAGES, language_wrapper.language, self.switch_language)
        self._add_choice_menu(tr("menu_theme"), THEME_CHOICES, self.theme, self.apply_theme)

    def _add_choice_menu(self, title: str, choices: tuple, current: str, handler) -> QMenu:
        menu = self.menuBar().addMenu(title)
        group = QActionGroup(menu)
        for value, key in choices:
            action = QAction(tr(key), menu, checkable=True)
            action.setChecked(value == current)
            action.triggered.connect(lambda _checked=False, chosen=value: handler(chosen))
            group.addAction(action)
            menu.addAction(action)
        return menu

    def switch_language(self, language: str) -> None:
        """Switch the interface language and rebuild the pages in it."""
        language_wrapper.reset_language(language)
        self._save(_LANGUAGE_KEY, language)
        self._rebuild()

    def apply_theme(self, theme: str) -> None:
        """Apply ``system``, ``light`` or ``dark``."""
        self.theme = theme
        self._save(_THEME_KEY, theme)
        name = resolve_theme(theme)
        self.setPalette(build_palette(name))
        self.setStyleSheet(build_stylesheet(name, draw_pictures(name, self._pictures.path())))

    def _on_system_theme(self, _scheme: Qt.ColorScheme) -> None:
        if self.theme == THEME_SYSTEM:
            self.apply_theme(THEME_SYSTEM)

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt's name
        """Keep the window's size and place, and free the mock server's port."""
        self._save(_GEOMETRY_KEY, self.saveGeometry())
        stop_mocks()
        super().closeEvent(event)


def main() -> int:
    """Start the standalone GUI."""
    app = QApplication.instance() or QApplication(sys.argv)
    # The same look on every platform; the style sheet does the rest.
    app.setStyle("Fusion")
    window = APITestkaUI(settings=QSettings("APITestka", "GUI"))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
