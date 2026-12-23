==========
User Guide
==========

APITestka tests APIs from JSON files, from Python or from a window. This is a test that signs in and uses the token:

.. code-block:: json

   {"api_testka": [
     ["AT_test_api_method", {"http_method": "post", "test_url": "{{base}}/login",
                             "json": {"user": "ann", "password": "{{password}}"},
                             "extract": {"token": "json.token"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/orders",
                             "headers": {"Authorization": "Bearer {{token}}"},
                             "result_check_dict": {"status_code": 200, "json.orders": {"$length": 2}}}]
   ]}

.. code-block:: bash

   apitestka run orders.json --env staging.json --report html:orders

Begin with :doc:`Installation <doc/installation/installation_doc>` and the :doc:`Quick Start <doc/quick_start/quick_start_doc>`. The :doc:`Tutorial <doc/getting_started/getting_started_doc>` builds a whole test suite
against a mock server on your own machine.

.. rubric:: What it does

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Area
     - Contents
   * - Requests
     - :doc:`HTTP <doc/http/http_doc>` with ``requests`` or ``httpx`` (sync, async, HTTP/2), :doc:`GraphQL, WebSocket, Server-Sent Events and gRPC <doc/protocols/protocols_doc>`
   * - Action files
     - :doc:`Tests as JSON <doc/executor/executor_doc>` with :doc:`variables and data files <doc/data_layer/data_layer_doc>`, :doc:`checks <doc/assertion/assertion_doc>`, retries, teardown, :doc:`tags and dependencies <doc/runner/runner_doc>`, checked before they run
   * - Where they run
     - :doc:`Command line <doc/cli/cli_doc>`, :doc:`pytest <doc/pytest/pytest_doc>`, :doc:`a window <doc/gui/gui_doc>`, :doc:`CI <doc/ci/ci_doc>`, or :doc:`Claude <doc/mcp/mcp_doc>` over MCP
   * - Reports
     - :doc:`HTML, JSON, XML, JUnit, Allure, Markdown and a badge <doc/report/report_doc>`, with secrets masked, and trends over many runs
   * - Without the real server
     - :doc:`Mock server <doc/mock_server/mock_server_doc>` for HTTP, WebSocket and gRPC, and :doc:`recordings <doc/connection/connection_doc>` of real answers
   * - Specifications
     - :doc:`Import <doc/importing/importing_doc>` OpenAPI, Postman, HAR and cURL; :doc:`compare tests with OpenAPI <doc/spec_loop/spec_loop_doc>`; :doc:`consumer contracts <doc/contract/contract_doc>`
   * - Security
     - :doc:`Sign-in helpers, header, CORS, rate limit and SSRF checks <doc/security_advanced/security_advanced_doc>`

.. toctree::
   :maxdepth: 1
   :caption: Start

   doc/installation/installation_doc
   doc/quick_start/quick_start_doc
   doc/getting_started/getting_started_doc

.. toctree::
   :maxdepth: 1
   :caption: Writing tests

   doc/executor/executor_doc
   doc/assertion/assertion_doc
   doc/data_layer/data_layer_doc
   doc/runner/runner_doc
   doc/pytest/pytest_doc
   doc/project/project_doc
   doc/commands/commands_doc

.. toctree::
   :maxdepth: 1
   :caption: Requests

   doc/http/http_doc
   doc/protocols/protocols_doc
   doc/connection/connection_doc
   doc/importing/importing_doc

.. toctree::
   :maxdepth: 1
   :caption: Running

   doc/cli/cli_doc
   doc/ci/ci_doc
   doc/gui/gui_doc
   doc/configuration/configuration_doc

.. toctree::
   :maxdepth: 1
   :caption: Results

   doc/test_record/test_record_doc
   doc/report/report_doc

.. toctree::
   :maxdepth: 1
   :caption: Servers and specifications

   doc/mock_server/mock_server_doc
   doc/spec_loop/spec_loop_doc
   doc/diff/diff_doc
   doc/contract/contract_doc

.. toctree::
   :maxdepth: 1
   :caption: Security

   doc/security_advanced/security_advanced_doc
   doc/socket_server/socket_server_doc

.. toctree::
   :maxdepth: 1
   :caption: Extending

   doc/integrations/integrations_doc
   doc/callback/callback_doc
   doc/mcp/mcp_doc
   doc/ai/ai_doc

.. toctree::
   :maxdepth: 1
   :caption: Help

   doc/troubleshooting/troubleshooting_doc
