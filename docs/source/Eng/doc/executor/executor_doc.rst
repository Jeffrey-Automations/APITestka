========================
Scripting with Executor
========================

The Executor enables JSON keyword-driven testing, where test actions are defined
as JSON arrays and executed programmatically.

JSON Keyword-Driven Testing
----------------------------

Create a JSON file (e.g., ``test_actions.json``):

.. code-block:: json

   {
       "api_testka": [
           ["AT_test_api_method", {
               "http_method": "get",
               "test_url": "http://httpbin.org/get",
               "result_check_dict": {"status_code": 200}
           }],
           ["AT_test_api_method", {
               "http_method": "post",
               "test_url": "http://httpbin.org/post",
               "params": {"task": "new task"},
               "result_check_dict": {"status_code": 200}
           }]
       ]
   }

Cleaning up: ``teardown``
-------------------------

.. code-block:: json

   {
       "api_testka": [
           ["AT_test_api_method", {"http_method": "post", "test_url": "{{base}}/items", "json": {"name": "a"},
                                   "extract": {"item": "json.id"}}]
       ],
       "teardown": [
           ["AT_test_api_method", {"http_method": "delete", "test_url": "{{base}}/items/{{item}}"}]
       ]
   }

The ``teardown`` actions run last and in the order they are written, even when an action before them failed or the run
was interrupted. A failure there fails the run too. ``--tag`` does not leave them out, unless it selects nothing.

Executing JSON Files via Python
-------------------------------

.. code-block:: python

   from je_api_testka import execute_action, read_action_json

   execute_action(read_action_json("test_actions.json"))

Executing a Directory of JSON Files
------------------------------------

.. code-block:: python

   from je_api_testka import execute_files, get_dir_files_as_list

   execute_files(get_dir_files_as_list("path/to/json_dir"))

Adding Custom Commands
----------------------

.. code-block:: python

   from je_api_testka import add_command_to_executor, execute_action

   def my_custom_function(url):
       print(f"Custom test on: {url}")

   add_command_to_executor({"my_test": my_custom_function})

   execute_action([
       ["my_test", ["http://example.com"]]
   ])

Built-in Executor Commands
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Command
     - Description
   * - ``AT_test_api_method``
     - Test API with requests backend
   * - ``AT_test_api_method_httpx``
     - Test API with httpx sync backend
   * - ``AT_delegate_async_httpx``
     - Test API with httpx async backend (run synchronously)
   * - ``AT_generate_html``
     - Generate HTML report data
   * - ``AT_generate_html_report``
     - Generate HTML report file
   * - ``AT_generate_json``
     - Generate JSON report data
   * - ``AT_generate_json_report``
     - Generate JSON report file
   * - ``AT_generate_xml``
     - Generate XML report data
   * - ``AT_generate_xml_report``
     - Generate XML report file
   * - ``AT_execute_action``
     - Execute nested action list
   * - ``AT_execute_files``
     - Execute actions from multiple files
   * - ``AT_add_package_to_executor``
     - Dynamically load a package into executor
   * - ``AT_add_package_to_callback_executor``
     - Dynamically load a package into callback executor
   * - ``AT_flask_mock_server_add_router``
     - Add route to mock server
   * - ``AT_start_flask_mock_server``
     - Start mock server

Package Gate
------------

``AT_add_package_to_executor`` and ``AT_add_package_to_callback_executor`` import a Python
package and register its members as commands, so an action file (or a socket client) that can
name ``os`` or ``subprocess`` can run anything. The gate is closed: a package loads only when the
person who runs the actions allows it, together with its submodules:

.. code-block:: python

   from je_api_testka import executor

   executor.allow_packages("my_helpers")

.. code-block:: bash

   apitestka run tests/ --allow-package my_helpers
   APITESTKA_ALLOWED_PACKAGES=my_helpers,other python -m je_api_testka -e tests.json

The environment variable is read when the package is imported, and works for every way to start
(``python -m je_api_testka``, the socket server, the MCP server). None of the three is an action command,
so an action file cannot open its own gate. A refused package is not imported; the refusal is recorded as an
``APITesterExecuteException`` in the action's result.
``executor.set_allow_arbitrary_packages(True)`` lets every package through.

Earlier releases loaded any package with a ``DeprecationWarning``. An action file that relies on
that needs one of the settings above.

Options On An Action
--------------------

These keys sit next to the command's own arguments and never reach the command:

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/items/{{id}}",
     "extract": {"name": "json.data.name", "etag": "headers.ETag"},
     "retry": {"max_attempts": 5, "initial_delay_seconds": 1},
     "id": "item", "depends_on": ["login"], "tags": ["smoke"]
   }]

``{{name}}``
   Filled from the variable store in request, auth, assertion and webhook commands. ``{{user.id}}`` and
   ``{{items[0]}}`` reach into a variable. A string that is only one placeholder keeps the variable's type,
   so ``{"id": "{{id}}"}`` sends a number when ``id`` is one. An undefined variable, or one without a value inside
   a longer text, fails the action before anything is sent.
``render_variables``
   ``false`` sends placeholders as they are written. ``true`` fills them for a command added with
   ``add_command_to_executor``. Mock, template and nested-action commands keep theirs by default.
``extract``
   Variables to set from the result, by the paths ``result_check_dict`` takes. For a command that is not a
   request, ``result`` is its whole return value. A path that is missing fails the action. When the action fails,
   the variables it was to set are removed.
``retry``
   A number of attempts, or an object with ``max_attempts``, ``initial_delay_seconds``, ``backoff_factor``,
   ``max_delay_seconds`` and ``jitter``. An action that raises, or whose request is recorded as failed, runs again;
   only the last attempt counts. A mistake in the action itself is not repeated. The commands that run other
   actions refuse ``retry``: put it on the inner actions.

An option that a command declares as a parameter of its own stays an argument of that command.
