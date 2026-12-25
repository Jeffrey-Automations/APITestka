============
Action Files
============

An action file is JSON: a list of actions that run from top to bottom. It needs no Python, can be
:doc:`checked before it runs <../cli/cli_doc>`, and works on the command line, in pytest, in the GUI and through the MCP server.

Format
------

.. code-block:: json

   {
     "api_testka": [
       ["AT_set_variable", ["base", "https://httpbin.org"]],
       ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/get"}]
     ],
     "teardown": [
       ["AT_clear_variables"]
     ]
   }

An action is ``[command]``, ``[command, {arguments by name}]`` or ``[command, [arguments in order]]``. The commands are listed in
:doc:`Command reference <../commands/commands_doc>`. A file can also be just the list, without ``teardown``.

An action that fails does not stop the file. The rest still runs, and the run ends as failed.

Options of every action
-----------------------

These keys stand next to the arguments and never reach the command:

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/items/{{id}}",
     "extract": {"name": "json.data.name", "etag": "headers.ETag"},
     "retry": {"max_attempts": 5, "initial_delay_seconds": 1},
     "id": "item", "depends_on": ["login"], "tags": ["smoke"]
   }]

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - Option
     - Meaning
   * - ``extract``
     - Variables to set from the result
   * - ``retry``
     - How often to try, and how long to wait between
   * - ``render_variables``
     - Whether ``{{name}}`` is filled in
   * - ``id``, ``depends_on``
     - Order of actions that run at the same time, see :doc:`Order, tags and parallel runs <../runner/runner_doc>`
   * - ``tags``
     - Labels for ``apitestka run --tag``
   * - ``profiles``
     - Which kinds of run include the action, see :doc:`One file, three kinds of run <../integrations/integrations_doc>`

An option that a command has as a parameter of its own stays an argument of that command.

Variables
~~~~~~~~~

``{{name}}`` is filled in request, auth, assertion and webhook commands. ``{{user.id}}`` and ``{{items[0]}}`` reach into a
variable. A string that is only one placeholder keeps the type of the variable, so ``{"id": "{{id}}"}`` sends a number when
``id`` is one.

A variable that is not defined fails the action before anything is sent. ``"render_variables": false`` sends placeholders as
they are written; ``true`` fills them for a command of your own. Mock and template commands and commands that run other
actions keep theirs, because they are meant for later.

Where variables come from is in :doc:`Variables and data <../data_layer/data_layer_doc>`.

``extract``
~~~~~~~~~~~

The paths are those of :doc:`result_check_dict <../assertion/assertion_doc>`: ``json.data.id``, ``headers.ETag``, ``cookies.session``, ``$.items[*].id``.
For a command that is not a request, ``result`` is its whole return value:

.. code-block:: json

   ["AT_fake_email", {"extract": {"email": "result"}}]

A path that is not there fails the action. When an action fails, the variables it was to set are removed, so nothing after
it uses an old value.

``retry``
~~~~~~~~~

A number of attempts, or an object with ``max_attempts``, ``initial_delay_seconds``, ``backoff_factor``, ``max_delay_seconds`` and
``jitter``. An action that raises, or whose request fails, runs again; only the last attempt counts. A mistake in the action
itself is not repeated. Commands that run other actions refuse ``retry``: put it on the inner actions.

This polls until a job is done:

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/jobs/{{job}}",
     "result_check_dict": {"json.state": "done"},
     "retry": {"max_attempts": 10, "initial_delay_seconds": 2, "backoff_factor": 1}
   }]

Cleaning up
-----------

The actions in ``teardown`` run last and in order, also when an action before them failed or the run was interrupted, and can
use what was extracted. A failure there fails the run too. ``--tag`` does not leave them out, unless it selects nothing.

Running from Python
-------------------

.. code-block:: python

   from je_api_testka import execute_action, execute_files, get_dir_files_as_list, read_action_json

   execute_action(read_action_json("shop.json"))
   execute_files(get_dir_files_as_list("tests"))

Both return the result of every action by its text. An action that raised has its exception there; a request that failed has
``None`` and is in the :doc:`test record <../test_record/test_record_doc>`.

Your own commands
-----------------

.. code-block:: python

   from je_api_testka import add_command_to_executor, execute_action


   def order_total(prices: list) -> float:
       return sum(prices)


   add_command_to_executor({"order_total": order_total})
   execute_action([["order_total", {"prices": [1.5, 2.0], "extract": {"total": "result"}}]])

An exception fails the action. ``"render_variables": true`` on the action fills placeholders for it.

Package gate
------------

``AT_add_package_to_executor`` imports a Python package and makes its functions commands. A file that could load ``os`` or
``subprocess`` could run any program, so the gate is closed: a package loads, with its submodules, only when the person who
runs the actions allows it.

.. code-block:: bash

   apitestka run tests/ --allow-package my_helpers
   APITESTKA_ALLOWED_PACKAGES=my_helpers,other python -m je_api_testka -e tests.json

.. code-block:: python

   from je_api_testka import executor

   executor.allow_packages("my_helpers")

The environment variable works for every way to start, the socket server and the MCP server included. None of the three is
an action command, so an action file cannot open its own gate. A refused package is not imported and the action fails.
``executor.set_allow_arbitrary_packages(True)`` lets every package through; use it only for files you wrote yourself.

Once the package is allowed, its functions are commands named after it:

.. code-block:: json

   [
     ["AT_add_package_to_executor", {"package": "my_helpers"}],
     ["my_helpers_make_order", {"items": 3}]
   ]
