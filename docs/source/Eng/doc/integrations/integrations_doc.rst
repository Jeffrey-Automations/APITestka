============
Integrations
============

Notifications
-------------

``notify_via_webhook`` POSTs a markdown summary to Slack, Microsoft Teams,
or Discord using each platform's incoming-webhook schema.

.. code-block:: python

   from je_api_testka.integrations import notify_via_webhook

   notify_via_webhook("https://hooks.slack.invalid/...", summary="...", platform="slack")
   notify_via_webhook("https://teams.invalid/...", summary="...", platform="teams")
   notify_via_webhook("https://discord.invalid/...", summary="...", platform="discord")

GitHub PR comment
-----------------

.. code-block:: python

   from je_api_testka.integrations import build_pr_comment_body, post_pr_comment

   post_pr_comment(
       repo="acme/widget",
       pr_number=42,
       token="<gha-token>",
       body=build_pr_comment_body(title="run #99"),
   )

cURL → action
-------------

Shell-quote-aware parser for ``-X``, ``-H``, ``-d`` / ``--data``.

.. code-block:: python

   from je_api_testka.integrations import curl_to_action

   action = curl_to_action(
       "curl -X POST https://api/x -H 'Content-Type: application/json' -d '{\"a\":1}'"
   )
   # ["AT_test_api_method", {"http_method": "post", "test_url": "https://api/x",
   #                         "headers": {...}, "json": {"a": 1}}]

Every importer on this page returns actions in the ``[command, kwargs]`` form, so
``execute_action`` runs the result as it is. A JSON body (object or array) is sent as
``json``; any other body as ``data``.

HAR import
----------

Convert a browser HAR archive (DevTools / Charles / mitmproxy) into an
action list ready for the executor.

.. code-block:: python

   from je_api_testka.integrations import convert_har

   actions = convert_har("traffic.har")

OpenAPI / Postman import
------------------------

.. code-block:: python

   from je_api_testka.cli.import_specs import convert_spec_file

   convert_spec_file("openapi.json", spec_format="openapi")
   convert_spec_file("collection.json", spec_format="postman")

The ``apitestka import`` CLI subcommand wraps this for shell users.

Each OpenAPI operation becomes one request that expects the lowest documented 2xx status. Path parameters, required
query and header parameters and the JSON body are filled from the document's examples, defaults or schema types.
``--base-url`` (``base_url``) replaces the document's server; ``'{{base}}'`` leaves it to a variable:

.. code-block:: bash

   apitestka import openapi.json actions.json --base-url '{{base}}'
   apitestka run actions.json --var base=http://localhost:8000

Load testing with LoadDensity
-----------------------------

The same requests can run as a load test on LoadDensity (``je_load_density``, Locust). Request actions
(``AT_test_api_method``, ``AT_test_api_method_httpx``) or recorded traffic become LoadDensity HTTP tasks:
URL, method, ``params``, ``headers``, ``cookies``, ``json``, ``data``, ``timeout``, ``allow_redirects``
and ``verify`` carry over, and ``result_check_dict["status_code"]`` becomes a ``status_code`` assertion.
Other actions and relative URLs are left out and listed in ``LoadPlan.skipped``.

.. code-block:: python

   from je_api_testka.integrations.load_density import LoadProfile, actions_to_load_plan, build_load_test
   from je_api_testka.integrations.load_density_runner import LoadThresholds, run_load_test

   plan = actions_to_load_plan(actions)
   load_test = build_load_test(plan.tasks, LoadProfile(user_count=20, spawn_rate=5, test_time=30))
   result = run_load_test(load_test, LoadThresholds(max_failure_rate=0.01, max_p95_ms=500))
   result.ok, result.problems, result.summary

``run_load_test`` writes the action file and starts ``python -m je_load_density --execute_file`` in its own
process, so LoadDensity's gevent patching never reaches APITestka. ``je_load_density`` must be installed for
that interpreter (``python=``, the current one by default). LoadDensity exits with 0 even when an action
fails, so the run is judged from the summary it writes: no summary, fewer than ``min_requests`` requests,
a failure rate above ``max_failure_rate`` or a p95 above ``max_p95_ms`` fails it.

.. code-block:: bash

   apitestka load convert --actions smoke.json -o load.json --users 20 --time 30
   apitestka load run --actions smoke.json --time 30 --max-failure-rate 0.01 --max-p95-ms 500
   apitestka load run --report run_success.json --python /opt/ld/bin/python --json

.. code-block:: json

   ["AT_run_load_test", {"action_file": "smoke.json", "profile": {"user_count": 20, "test_time": 30},
                         "thresholds": {"max_failure_rate": 0.01, "max_p95_ms": 500}}]

One script, three kinds of run
------------------------------

An action file with ``execution_profiles`` runs as a functional test, as a
load test or as a monitor. The requests and their checks are written once:

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {"id": "login", "http_method": "post", "test_url": "{{base}}/login",
                               "json": {"user": "ann"}, "result_check_dict": {"status_code": 201},
                               "extract": {"token": "json.token"}}],
       ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me",
                               "headers": {"Authorization": "Bearer {{token}}"},
                               "result_check_dict": {"status_code": 200, "json.name": "ann"}}],
       ["AT_generate_html_report", {"html_file_name": "smoke", "profiles": ["functional"]}]
     ],
     "execution_profiles": {
       "functional": {},
       "load": {"engine": "asyncio", "user_count": 20, "spawn_rate": 5, "test_time": 30,
                "sla": {"max_failure_rate": 0, "max_p95_ms": 200}},
       "synthetic": {"interval_seconds": 60, "failure_threshold": 2, "recovery_threshold": 1}
     }
   }

.. code-block:: bash

   apitestka profile check smoke.json --var base=http://localhost:8000       # sends nothing
   apitestka profile functional smoke.json --var base=http://localhost:8000
   apitestka profile load smoke.json --env envs/dev.json --python /opt/ld/bin/python
   apitestka profile synthetic smoke.json --env envs/prod.json               # until interrupted

- **functional** runs the steps once. Any failed step or request fails the run. Option: ``workers``.
- **load** converts the steps and runs them on LoadDensity, judged by ``sla`` (``max_failure_rate``, ``max_p95_ms``,
  ``min_requests``). The other options are those of ``apitestka load run``: ``engine`` (``locust`` or ``asyncio``), ``user``,
  ``user_count``, ``spawn_rate``, ``test_time`` and ``mode``.
- **synthetic** repeats the functional check with WebRunner's monitor (``pip install je_web_runner``); it never puts
  load on the target. Each check prints a JSON line, and so does each change of state: red after
  ``failure_threshold`` failures in a row, green after ``recovery_threshold`` passes.

A step runs under every profile unless ``profiles`` names the ones it belongs to. Before anything is sent the
script is checked, and every problem is listed with its step (exit status 2). Under load, each part of a step
needs a LoadDensity counterpart; nothing is left out silently:

- Checks: a literal or ``$eq`` on ``status_code``, ``json`` paths and ``headers.<name>``, and ``$contains`` / ``$not_contains`` on ``text``.
- ``extract`` reads the same places, and each virtual user has its own values. They are text under load, so one
  cannot stand alone in a ``json`` body or in a check, where its type matters.
- ``retry``, uploads and commands other than requests, ``AT_set_variable`` and ``AT_load_env_profile`` have none.
- On the Locust engine, a step with another check or an ``extract`` also needs a ``status_code`` check.

``extract`` under load needs a LoadDensity release later than 0.0.86. From Python: ``je_api_testka.profiles``
(``prepare_run``, ``run_functional``, ``run_load``, ``monitor``).

Executor commands
-----------------

* ``AT_notify_via_webhook``
* ``AT_post_pr_comment``
* ``AT_curl_to_action``
* ``AT_convert_har``
* ``AT_write_load_test``
* ``AT_run_load_test``
