=========
CLI Usage
=========

APITestka provides a full command-line interface for CI/CD integration.

Commands
--------

Execute a single JSON action file:

.. code-block:: bash

   python -m je_api_testka -e test_actions.json

Execute all JSON files in a directory:

.. code-block:: bash

   python -m je_api_testka -d path/to/json_dir

Execute a JSON string directly:

.. code-block:: bash

   python -m je_api_testka --execute_str '[["AT_test_api_method", {"http_method": "get", "test_url": "http://httpbin.org/get"}]]'

Create a new project with templates:

.. code-block:: bash

   python -m je_api_testka -c MyProject

CLI Flags
---------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Flag
     - Description
   * - ``-e``, ``--execute_file``
     - Execute a single JSON action file
   * - ``-d``, ``--execute_dir``
     - Execute all JSON files in a directory
   * - ``--execute_str``
     - Execute a JSON string directly
   * - ``-c``, ``--create_project``
     - Create a project directory with template files

Exit Status
-----------

``python -m je_api_testka`` with ``-e``, ``-d`` or ``--execute_str``, and ``apitestka run``, exit with
status 1 when an action raised or a request was recorded as failed, and print
``N action(s) failed``. A failed action does not stop the list: the remaining actions run first.
The other subcommands that run action files (``openapi --run``, ``contract``, ``spec check``,
``trend``) keep their own exit statuses.

Running Under TestPioneer
-------------------------

TestPioneer starts a runner with ``TEST_PIONEER_ARTIFACT_DIR`` set to the directory that run's
output belongs in. A report asked for under a relative name (HTML, JSON, XML, JUnit, Markdown,
Allure, badge) is then written below that directory, and the folders it needs are created. An
absolute name, and a name that would leave the directory, are used as given. Without the variable
nothing changes.

Subcommand CLI
--------------

The ``apitestka`` command (installed with the package) groups the everyday tasks:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Subcommand
     - Description
   * - ``run PATH``
     - Execute an action JSON file or every JSON file in a directory (options below)
   * - ``create PATH``
     - Scaffold a project directory
   * - ``mock [--host] [--port] [--config]``
     - Start the Flask mock server; ``--config`` adds WebSocket and gRPC endpoints (see Mock Server)
   * - ``import INPUT OUTPUT [--format auto|openapi|postman] [--base-url URL] [--profile FILE]``
     - Convert an OpenAPI 3 document (JSON or YAML) or a Postman collection into action JSON
   * - ``repl``
     - Interactive JSON-action REPL
   * - ``summary [NAME]``
     - Print the counts and the last failures of the report written with ``--report json:NAME``
   * - ``scaffold URL OUTPUT [--method]``
     - Write a starter action JSON for one URL
   * - ``completion SHELL``
     - Print a completion script for bash, zsh, fish or PowerShell
   * - ``mcp``
     - Run the MCP server over stdio
   * - ``openapi``
     - Infer an OpenAPI document from recorded traffic (below)
   * - ``contract record|verify|compare``
     - Record, verify and compare Pact-style consumer contracts (see Contract Testing)
   * - ``generate-tests SPEC [-o OUT] [--ai noop|anthropic] [--model] [--effort]``
     - Write test actions for an OpenAPI document (see Pluggable AI Backend)
   * - ``load convert|run``
     - Convert or run APITestka requests as a LoadDensity load test (see Integrations)
   * - ``trend record|check|report``
     - Record per-endpoint latencies, check the latest run for anomalies (exit 1), write the HTML trend report
   * - ``spec check SPEC``
     - Check the committed OpenAPI document against the tests: drift, coverage, missing tests (see Test-as-Spec Loop)

Options of ``run``
------------------

.. code-block:: bash

   apitestka run tests/ --env envs/dev.json --var user=ann --tag smoke --parallel 8 --report junit:junit.xml

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Option
     - Description
   * - ``--env FILE``
     - Load an environment profile first; repeatable, a later file wins
   * - ``--var NAME=VALUE``
     - Set one variable, over the profiles; repeatable
   * - ``--tag TAG``
     - Run only actions with this tag, and what they ``depends_on``; repeatable
   * - ``--include-untagged``
     - With ``--tag``, also run the actions without tags
   * - ``--parallel N``
     - Send up to N independent requests at the same time
   * - ``--report FORMAT:PATH``
     - Write a report after the run: ``html``, ``json``, ``xml``, ``junit``, ``markdown`` or ``allure``; repeatable
   * - ``--cassette FILE``
     - Answer HTTP requests from this recording and record what it does not hold (see Connection Layer)
   * - ``--cassette-mode MODE``
     - ``auto`` (default), ``replay``: never use the network, ``record``: send everything again
   * - ``--dns HOST=ADDRESS``
     - Connect to this address for the host; repeatable
   * - ``--show-secrets``
     - Do not mask passwords, tokens and cookies in the reports.
   * - ``--allow-package NAME``
     - Let ``AT_add_package_to_executor`` load this package; repeatable (see Package Gate)

With ``--parallel``, a request waits for the actions it ``depends_on`` and for the request whose ``extract``
sets a variable it uses. Any other command (loading a profile, starting a mock, writing a report) runs alone,
in its place.

Each failure is printed to stderr. The exit status is 0 when everything passed, 1 when something failed or a
report could not be written, and 2 when there was nothing to run: a missing path, a profile that cannot be
loaded, or a tag no action has.

Checking action files
---------------------

``apitestka validate`` finds the mistakes in action files without sending anything:

.. code-block:: bash

   apitestka validate tests/ --env envs/dev.json --var user=ann
   apitestka validate tests/login.json --json      # for a tool
   apitestka validate tests/ --strict              # fail on warnings too

.. code-block:: text

   tests/login.json: api_testka[2]: AT_test_api_method has no option 'result_check_dit', did you mean result_check_dict?
   tests/login.json: api_testka[3]: the variable tokn is not set before this action, did you mean token?

It checks command and option names, required options, HTTP methods, URLs, ``extract``, ``retry``, the operators in
``result_check_dict``, ``id`` and ``depends_on``, and that every variable is set by something that runs before it. The
files of a directory are checked in the order they run, and variables carry over. ``--env`` and ``--var`` take what the
run will get; only the names count, so the secrets a profile refers to need not be there.

What depends on Python code it cannot see, such as a command from a package, is a warning. The exit status is 0
without errors, 1 with errors and 2 when there was nothing to check. In Python, ``check_document`` from
``je_api_testka.validation`` also knows the commands you have added.

``apitestka validate --schema -o apitestka.schema.json`` writes a JSON Schema with which an editor completes commands
and options. In VS Code:

.. code-block:: json

   {"json.schemas": [{"fileMatch": ["*.apitestka.json"], "url": "./apitestka.schema.json"}]}

Inferring an OpenAPI document
-----------------------------

``apitestka openapi`` builds an OpenAPI 3.1 document from successful requests. Give it saved
JSON success reports (the ``<name>_success.json`` file from ``generate_json_report``), action
files to run first, or both; each option can be repeated.

.. code-block:: bash

   apitestka openapi --report run_success.json -o openapi.json
   apitestka openapi --run tests/ --title "Shop API" --api-version 2.0

Without ``-o`` the document is printed to stdout. The command exits with 2 when no source is
given or a ``--run`` path does not exist, and with 1 (writing nothing) when no successful
record was found.

Action files in pytest
----------------------

The package installs a pytest plugin that collects every file whose name ends in ``.apitestka.json`` as one test,
next to the tests written in Python:

.. code-block:: bash

   pytest tests/ --apitestka-env envs/dev.json
   pytest tests/login.apitestka.json

.. code-block:: ini

   [pytest]
   apitestka_env = envs/base.json

* The test fails with one line per failed action or request, and also when the file holds no action or cannot be read.
* Profiles from ``apitestka_env`` are loaded first (paths relative to the ini file), then those of
  ``--apitestka-env``, which can be repeated.
* The test record starts empty and is cleared afterwards, and variables go back to what they were, so files do not
  depend on each other. Variables set in ``conftest.py`` are visible.
* A mock server, cassette or DNS override that a file switches on stays on until something switches it off.
* Reports come from pytest, for example with ``--junitxml``.
