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

一個檔案，三種執行方式
----------------------

帶有 ``execution_profiles`` 的動作檔可以當成功能測試、負載測試或監控執行，請求與檢查只要寫一次：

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

   * - 執行方式
     - 作用
   * - ``functional``
     - 執行一次。有動作或請求失敗，整次執行就算失敗。選項：``workers``
   * - ``load``
     - 轉換動作後在 LoadDensity 上執行。上限寫在 ``sla``：``max_failure_rate``、``max_p95_ms``、``min_requests``。其他選項是
       ``engine``\ （``locust`` 或 ``asyncio``）、``user``、``user_count``、``spawn_rate``、``test_time`` 與 ``mode``
   * - ``synthetic``
     - 用 WebRunner 的監控器（``pip install je_web_runner``）重複執行功能測試，直到中斷為止，或執行 ``--iterations`` 次。它不會對
       目標施加負載。每次執行印出一行 JSON，狀態改變時再多一行：連續失敗 ``failure_threshold`` 次變成 red，連續通過
       ``recovery_threshold`` 次變成 green

``check`` 不送出任何請求，只說明檔案裡的每種執行方式能不能執行。另外三個也會先檢查檔案。通過時以 0 結束，失敗時以 1 結束，檔案無法
那樣執行時以 2 結束，並列出每個問題與所在的動作。

動作預設屬於每一種執行方式，也可以用 ``profiles`` 選項指定。``teardown`` 也一樣，由 ``functional`` 與 ``synthetic`` 在最後執行。負載測試
沒有清理階段，所以請為那些動作加上 ``"profiles": ["functional", "synthetic"]``。

和 ``apitestka load`` 不同，``load`` 執行方式不會略過任何東西。動作的每個部分都要在 LoadDensity 有對應的功能：

- 檢查：``status_code``、``json`` 路徑與 ``headers.<name>`` 的固定值或 ``$eq``，以及 ``text`` 的 ``$contains`` 或 ``$not_contains``。
- ``extract`` 可以讀取同樣的位置，每個虛擬使用者各有自己的值。這些值在負載下是文字，所以不能單獨放在 ``json`` 內容或檢查裡，因為
  那些地方會區分型別。
- ``retry``、上傳檔案，以及請求、``AT_set_variable``、``AT_load_env_profile`` 以外的命令都沒有對應的功能。
- 使用 Locust 引擎時，有其他檢查或 ``extract`` 的動作還需要檢查 ``status_code``。

負載下的 ``extract`` 需要 0.0.86 之後的 LoadDensity。

.. code-block:: python

   from je_api_testka.profiles import prepare_run, run_functional

   result = run_functional(prepare_run("smoke.json", "functional"))
   result.ok, result.problems, result.summary
