"""
Pytest fixtures for APITestka, and the collection of ``*.apitestka.json`` action files.

Register the plugin via ``pytest_plugins = ["je_api_testka.pytest_plugin"]`` in
``conftest.py`` (or distribute it as an entry point).
"""
from __future__ import annotations

import threading
from collections.abc import Iterator
from typing import Any, List, Optional

import pytest
from werkzeug.serving import make_server

from je_api_testka.pytest_plugin.action_files import (  # noqa: F401 - hooks of this plugin
    pytest_addoption,
    pytest_collect_file,
)
from je_api_testka.utils.mock_server.flask_mock_server import FlaskMockServer
from je_api_testka.utils.test_record.test_record_class import test_record_instance

DEFAULT_FIXTURE_HOST: str = "127.0.0.1"
ANY_FREE_PORT: int = 0
PACKAGE_PREFIX: str = "je_api_testka."


@pytest.hookimpl(tryfirst=True)
def pytest_pycollect_makeitem(collector: pytest.Collector, name: str, obj: Any) -> Optional[List[pytest.Item]]:
    """
    Keep what a test module imports from this package from being collected as a test.

    The request functions are called ``test_api_method_*``, so pytest takes an imported one for a test and
    fails on its parameters.
    """
    del collector, name  # the hook passes them; only where the object comes from counts
    module = getattr(obj, "__module__", None)
    return [] if isinstance(module, str) and module.startswith(PACKAGE_PREFIX) else None


@pytest.fixture
def apitestka_record():
    """Yield the global test record instance and clear it after the test."""
    yield test_record_instance
    test_record_instance.clean_record()


@pytest.fixture
def apitestka_clean_record():
    """Clear the global test record before and after the test."""
    test_record_instance.clean_record()
    yield
    test_record_instance.clean_record()


@pytest.fixture
def apitestka_mock_server() -> Iterator[FlaskMockServer]:
    """
    Serve a fresh ``FlaskMockServer`` on a free port of 127.0.0.1 until the test ends.

    It already accepts connections when the test starts. Unlike ``start_in_background`` it adds no index
    page, so a test can register ``/`` itself. Add every route before the first request.
    """
    server = FlaskMockServer(DEFAULT_FIXTURE_HOST, ANY_FREE_PORT)
    listener = make_server(server.host, server.port, server.app, threaded=True)
    server.port = listener.server_port
    thread = threading.Thread(target=listener.serve_forever, name="apitestka-fixture-mock", daemon=True)
    thread.start()
    try:
        yield server
    finally:
        listener.shutdown()
        thread.join()
        listener.server_close()
