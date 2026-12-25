"""Import QtWidgets for the widget tests, and keep the pages testable without a screen."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.environ.get("APITESTKA_REQUIRE_QT"):
    # CI sets this, so a missing Qt system library fails the run instead of skipping these tests.
    from PySide6 import QtWidgets
else:
    # Locally, a machine without Qt's system libraries (e.g. libEGL) skips rather than fails.
    QtWidgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)

__all__ = ["QtWidgets"]
