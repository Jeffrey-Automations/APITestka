"""Colour JSON names, texts, numbers and ``{{variables}}`` in the editors and the response viewer."""
from __future__ import annotations

import re

from PySide6.QtGui import QColor, QPalette, QSyntaxHighlighter, QTextCharFormat, QTextDocument

_VARIABLE = r"\{\{[^{}]*\}\}"
_TOKENS = re.compile(r'(?P<name>"(?:[^"\\]|\\.)*"(?=\s*:))|(?P<text>"(?:[^"\\]|\\.)*")'
                     r"|(?P<number>-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b|\btrue\b|\bfalse\b|\bnull\b)")
_VARIABLES = re.compile(_VARIABLE)
_LIGHT = {"name": "#0550ae", "text": "#0a5c2b", "number": "#953800", "variable": "#8250df"}
_DARK = {"name": "#79c0ff", "text": "#7ee787", "number": "#ffa657", "variable": "#d2a8ff"}
_HALF_LIGHTNESS: int = 128
#: Longer lines stay plain: colouring a minified megabyte would block the window.
_LONGEST_LINE: int = 20000


class JsonHighlighter(QSyntaxHighlighter):
    """Follows the palette, so the same editor reads well in the light and the dark theme."""

    def __init__(self, document: QTextDocument, palette: QPalette) -> None:
        super().__init__(document)
        self._formats = self._build_formats(palette)

    @staticmethod
    def _build_formats(palette: QPalette) -> dict:
        dark = palette.color(QPalette.ColorRole.Base).lightness() < _HALF_LIGHTNESS
        formats = {}
        for kind, colour in (_DARK if dark else _LIGHT).items():
            formats[kind] = QTextCharFormat()
            formats[kind].setForeground(QColor(colour))
        return formats

    def use_palette(self, palette: QPalette) -> None:
        """Switch the colours after a theme change."""
        self._formats = self._build_formats(palette)
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:  # noqa: N802 - Qt's name
        """Colour one line."""
        if len(text) > _LONGEST_LINE:
            return
        for match in _TOKENS.finditer(text):
            self.setFormat(match.start(), match.end() - match.start(), self._formats[match.lastgroup])
        for match in _VARIABLES.finditer(text):
            self.setFormat(match.start(), match.end() - match.start(), self._formats["variable"])
