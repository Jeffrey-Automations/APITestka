"""Tests for the style sheets and palettes."""
from __future__ import annotations

from pathlib import Path

import pytest

from je_api_testka.gui.theme import THEMES, build_palette, build_stylesheet, draw_pictures, resolve_theme

READABLE = 4.5
TEXT_ON = (("text", "window"), ("text", "surface"), ("text", "raised"), ("text", "selection"), ("muted", "window"),
           ("muted", "surface"), ("muted", "raised"), ("muted", "sidebar"), ("accent_text", "accent"),
           ("accent_text", "accent_hover"), ("success", "window"), ("redirect", "window"), ("client_error", "window"),
           ("server_error", "window"), ("text", "success_surface"), ("text", "error_surface"), ("text", "info_surface"))


def _luminance(colour: str) -> float:
    channels = [int(colour[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(first: str, second: str) -> float:
    dark, light = sorted((_luminance(first), _luminance(second)))
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize("name", THEMES)
def test_text_is_readable(name):
    colours = THEMES[name]
    low = {pair: round(_contrast(getattr(colours, pair[0]), getattr(colours, pair[1])), 2) for pair in TEXT_ON}
    assert {pair: value for pair, value in low.items() if value < READABLE} == {}


@pytest.mark.parametrize("name", THEMES)
def test_a_stylesheet_is_complete(name):
    sheet = build_stylesheet(name, {"arrow": "a.png", "check": "c.png"})
    assert THEMES[name].accent in sheet
    assert THEMES[name].window in sheet
    assert 'url("a.png")' in sheet
    assert 'url("c.png")' in sheet
    assert "{{" not in sheet
    assert "QListWidget#sidebar" in sheet


def test_theme_names():
    with pytest.raises(ValueError, match="sepia"):
        build_stylesheet("sepia")
    assert resolve_theme("dark") == "dark"


def test_pictures_and_palette(qapp, tmp_path):
    for name in THEMES:
        paths = draw_pictures(name, str(tmp_path))
        assert set(paths) == {"arrow", "check"}
        assert all(Path(path).stat().st_size for path in paths.values())
    assert build_palette("dark").window().color().name() == THEMES["dark"].window
    assert resolve_theme("system") in THEMES
