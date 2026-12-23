==========
MCP Server
==========

The MCP server lets Claude Code, or any other client of the
`Model Context Protocol <https://modelcontextprotocol.io/>`__, write, check and run API tests.

.. code-block:: bash

   pip install "je_api_testka[mcp]"
   claude mcp add apitestka -- apitestka-mcp

Other clients start the command ``apitestka-mcp`` over stdio. For a project, put this into ``.mcp.json`` in its root:

.. code-block:: json

   {
     "mcpServers": {
       "apitestka": {"command": "apitestka-mcp"}
     }
   }

``apitestka mcp`` and ``python -m je_api_testka.mcp_server`` start the same server.

Tools
-----

.. list-table::
   :header-rows: 1
   :widths: 31 69

   * - Tool
     - What it does
   * - ``apitestka_validate_actions``
     - Find mistakes in an action list without sending anything
   * - ``apitestka_run_action``
     - Run an action list
   * - ``apitestka_test_api``
     - Send one HTTP request
   * - ``apitestka_curl_to_action``
     - Turn a cURL command into an action
   * - ``apitestka_har_import``
     - Turn a HAR file into actions
   * - ``apitestka_get_records``
     - The requests that passed and failed so far
   * - ``apitestka_clear_records``
     - Empty the record
   * - ``apitestka_render_markdown``
     - The record as a Markdown report
   * - ``apitestka_records_to_openapi``
     - The record, or saved reports (``report_paths``), as an OpenAPI document
   * - ``apitestka_check_spec``
     - Compare the record or saved reports with a document (``spec_path``, ``min_coverage``)
   * - ``apitestka_verify_contract``
     - Replay a contract against a running provider (``contract_path``, ``base_url``)
   * - ``apitestka_compare_contract``
     - Compare a contract with an OpenAPI document (``contract_path``, ``openapi_path``)

The last three return their report as JSON, with ``ok`` set to ``false`` when the check fails. An answer that starts with ``error:``
means that the check could not be made, for example because a file is missing.

Limits
------

The client can send any request this machine can send. The :doc:`package gate <../executor/executor_doc>` is closed here too, unless
``APITESTKA_ALLOWED_PACKAGES`` was set before the server started.

From Python
-----------

.. code-block:: python

   from je_api_testka.mcp_server import dispatch_tool

   dispatch_tool("apitestka_run_action", {"actions": [["AT_fake_uuid"]]})
   dispatch_tool("apitestka_render_markdown", {})
