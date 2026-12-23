"""
Light and dark themes for the standalone GUI window.

The themes are plain Qt style sheets and a matching ``QPalette``, both built from a small set of colours, so no
theme package is needed. :class:`~je_api_testka.gui.main_window.APITestkaUI` applies one; an application that
embeds :class:`APITestkaWidget` keeps its own style. Widgets opt into accents through object names (``#sidebar``,
``#pageTitle``, ``#notice``) and dynamic properties: ``role`` (``primary``, ``quiet``, ``muted``, ``heading``),
``status`` for badges and ``level`` for notices.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Dict, Mapping, Optional

if TYPE_CHECKING:
    from PySide6.QtGui import QPalette

THEME_SYSTEM: str = "system"
THEME_LIGHT: str = "light"
THEME_DARK: str = "dark"
#: Size, four times what is shown so that it stays sharp on a scaled display, and the points of the line.
_MARKS = {"arrow": ((40, 24), ((0.15, 0.2), (0.5, 0.8), (0.85, 0.2))),
          "check": ((56, 56), ((0.2, 0.52), (0.42, 0.74), (0.8, 0.28)))}
_LINE_WIDTH: int = 6


@dataclass(frozen=True)
class Palette:
    """Colours one theme is built from; every text colour has a contrast of at least 4.5 on its background."""

    window: str
    surface: str
    raised: str
    border: str
    text: str
    muted: str
    accent: str
    accent_hover: str
    accent_text: str
    sidebar: str
    selection: str
    success: str
    success_surface: str
    redirect: str
    client_error: str
    server_error: str
    error_surface: str
    info_surface: str


THEMES: Dict[str, Palette] = {
    THEME_LIGHT: Palette(window="#f6f8fa", surface="#ffffff", raised="#eef1f5", border="#d0d7de",
                         text="#1f2328", muted="#59636e", accent="#0969da", accent_hover="#0757b5",
                         accent_text="#ffffff", sidebar="#eaeef2", selection="#cfe6fb",
                         success="#1a7f37", success_surface="#dafbe1", redirect="#8a5d00",
                         client_error="#a84300", server_error="#cf222e", error_surface="#ffebe9",
                         info_surface="#ddf4ff"),
    THEME_DARK: Palette(window="#0d1117", surface="#161b22", raised="#21262d", border="#3d444d",
                        text="#e6edf3", muted="#9198a1", accent="#4493f8", accent_hover="#6cb0ff",
                        accent_text="#0d1117", sidebar="#010409", selection="#1f3a5f",
                        success="#3fb950", success_surface="#12261e", redirect="#d29922",
                        client_error="#f0883e", server_error="#ff7b72", error_surface="#2d1618",
                        info_surface="#121d2f"),
}

_STYLESHEET = """
QWidget {{ background: {window}; color: {text}; font-size: 10pt; }}
QToolTip {{ background: {surface}; color: {text}; border: 1px solid {border}; padding: 4px; }}
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QListWidget, QTableWidget {{
    background: {surface}; border: 1px solid {border}; border-radius: 6px; padding: 4px 6px;
    selection-background-color: {selection}; selection-color: {text};
}}
QTableWidget {{ padding: 0; gridline-color: {border}; alternate-background-color: {window}; }}
QTableWidget::item {{ padding: 2px 6px; }}
QTableWidget::item:selected, QListWidget::item:selected {{ background: {selection}; color: {text}; }}
QTableWidget QLineEdit {{ border-radius: 0; padding: 0 4px; }}
QTableWidget QComboBox {{ border: none; border-radius: 0; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QListWidget:focus,
QTableWidget:focus, QPushButton:focus {{ border: 1px solid {accent}; }}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{ color: {muted}; background: {window}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox::down-arrow {{ image: url("{arrow}"); width: 10px; height: 6px; margin-right: 8px; }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ width: 0; border: none; }}
QComboBox QAbstractItemView {{ background: {surface}; border: 1px solid {border};
    selection-background-color: {selection}; selection-color: {text}; }}
QCheckBox {{ spacing: 6px; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {muted}; border-radius: 3px;
    background: {surface}; }}
QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; image: url("{check}"); }}
QCheckBox::indicator:hover, QCheckBox::indicator:focus {{ border-color: {text}; }}
QCheckBox::indicator:disabled {{ border-color: {border}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle {{ background: {border}; border-radius: 5px; }}
QScrollBar::handle:vertical {{ min-height: 32px; }}
QScrollBar::handle:horizontal {{ min-width: 32px; }}
QScrollBar::handle:hover {{ background: {muted}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QPushButton {{ background: {raised}; border: 1px solid {border}; border-radius: 6px; padding: 5px 14px; }}
QPushButton:hover {{ border-color: {accent}; }}
QPushButton:pressed, QPushButton:checked {{ background: {selection}; }}
QPushButton:disabled {{ color: {muted}; border-color: {border}; }}
QPushButton[role="primary"] {{ background: {accent}; color: {accent_text}; border-color: {accent};
    font-weight: 600; }}
QPushButton[role="primary"]:hover, QPushButton[role="primary"]:focus {{ background: {accent_hover};
    border-color: {text}; }}
QPushButton[role="primary"]:disabled {{ background: {raised}; color: {muted}; border-color: {border}; }}
QPushButton[role="quiet"] {{ background: transparent; border-color: transparent; padding: 4px 8px; }}
QPushButton[role="quiet"]:hover, QPushButton[role="quiet"]:focus {{ border-color: {accent}; }}
QGroupBox {{ border: 1px solid {border}; border-radius: 8px; margin-top: 14px; padding: 12px 10px 10px 10px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {muted}; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {border}; }}
QTabBar::tab {{ background: transparent; padding: 6px 12px; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ border-bottom: 2px solid {accent}; color: {text}; }}
QTabBar::tab:!selected {{ color: {muted}; }}
QTabBar::tab:hover, QTabBar::tab:focus {{ color: {accent}; }}
QHeaderView::section {{ background: {raised}; border: none; border-bottom: 1px solid {border}; padding: 4px 6px; }}
QProgressBar {{ background: transparent; border: none; }}
QProgressBar::chunk {{ background: {accent}; }}
QWidget#sidebarPanel, QWidget#sidebarPanel QLabel {{ background: {sidebar}; }}
QListWidget::item {{ padding: 3px 4px; }}
QListWidget#sidebar {{ background: {sidebar}; border: 1px solid transparent; padding: 2px; outline: 0; }}
QListWidget#sidebar:focus {{ border-color: {accent}; }}
QListWidget#sidebar::item {{ padding: 6px 10px; border-radius: 6px; margin: 1px 2px; }}
QListWidget#sidebar::item:selected {{ background: {selection}; color: {text}; }}
QListWidget#sidebar::item:hover:!selected:enabled {{ background: {raised}; }}
QListWidget#sidebar::item:disabled {{ color: {muted}; padding: 12px 10px 2px 10px; }}
QLabel#pageTitle {{ font-size: 15pt; font-weight: 600; }}
QLabel[role="muted"] {{ color: {muted}; }}
QLabel[role="heading"] {{ font-weight: 600; }}
QLabel[status] {{ font-weight: 600; }}
QLabel[status="success"] {{ color: {success}; }}
QLabel[status="redirect"] {{ color: {redirect}; }}
QLabel[status="client-error"] {{ color: {client_error}; }}
QLabel[status="server-error"] {{ color: {server_error}; }}
QFrame#notice {{ border: 1px solid {border}; border-radius: 6px; background: {info_surface}; }}
QFrame#notice[level="success"] {{ background: {success_surface}; border-color: {success}; }}
QFrame#notice[level="error"] {{ background: {error_surface}; border-color: {server_error}; }}
QFrame#notice QLabel, QFrame#notice QPushButton {{ background: transparent; }}
QSplitter::handle {{ background: transparent; }}
QSplitter::handle:horizontal {{ width: 8px; }}
QSplitter::handle:vertical {{ height: 8px; }}
QSplitter::handle:hover {{ background: {border}; }}
QMenuBar, QMenu {{ background: {surface}; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {selection}; color: {text}; }}
QPlainTextEdit#console {{ font-family: Consolas, "Cascadia Mono", Menlo, monospace; font-size: 9pt; }}
"""


def _theme(name: str) -> Palette:
    try:
        return THEMES[name]
    except KeyError as error:
        raise ValueError(f"unknown theme {name!r}; expected one of {sorted(THEMES)}") from error


def build_stylesheet(name: str, pictures: Optional[Mapping[str, str]] = None) -> str:
    """Return the style sheet of theme ``name`` (``light`` or ``dark``); ``pictures`` are from :func:`draw_pictures`."""
    return _STYLESHEET.format(**{"arrow": "", "check": "", **(pictures or {})}, **_theme(name).__dict__)


def draw_pictures(name: str, folder: str) -> Dict[str, str]:
    """Draw the marks a style sheet can only take from files, in the colours of ``name``, and return their paths."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPainter, QPen, QPixmap

    colours, paths = _theme(name), {}
    for mark, colour in (("arrow", colours.muted), ("check", colours.accent_text)):
        (width, height), points = _MARKS[mark]
        picture = QPixmap(width, height)
        picture.fill(Qt.GlobalColor.transparent)
        painter = QPainter(picture)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(colour), _LINE_WIDTH, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline([QPointF(x * width, y * height) for x, y in points])
        painter.end()
        path = Path(folder) / f"{mark}-{name}.png"
        picture.save(str(path))
        paths[mark] = path.as_posix()
    return paths


def build_palette(name: str) -> QPalette:
    """Return the palette of theme ``name``, for what a style sheet does not reach (check marks, placeholders)."""
    from PySide6.QtGui import QColor, QPalette

    colours = _theme(name)
    palette = QPalette()
    for role, colour in (("Window", colours.window), ("WindowText", colours.text), ("Base", colours.surface),
                         ("AlternateBase", colours.window), ("Text", colours.text), ("Button", colours.raised),
                         ("ButtonText", colours.text), ("Highlight", colours.accent), ("Link", colours.accent),
                         ("HighlightedText", colours.accent_text), ("PlaceholderText", colours.muted),
                         ("Accent", colours.accent)):
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(colour))
    return palette


def system_theme() -> str:
    """Return ``dark`` when the platform reports a dark colour scheme, else ``light``."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication

    scheme = QGuiApplication.styleHints().colorScheme()
    return THEME_DARK if scheme == Qt.ColorScheme.Dark else THEME_LIGHT


def resolve_theme(name: str) -> str:
    """Turn ``system`` into ``light`` or ``dark``; other names pass through."""
    return system_theme() if name == THEME_SYSTEM else name
