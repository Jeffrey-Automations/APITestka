============================
Notifications and Load Tests
============================

Slack, Teams, Discord
---------------------

.. code-block:: python

   from je_api_testka.integrations import notify_via_webhook

   notify_via_webhook("https://hooks.slack.invalid/...", summary="12 passed, 1 failed", platform="slack")

``platform`` is ``slack``, ``teams`` or ``discord``; ``summary`` is Markdown. In an action file, read the address from a
:doc:`profile <../data_layer/data_layer_doc>`, because whoever knows it can write to your channel:

.. code-block:: json

   ["AT_notify_via_webhook", {"webhook_url": "{{webhook}}", "summary": "12 passed, 1 failed", "platform": "teams"}]

GitHub pull request
-------------------

.. code-block:: python

   import os

   from je_api_testka.integrations import build_pr_comment_body, post_pr_comment

   post_pr_comment(
       repo="acme/widget",
       pr_number=42,
       token=os.environ["GITHUB_TOKEN"],
       body=build_pr_comment_body(title="API tests"),
   )

Without ``body``, the comment is the Markdown report of the :doc:`test record <../test_record/test_record_doc>`.

Load tests with LoadDensity
---------------------------

The requests you test with can also be sent by many users at once, by
`LoadDensity <https://github.com/Jeffrey-Automations/LoadDensity>`__ (Locust):

.. code-block:: bash

   pip install je_load_density
   apitestka load run --actions smoke.json --users 20 --spawn-rate 5 --time 30 \
       --max-failure-rate 0.01 --max-p95-ms 500
   apitestka load run --report run_success.json --time 60
   apitestka load convert --actions smoke.json -o load.json --users 20 --time 30

``--actions`` takes an action file, ``--report`` the requests of a saved report. ``run`` exits with 1 when there were fewer requests than
``--min-requests``, or the failure rate or the 95th percentile is above its limit. ``convert`` only writes the file for
LoadDensity.

``AT_test_api_method`` and ``AT_test_api_method_httpx`` become LoadDensity tasks. URL, method, ``params``, ``headers``, ``cookies``, ``json``,
``data``, ``timeout``, ``allow_redirects`` and ``verify`` carry over, and ``result_check_dict["status_code"]`` becomes a check of the status.
Other actions and relative URLs are left out and listed.

LoadDensity runs in a process of its own, ``python -m je_load_density --execute_file``, so its patches never reach your tests.
``--python`` names another interpreter that has it. It exits with 0 even when an action fails, so the run is judged by the
summary it writes.

In an action file (``AT_write_load_test`` only writes the file):

.. code-block:: json

   ["AT_run_load_test", {"action_file": "smoke.json", "profile": {"user_count": 20, "test_time": 30},
                         "thresholds": {"max_failure_rate": 0.01, "max_p95_ms": 500}}]

In Python:

.. code-block:: python

   from je_api_testka import read_action_json
   from je_api_testka.integrations.load_density import LoadProfile, actions_to_load_plan, build_load_test
   from je_api_testka.integrations.load_density_runner import LoadThresholds, run_load_test

   plan = actions_to_load_plan(read_action_json("smoke.json"))
   plan.skipped                                               # what was left out, and why
   load_test = build_load_test(plan.tasks, LoadProfile(user_count=20, spawn_rate=5, test_time=30))
   result = run_load_test(load_test, LoadThresholds(max_failure_rate=0.01, max_p95_ms=500))
   result.ok, result.problems, result.summary

One file, three kinds of run
----------------------------

An action file with ``execution_profiles`` runs as functional test, load test or monitor. The requests and their checks are
written once:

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

   apitestka profile check smoke.json --var base=http://localhost:8000
   apitestka profile functional smoke.json --var base=http://localhost:8000
   apitestka profile load smoke.json --env envs/dev.json --python /opt/ld/bin/python
   apitestka profile synthetic smoke.json --env envs/prod.json

.. list-table::
   :header-rows: 1
   :widths: 16 84

   * - Profile
     - What it does
   * - ``functional``
     - Runs the actions once. A failed action or request fails the run. Option: ``workers``
   * - ``load``
     - Converts the actions and runs them on LoadDensity. ``sla`` holds the limits: ``max_failure_rate``, ``max_p95_ms``,
       ``min_requests``. The other options are ``engine`` (``locust`` or ``asyncio``), ``user``, ``user_count``, ``spawn_rate``,
       ``test_time`` and ``mode``
   * - ``synthetic``
     - Repeats the functional run with WebRunner's monitor (``pip install je_web_runner``) until it is interrupted, or
       ``--iterations`` times. It never puts load on the target. Each run prints a JSON line, and so does each change of state:
       red after ``failure_threshold`` failures in a row, green after ``recovery_threshold`` passes

``check`` sends nothing and tells for every profile in the file whether it can run. The other three check the file first as
well. The exit status is 0 when the run passed, 1 when it failed and 2 when the file cannot run that way; every problem is
listed with its action.

An action runs under every profile unless its ``profiles`` option names the ones it belongs to. This holds for ``teardown`` as
well, which ``functional`` and ``synthetic`` run at the end. A load test has no teardown, so give those actions
``"profiles": ["functional", "synthetic"]``.

Unlike ``apitestka load``, the load profile leaves nothing out. Every part of an action needs a counterpart in LoadDensity:

- Checks: a fixed value or ``$eq`` for ``status_code``, ``json`` paths and ``headers.<name>``, and ``$contains`` or
  ``$not_contains`` for ``text``.
- ``extract`` reads the same places, and each virtual user has its own values. They are text under load, so one cannot stand
  alone in a ``json`` body or in a check, where its type matters.
- ``retry``, uploads, and commands other than requests, ``AT_set_variable`` and ``AT_load_env_profile`` have none.
- On the Locust engine, an action with another check or with ``extract`` also needs a ``status_code`` check.

``extract`` under load needs a LoadDensity release later than 0.0.86.

.. code-block:: python

   from je_api_testka.profiles import prepare_run, run_functional

   result = run_functional(prepare_run("smoke.json", "functional"))
   result.ok, result.problems, result.summary
