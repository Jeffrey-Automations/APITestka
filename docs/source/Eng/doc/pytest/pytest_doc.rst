======
pytest
======

Installing the package adds a pytest plugin. There is nothing to configure.

Action files as tests
---------------------

Every file whose name ends in ``.apitestka.json`` is one test, next to the tests written in Python:

.. code-block:: bash

   pytest tests/ --apitestka-env envs/dev.json
   pytest tests/login.apitestka.json

.. code-block:: ini

   [pytest]
   apitestka_env = envs/base.json

* The test fails with one line per failed action or request, and also when the file has no action or cannot be read.
* Profiles from ``apitestka_env`` are loaded first (paths relative to the ini file), then those of ``--apitestka-env``, which can
  be repeated.
* The record starts empty, and variables go back to what they were, so files do not depend on each other. Variables set in
  ``conftest.py`` are visible.
* A mock server, cassette or DNS override that a file switches on stays on until something switches it off.

Fixtures
--------

.. list-table::
   :header-rows: 1
   :widths: 27 73

   * - Fixture
     - What it gives the test
   * - ``apitestka_record``
     - The :doc:`test record <../test_record/test_record_doc>`, emptied after the test
   * - ``apitestka_clean_record``
     - An empty record before and after the test
   * - ``apitestka_mock_server``
     - A :doc:`mock server <../mock_server/mock_server_doc>` on a free port of ``127.0.0.1`` until the test ends

.. code-block:: python

   from je_api_testka import test_api_method_requests


   def test_item(apitestka_mock_server, apitestka_record):
       apitestka_mock_server.add_router({"/items/7": lambda: {"id": 7}}, methods=["GET"])
       url = f"http://127.0.0.1:{apitestka_mock_server.port}/items/7"
       test_api_method_requests("get", url, result_check_dict={"status_code": 200, "json.id": 7})
       assert not apitestka_record.error_record_list

Add every route before the first request. A failed request does not raise, so assert on the record as above, or on the
result being something other than ``None``.

Reports
-------

Reports come from pytest, for example with ``--junitxml=junit.xml``.
