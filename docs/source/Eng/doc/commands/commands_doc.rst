=================
Command Reference
=================

Every command an :doc:`action file <../executor/executor_doc>` can use. Arguments are those of the Python function behind the command;
``apitestka validate`` checks their names, and ``apitestka validate --schema`` lets an editor complete them.

Requests
--------

.. list-table::
   :header-rows: 1
   :widths: 31 69

   * - Command
     - What it does
   * - ``AT_test_api_method``
     - HTTP request on ``requests``, see :doc:`HTTP requests <../http/http_doc>`
   * - ``AT_test_api_method_httpx``
     - HTTP request on ``httpx``
   * - ``AT_delegate_async_httpx``
     - HTTP request on async ``httpx``, HTTP/2 included
   * - ``AT_test_api_method_graphql``
     - GraphQL query or mutation, see :doc:`Other protocols <../protocols/protocols_doc>`
   * - ``AT_test_api_method_websocket``
     - Send WebSocket messages and collect the replies
   * - ``AT_test_api_method_sse``
     - Read Server-Sent Events
   * - ``AT_test_api_method_grpc``
     - Unary or server-streaming gRPC call

Variables and data
------------------

.. list-table::
   :header-rows: 1
   :widths: 43 57

   * - Command
     - What it does
   * - ``AT_set_variable``, ``AT_get_variable``
     - Set or read one variable, see :doc:`Variables and data <../data_layer/data_layer_doc>`
   * - ``AT_clear_variables``
     - Remove every variable
   * - ``AT_load_env_profile``
     - Load an environment profile
   * - ``AT_extract_and_store``
     - Keep a value from a payload you give it
   * - ``AT_render_template``
     - Fill the placeholders of a payload
   * - ``AT_for_each_row``
     - Run actions once per row of data
   * - ``AT_fake_uuid``, ``AT_fake_word``, ``AT_fake_email``
     - Random values
   * - ``AT_generate_fake_payload``
     - A value that fits a JSON Schema

Checks
------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Command
     - What it does
   * - ``AT_check_json_schema``, ``AT_check_jsonpath``
     - Check any payload, see :doc:`Checks <../assertion/assertion_doc>`
   * - ``AT_assert_snapshot``
     - Compare a payload with a stored one
   * - ``AT_assert_sla``
     - Limit the response times of the run
   * - ``AT_diff_payloads``
     - Differences between two payloads, see :doc:`Comparing <../diff/diff_doc>`

Running actions
---------------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - Command
     - What it does
   * - ``AT_execute_action``, ``AT_execute_files``
     - Run a list of actions, or action files
   * - ``AT_run_actions_parallel``
     - Start every action of a list at once, see :doc:`Order, tags and parallel runs <../runner/runner_doc>`
   * - ``AT_filter_actions_by_tag``, ``AT_order_actions``
     - Select or sort a list of actions
   * - ``AT_add_package_to_executor``
     - Make the functions of an allowed package commands, see :doc:`Package gate <../executor/executor_doc>`
   * - ``AT_add_package_to_callback_executor``
     - The same for the :doc:`callback executor <../callback/callback_doc>`

Connection
----------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - Command
     - What it does
   * - ``AT_use_cassette``, ``AT_stop_cassette``
     - Record and replay HTTP requests, see :doc:`Connection <../connection/connection_doc>`
   * - ``AT_cassette_lookup``, ``AT_cassette_record``
     - Read or write one entry of a cassette file
   * - ``AT_set_dns_override``, ``AT_clear_dns_override``
     - Connect to another address for a host

Mock servers
------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Command
     - What it does
   * - ``AT_start_flask_mock_server``
     - Serve the HTTP mock; blocks until it ends, see :doc:`Mock server <../mock_server/mock_server_doc>`
   * - ``AT_flask_mock_server_add_router``
     - Add a route that calls a function; for Python only
   * - ``AT_mock_add_template_route``
     - Add a route with a fixed or templated body
   * - ``AT_mock_add_dynamic_route``
     - Add a route answered by the rules of the dynamic router
   * - ``AT_mock_add_webhook``
     - Add a route that keeps what it receives
   * - ``AT_mock_add_proxy``
     - Add a proxy that records and replays
   * - ``AT_mock_load_openapi``
     - Add every operation of an OpenAPI document
   * - ``AT_mock_start_websocket_server``, ``AT_mock_stop_websocket_server``
     - Start and stop the WebSocket mock
   * - ``AT_mock_websocket_received``
     - What a WebSocket route received
   * - ``AT_mock_start_grpc_server``, ``AT_mock_stop_grpc_server``
     - Start and stop the gRPC mock
   * - ``AT_mock_grpc_received``
     - What a gRPC method received

Reports and trends
------------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Command
     - What it does
   * - ``AT_generate_html_report``, ``AT_generate_json_report``, ``AT_generate_xml_report``
     - Write a report, see :doc:`Reports <../report/report_doc>`
   * - ``AT_generate_junit_report``, ``AT_generate_allure_report``, ``AT_generate_markdown_report``
     - Write a report for other tools
   * - ``AT_generate_html``, ``AT_generate_json``, ``AT_generate_xml``, ``AT_render_markdown``
     - Return the content instead of writing it
   * - ``AT_generate_badge``
     - Write a shields.io badge
   * - ``AT_diff_runs``
     - What failed or recovered between two saved JSON reports
   * - ``AT_record_current_run``, ``AT_list_trend_rows``
     - Store and list the counts of runs
   * - ``AT_record_endpoint_latencies``
     - Store the response times of the run per endpoint
   * - ``AT_detect_latency_anomalies``, ``AT_assert_no_latency_anomalies``
     - Compare the last run with those before it
   * - ``AT_generate_trend_report``
     - Write the trends as HTML
   * - ``AT_enable_tracing``, ``AT_disable_tracing``
     - OpenTelemetry spans for requests

OpenAPI and contracts
---------------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Command
     - What it does
   * - ``AT_records_to_openapi``, ``AT_export_openapi``
     - Describe the recorded requests as OpenAPI, see :doc:`OpenAPI and tests <../spec_loop/spec_loop_doc>`
   * - ``AT_infer_schema``
     - JSON Schema of a sample
   * - ``AT_check_spec_against_tests``
     - Compare a document with what the tests did
   * - ``AT_generate_tests_from_openapi``
     - Actions for every operation of a document
   * - ``AT_diff_openapi_specs``, ``AT_openapi_changelog``
     - Differences between two documents
   * - ``AT_write_contract``, ``AT_verify_contract``, ``AT_check_contract_against_openapi``
     - :doc:`Consumer contracts <../contract/contract_doc>`

Importing, notifying, load
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - Command
     - What it does
   * - ``AT_curl_to_action``, ``AT_convert_har``
     - Turn a cURL command or a HAR file into actions, see :doc:`Importing <../importing/importing_doc>`
   * - ``AT_notify_via_webhook``, ``AT_post_pr_comment``
     - Write to a chat or a pull request, see :doc:`Notifications and load tests <../integrations/integrations_doc>`
   * - ``AT_write_load_test``, ``AT_run_load_test``
     - Run requests as a LoadDensity load test
   * - ``AT_select_ai_backend``, ``AT_classify_failures``
     - Choose the :doc:`AI backend <../ai/ai_doc>`; sort failures by cause

Security
--------

.. list-table::
   :header-rows: 1
   :widths: 43 57

   * - Command
     - What it does
   * - ``AT_basic_auth_header``, ``AT_bearer_token_header``
     - An ``Authorization`` header, see :doc:`Security <../security_advanced/security_advanced_doc>`
   * - ``AT_fetch_oauth2_token``
     - Ask a token endpoint for a token
   * - ``AT_build_jwt``, ``AT_aws_sigv4_headers``
     - Sign a JWT or an AWS request
   * - ``AT_scan_security_headers``, ``AT_cors_preflight``
     - Look for missing headers and open CORS rules
   * - ``AT_probe_rate_limit``, ``AT_probe_ssrf``
     - Send probes to a server you may test
   * - ``AT_fuzz_string_inputs``
     - Strings that often break input handling
   * - ``AT_run_pip_audit``
     - Known vulnerabilities of the installed packages
