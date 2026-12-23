==========
生態整合
==========

通知
----

``notify_via_webhook`` POST 一份 markdown 摘要到 Slack / Microsoft Teams /
Discord 的 incoming webhook,自動套用各平台的 schema。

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

支援 ``-X``、``-H``、``-d`` / ``--data`` 等常用 flag,bash quote 安全。

.. code-block:: python

   from je_api_testka.integrations import curl_to_action

   action = curl_to_action(
       "curl -X POST https://api/x -H 'Content-Type: application/json' -d '{\"a\":1}'"
   )
   # ["AT_test_api_method", {"http_method": "post", "test_url": "https://api/x",
   #                         "headers": {...}, "json": {"a": 1}}]

本頁每個匯入工具都回傳 ``[command, kwargs]`` 形式的 action，``execute_action`` 可以直接執行。
JSON 內容（物件或陣列）以 ``json`` 送出，其他內容以 ``data`` 送出。

HAR 匯入
--------

把瀏覽器 DevTools / Charles / mitmproxy 錄的 HAR 直接轉成 action list。

.. code-block:: python

   from je_api_testka.integrations import convert_har

   actions = convert_har("traffic.har")

OpenAPI / Postman 匯入
----------------------

.. code-block:: python

   from je_api_testka.cli.import_specs import convert_spec_file

   convert_spec_file("openapi.json", spec_format="openapi")
   convert_spec_file("collection.json", spec_format="postman")

也可以直接用 ``apitestka import`` CLI 子命令。

每個 OpenAPI operation 會變成一個請求，並預期文件裡最小的 2xx 狀態碼。路徑參數、必填的 query 與標頭參數以及 JSON
內容，會用文件的範例、預設值或 schema 型別填入。``--base-url``（``base_url``）會取代文件裡的 server；
``'{{base}}'`` 則留給變數決定：

.. code-block:: bash

   apitestka import openapi.json actions.json --base-url '{{base}}'
   apitestka run actions.json --var base=http://localhost:8000

用 LoadDensity 做負載測試
------------------------------

同一批請求可以在 LoadDensity（``je_load_density``，Locust）上跑負載測試。請求 action
（``AT_test_api_method``、``AT_test_api_method_httpx``）或錄到的流量會變成 LoadDensity 的 HTTP task：
URL、method、``params``、``headers``、``cookies``、``json``、``data``、``timeout``、``allow_redirects``
與 ``verify`` 原樣帶過去，``result_check_dict["status_code"]`` 變成 ``status_code`` 斷言。其他 action
與相對網址會被略過，列在 ``LoadPlan.skipped``。

.. code-block:: python

   from je_api_testka.integrations.load_density import LoadProfile, actions_to_load_plan, build_load_test
   from je_api_testka.integrations.load_density_runner import LoadThresholds, run_load_test

   plan = actions_to_load_plan(actions)
   load_test = build_load_test(plan.tasks, LoadProfile(user_count=20, spawn_rate=5, test_time=30))
   result = run_load_test(load_test, LoadThresholds(max_failure_rate=0.01, max_p95_ms=500))
   result.ok, result.problems, result.summary

``run_load_test`` 寫出 action 檔，並在獨立行程啟動 ``python -m je_load_density --execute_file``，
所以 LoadDensity 的 gevent patch 不會影響 APITestka。該直譯器（``python=``，預設是目前這個）必須裝有
``je_load_density``。LoadDensity 即使 action 失敗也以 0 結束，所以結果依它寫出的摘要判斷：沒有摘要、
請求少於 ``min_requests``、失敗率超過 ``max_failure_rate`` 或 p95 超過 ``max_p95_ms`` 都算失敗。

.. code-block:: bash

   apitestka load convert --actions smoke.json -o load.json --users 20 --time 30
   apitestka load run --actions smoke.json --time 30 --max-failure-rate 0.01 --max-p95-ms 500
   apitestka load run --report run_success.json --python /opt/ld/bin/python --json

.. code-block:: json

   ["AT_run_load_test", {"action_file": "smoke.json", "profile": {"user_count": 20, "test_time": 30},
                         "thresholds": {"max_failure_rate": 0.01, "max_p95_ms": 500}}]

一份腳本，三種執行方式
----------------------

帶有 ``execution_profiles`` 的 action 檔可以當功能測試、負載測試或監控執行，
請求與檢查只寫一次:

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

   apitestka profile check smoke.json --var base=http://localhost:8000       # 不送出任何請求
   apitestka profile functional smoke.json --var base=http://localhost:8000
   apitestka profile load smoke.json --env envs/dev.json --python /opt/ld/bin/python
   apitestka profile synthetic smoke.json --env envs/prod.json               # 持續執行到中斷為止

- **functional** 執行一次。任何步驟或請求失敗，整次執行就算失敗。選項:``workers``。
- **load** 轉換步驟後在 LoadDensity 上執行，依 ``sla`` 判定(``max_failure_rate``、``max_p95_ms``、``min_requests``)。
  其他選項與 ``apitestka load run`` 相同:``engine``(``locust`` 或 ``asyncio``)、``user``、``user_count``、``spawn_rate``、
  ``test_time``、``mode``。
- **synthetic** 用 WebRunner 的監控器重複執行功能檢查(``pip install je_web_runner``)，不會對目標施加負載。
  每次檢查印出一行 JSON，狀態改變時再多一行:連續失敗 ``failure_threshold`` 次轉為 red，連續通過
  ``recovery_threshold`` 次轉為 green。

步驟預設屬於每一種執行方式，也可以用 ``profiles`` 指定。送出任何請求之前會先檢查腳本，並列出每個問題與所在步驟
(結束碼 2)。負載模式下，步驟的每個部分都必須在 LoadDensity 有對應功能，不會無聲略過:

- 檢查:``status_code``、``json`` 路徑、``headers.<name>`` 的固定值或 ``$eq``，以及 ``text`` 的 ``$contains`` / ``$not_contains``。
- ``extract`` 可讀取同樣的位置，每個虛擬使用者各有自己的值。這些值在負載模式下是文字，因此不能單獨放在 ``json``
  內容或檢查裡，因為那些地方會區分型別。
- ``retry``、檔案上傳，以及請求、``AT_set_variable``、``AT_load_env_profile`` 以外的指令都沒有對應。
- 使用 Locust 引擎時，步驟若有其他檢查或 ``extract``，還需要 ``status_code`` 檢查。

負載模式下的 ``extract`` 需要 0.0.86 之後的 LoadDensity 版本。Python 介面在 ``je_api_testka.profiles``
(``prepare_run``、``run_functional``、``run_load``、``monitor``)。

Executor 命令
-------------

* ``AT_notify_via_webhook``
* ``AT_post_pr_comment``
* ``AT_curl_to_action``
* ``AT_convert_har``
* ``AT_write_load_test``
* ``AT_run_load_test``
