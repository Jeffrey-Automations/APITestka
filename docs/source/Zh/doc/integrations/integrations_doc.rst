==============
通知與負載測試
==============

Slack、Teams、Discord
---------------------

.. code-block:: python

   from je_api_testka.integrations import notify_via_webhook

   notify_via_webhook("https://hooks.slack.invalid/...", summary="12 passed, 1 failed", platform="slack")

``platform`` 是 ``slack``、``teams`` 或 ``discord``；``summary`` 是 Markdown。在動作檔裡，請從\ :doc:`設定檔 <../data_layer/data_layer_doc>`\ 讀取位址，因為知道
這個位址的人都能寫入你的頻道：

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

沒有給 ``body`` 時，留言就是\ :doc:`測試紀錄 <../test_record/test_record_doc>`\ 的 Markdown 報告。

用 LoadDensity 做負載測試
-------------------------

測試用的請求也可以由 `LoadDensity <https://github.com/Jeffrey-Automations/LoadDensity>`__\ （Locust）模擬多人同時送出：

.. code-block:: bash

   pip install je_load_density
   apitestka load run --actions smoke.json --users 20 --spawn-rate 5 --time 30 \
       --max-failure-rate 0.01 --max-p95-ms 500
   apitestka load run --report run_success.json --time 60
   apitestka load convert --actions smoke.json -o load.json --users 20 --time 30

``--actions`` 接受動作檔，``--report`` 則使用已存報告裡的請求。請求少於 ``--min-requests``，或失敗率、第 95 百分位數超過上限時，``run`` 以
1 結束。``convert`` 只寫出給 LoadDensity 的檔案。

``AT_test_api_method`` 與 ``AT_test_api_method_httpx`` 會變成 LoadDensity 的 task。URL、方法、``params``、``headers``、``cookies``、
``json``、``data``、``timeout``、``allow_redirects`` 與 ``verify`` 會一併帶過去，``result_check_dict["status_code"]`` 則變成狀態碼的檢查。
其他動作與相對網址會略過並列出。

LoadDensity 在自己的行程執行（``python -m je_load_density --execute_file``），所以它的 patch 不會影響你的測試。``--python`` 可以指定
另一個裝有它的直譯器。它即使有動作失敗也以 0 結束，所以結果是依它寫出的摘要判斷。

在動作檔裡（``AT_write_load_test`` 只寫出檔案）：

.. code-block:: json

   ["AT_run_load_test", {"action_file": "smoke.json", "profile": {"user_count": 20, "test_time": 30},
                         "thresholds": {"max_failure_rate": 0.01, "max_p95_ms": 500}}]

在 Python 裡：

.. code-block:: python

   from je_api_testka import read_action_json
   from je_api_testka.integrations.load_density import LoadProfile, actions_to_load_plan, build_load_test
   from je_api_testka.integrations.load_density_runner import LoadThresholds, run_load_test

   plan = actions_to_load_plan(read_action_json("smoke.json"))
   plan.skipped                                               # what was left out, and why
   load_test = build_load_test(plan.tasks, LoadProfile(user_count=20, spawn_rate=5, test_time=30))
   result = run_load_test(load_test, LoadThresholds(max_failure_rate=0.01, max_p95_ms=500))
   result.ok, result.problems, result.summary
