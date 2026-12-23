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
