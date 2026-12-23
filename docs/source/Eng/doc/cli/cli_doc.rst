============
Command Line
============

.. code-block:: bash

   apitestka --help
   apitestka run --help

.. list-table::
   :header-rows: 1
   :widths: 44 56

   * - Command
     - What it does
   * - ``apitestka run PATH``
     - Run an action file, or every JSON file below a folder
   * - ``apitestka validate PATH...``
     - Find mistakes in action files without sending anything
   * - ``apitestka import INPUT OUTPUT``
     - Turn an OpenAPI document or a Postman collection into an action file, see :doc:`Importing <../importing/importing_doc>`
   * - ``apitestka scaffold URL OUTPUT``
     - Write a first action file for one URL; ``--method`` sets the method
   * - ``apitestka create PATH``
     - Write a :doc:`project folder <../project/project_doc>` with examples
   * - ``apitestka mock``
     - Serve a :doc:`mock server <../mock_server/mock_server_doc>`: ``--host``, ``--port``, ``--config``
   * - ``apitestka summary NAME``
     - Print the counts and the last failures of the report written with ``--report json:NAME``
   * - ``apitestka openapi``
     - Describe recorded requests as OpenAPI, see :doc:`OpenAPI and tests <../spec_loop/spec_loop_doc>`
   * - ``apitestka spec check SPEC``
     - Compare an OpenAPI document with the tests
   * - ``apitestka generate-tests SPEC``
     - Write actions for every operation of a document, see :doc:`AI backend <../ai/ai_doc>`
   * - ``apitestka contract record``, ``verify``, ``compare``
     - :doc:`Consumer contracts <../contract/contract_doc>`
   * - ``apitestka trend record``, ``check``, ``report``
     - Response times over several runs, see :doc:`Reports <../report/report_doc>`
   * - ``apitestka load convert``, ``run``
     - :doc:`Load tests <../integrations/integrations_doc>` with LoadDensity
   * - ``apitestka profile check``, ``functional``, ``load``, ``synthetic``
     - Run one file as :doc:`functional test, load test or monitor <../integrations/integrations_doc>`, or only check it
   * - ``apitestka repl``
     - Type actions and see their results, one JSON action per line
   * - ``apitestka mcp``
     - The :doc:`MCP server <../mcp/mcp_doc>`
   * - ``apitestka completion SHELL``
     - A completion script for ``bash``, ``zsh``, ``fish`` or ``powershell``

``apitestka run``
-----------------

.. code-block:: bash

   apitestka run tests/ --env envs/dev.json --var user=ann --tag smoke --parallel 8 --report junit:junit.xml

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - Option
     - Meaning
   * - ``--env FILE``
     - Load an :doc:`environment profile <../data_layer/data_layer_doc>` first; repeatable, a later one wins
   * - ``--var NAME=VALUE``
     - Set one variable, over the profiles; repeatable
   * - ``--tag TAG``
     - Only actions with this :doc:`tag <../runner/runner_doc>`, and what they depend on; repeatable
   * - ``--include-untagged``
     - With ``--tag``, also actions without tags
   * - ``--parallel N``
     - Send up to N independent requests at the same time
   * - ``--report FORMAT:PATH``
     - Write a :doc:`report <../report/report_doc>`: ``html``, ``json``, ``xml``, ``junit``, ``markdown`` or ``allure``; repeatable
   * - ``--show-secrets``
     - Do not mask passwords, tokens and cookies in the reports
   * - ``--cassette FILE``
     - Answer HTTP requests from this :doc:`recording <../connection/connection_doc>`, and record what it does not hold
   * - ``--cassette-mode MODE``
     - ``auto`` (default); ``replay`` never uses the network; ``record`` sends everything again
   * - ``--dns HOST=ADDRESS``
     - Connect to this address for the host; repeatable
   * - ``--allow-package NAME``
     - Let :doc:`AT_add_package_to_executor <../executor/executor_doc>` load this package; repeatable

Each failure is one line on stderr. The exit status is 0 when everything passed, 1 when something failed or a report could not
be written, and 2 when there was nothing to run: no such path, a profile that cannot be loaded, or a tag that no action has.

Reports are written into folders that exist. The files of a folder and its subfolders run in the order of their paths, and variables
carry over; to run files independently of each other, use :doc:`pytest <../pytest/pytest_doc>`.

``apitestka validate``
----------------------

.. code-block:: bash

   apitestka validate tests/ --env envs/dev.json --var user=ann
   apitestka validate tests/login.json --json      # for a tool
   apitestka validate tests/ --strict              # fail on warnings too

.. code-block:: text

   tests/login.json: api_testka[2]: AT_test_api_method has no option 'result_check_dit', did you mean result_check_dict?
   tests/login.json: api_testka[3]: the variable tokn is not set before this action, did you mean token?

It checks command and option names, required options, HTTP methods, URLs, ``extract``, ``retry``, the operators in
``result_check_dict``, ``id`` and ``depends_on``, and that something sets every variable before it is used. Files are checked in the
order they run. ``--env`` and ``--var`` take what the run will get; only the names count, so the secrets of a profile need not be
there, and ``--var token`` without a value is enough.

What depends on Python code it cannot see, such as a command from a package, is a warning. The exit status is 0 without
errors, 1 with errors, 2 when there was nothing to check.

Completion in your editor
~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   apitestka validate --schema -o apitestka.schema.json

writes a JSON Schema of action files. In VS Code, add to the settings:

.. code-block:: json

   {"json.schemas": [{"fileMatch": ["*.apitestka.json"], "url": "./apitestka.schema.json"}]}

From Python
~~~~~~~~~~~

.. code-block:: python

   from je_api_testka.validation import check_document

   for problem in check_document([["AT_test_api_method", {"http_method": "get"}]], variables=["base"]):
       print(problem.level, problem.where, problem.message)

It also knows the commands you added with ``add_command_to_executor``.

``python -m je_api_testka``
---------------------------

The older form runs files without any of the options above:

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Option
     - Meaning
   * - ``-e FILE``, ``--execute_file FILE``
     - Run one action file
   * - ``-d FOLDER``, ``--execute_dir FOLDER``
     - Run every JSON file below a folder
   * - ``--execute_str JSON``
     - Run actions given as text
   * - ``-c PATH``, ``--create_project PATH``
     - Write a project folder

It exits with 1 and prints ``N action(s) failed`` when something failed.
