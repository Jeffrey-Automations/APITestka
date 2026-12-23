"""Fixtures of the widget tests; Qt is imported only when one of them is used."""
from __future__ import annotations

import time

import pytest

from je_api_testka.data.variable_store import variable_store

WAIT_SECONDS = 20


@pytest.fixture
def variables():
    """The shared variable store, emptied before and after."""
    variable_store.clear()
    yield variable_store
    variable_store.clear()


@pytest.fixture(scope="session")
def qapp():
    """The one QApplication."""
    from .qt import QtWidgets
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def settle(qapp):
    """Return a function that waits until a page's background work is done and shown."""
    def _settle(page) -> None:
        deadline = time.monotonic() + WAIT_SECONDS
        while page._tasks:
            assert time.monotonic() < deadline, "the page's task did not end"
            qapp.processEvents()
            time.sleep(0.01)
        qapp.processEvents()
    return _settle


@pytest.fixture
def widget(qapp, variables):
    """The embeddable widget, as PyBreeze creates it."""
    from je_api_testka.gui.main_widget import APITestkaWidget
    created = APITestkaWidget()
    yield created
    created.deleteLater()
    qapp.processEvents()


@pytest.fixture
def window(qapp, variables):
    """The standalone window in the light theme, without stored settings."""
    from je_api_testka.gui.language_wrapper.multi_language_wrapper import language_wrapper
    from je_api_testka.gui.main_window import APITestkaUI
    created = APITestkaUI(theme="light")
    yield created
    language_wrapper.reset_language("English")
    created.close()
    created.deleteLater()
    qapp.processEvents()
