====
報告
====

報告呈現的是\ :doc:`測試紀錄 <../test_record/test_record_doc>`\ 的內容。最簡單的做法是在執行時加上選項：

.. code-block:: bash

   apitestka run tests/ --report html:run --report junit:junit.xml

.. list-table::
   :header-rows: 1
   :widths: 15 19 34 33

   * - 格式
     - ``--report``
     - Python
     - 檔案
   * - HTML 頁面
     - ``html:run``
     - ``generate_html_report("run")``
     - ``run.html``
   * - JSON
     - ``json:run``
     - ``generate_json_report("run")``
     - ``run_success.json``、``run_failure.json``
   * - XML
     - ``xml:run``
     - ``generate_xml_report("run")``
     - ``run_success.xml``、``run_failure.xml``
   * - JUnit，給 CI 系統
     - ``junit:junit.xml``
     - ``generate_junit_report("junit.xml")``
     - ``junit.xml``
   * - Markdown，用於留言
     - ``markdown:run.md``
     - ``generate_markdown_report("run.md")``
     - ``run.md``
   * - Allure 結果
     - ``allure:allure-results``
     - ``generate_allure_report("allure-results")``
     - 給 ``allure generate`` 的資料夾
   * - shields.io 徽章
     - 
     - ``generate_badge("badge.json")``
     - ``badge.json``

.. code-block:: python

   from je_api_testka import generate_html_report, generate_json_report, generate_xml_report
   from je_api_testka.utils.generate_report.allure_report import generate_allure_report
   from je_api_testka.utils.generate_report.badge import generate_badge
   from je_api_testka.utils.generate_report.junit_report import generate_junit_report
   from je_api_testka.utils.generate_report.markdown_report import generate_markdown_report

除了 Allure 結果之外，報告的資料夾必須已經存在。報告寫不出來時會丟出 ``OSError``。``apitestka summary run`` 會印出已存 JSON 報告的
筆數與最近的失敗。

憑證
----

所有報告都會遮罩名稱像憑證的內容（``password``、``access_token``、``client_secret``、``X-Api-Key``、``Authorization`` 等），範圍包括標頭、
URL，以及 JSON、表單、XML 或純文字內容，還有所有 cookie 的值。``Bearer`` 或 ``Basic`` 後面的 token 或帳號密碼，不論出現在哪裡都會遮罩。
其他名稱的機密，或寫在 URL 路徑裡的機密，看起來與一般資料無異，因此仍會顯示，所以分享報告之前請先看過。

.. code-block:: python

   from je_api_testka import set_report_masking

   set_report_masking(False)          # or: apitestka run tests/ --report html:run --show-secrets

動作檔無法關閉遮罩。

比較兩次執行
------------

.. code-block:: python

   from je_api_testka.utils.generate_report.run_diff import diff_runs

   change = diff_runs("yesterday_failure.json", "today_failure.json")
   change.new_failures, change.new_passes, change.still_failing

趨勢
----

``apitestka trend`` 會依端點儲存每次執行的回應時間，並指出哪個端點變慢了：

.. code-block:: bash

   apitestka run tests/ --report json:run
   apitestka trend record --report run_success.json --label build-128 --openapi openapi.json
   apitestka trend check                          # exit status 1 when an endpoint became slow
   apitestka trend report -o trends.html

端點是方法加上去除識別碼的路徑：有給 OpenAPI 文件時使用文件的模板，否則 ``/items/42`` 會變成 ``/items/{id}``。資料庫是
``apitestka_trend.sqlite``；``apitestka trend --db FILE ...`` 可以指定另一個。

最近一次執行會和之前各次的中位數比較。以下條件全部成立時，端點才算變慢：

.. list-table::
   :header-rows: 1
   :widths: 18 15 71

   * - ``check`` 的選項
     - 預設
     - 說明
   * - ``--metric``
     - ``p95_ms``
     - 比較的項目：也可以是 ``mean_ms``、``p50_ms``、``max_ms``
   * - ``--window``
     - 20
     - 計入多少次先前的執行
   * - ``--min-history``
     - 5
     - 開始判斷前需要的執行次數
   * - ``--min-increase``
     - 0.2
     - 至少比中位數慢 20 %
   * - ``--min-delta-ms``
     - 5
     - 而且至少慢 5 毫秒
   * - ``--threshold``
     - 3.5
     - 而且超出平常的分布這麼多：``0.6745 * (value - median) / MAD``，MAD 是中位數絕對偏差

先前各次時間完全相同時，只看兩個增加量的條件。變快的端點不會列出。

.. code-block:: python

   from je_api_testka.utils.generate_report.latency_trends import (
       AnomalyPolicy, assert_no_latency_anomalies, detect_latency_anomalies, record_endpoint_latencies,
   )
   from je_api_testka.utils.generate_report.trend_report import generate_trend_report

   record_endpoint_latencies("trend.sqlite", run_label="build-128")
   for verdict in detect_latency_anomalies("trend.sqlite", AnomalyPolicy(metric="p95_ms")):
       print(verdict.endpoint, verdict.status, verdict.latest, verdict.baseline_median)
   assert_no_latency_anomalies("trend.sqlite")
   generate_trend_report("trends.html", "trend.sqlite")

在動作檔裡，``policy`` 接受相同的欄位：

.. code-block:: json

   ["AT_assert_no_latency_anomalies", {"db_path": "trend.sqlite", "policy": {"metric": "p95_ms", "window": 10}}]

``trend_store`` 的 ``record_current_run("trend.sqlite")`` 與 ``list_trend_rows("trend.sqlite")`` 則只保留每次執行的筆數。

追蹤
----

安裝 ``otel`` extra 後，每個 ``requests``、``httpx`` 與 GraphQL 請求都可以成為 OpenTelemetry span，帶有 ``http.method``、
``http.url``\ （憑證已遮罩）與 ``http.status_code``。4xx、5xx 與沒有得到回應的請求會標記為錯誤。

.. code-block:: bash

   APITESTKA_OTEL=1 opentelemetry-instrument apitestka run tests/     # to the provider that is in place
   APITESTKA_OTEL=console apitestka run tests/                        # printed
   APITESTKA_OTEL=otlp apitestka run tests/                           # to a collector

``console`` 與 ``otlp`` 只在沒有 provider 時才會建立一個。在動作檔裡可以用 ``AT_enable_tracing`` 與 ``AT_disable_tracing``。
