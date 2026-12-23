====
安全
====

登入用的輔助函式，以及常見弱點的檢查。請只對你有權測試的伺服器送出探測。

登入
----

.. code-block:: python

   from je_api_testka.security import basic_auth_header, bearer_token_header, build_jwt

   basic_auth_header("ann", "secret")                 # {'Authorization': 'Basic ...'}
   bearer_token_header("abc.def.ghi")                 # {'Authorization': 'Bearer abc.def.ghi'}
   build_jwt({"sub": "ann"}, "signing-key")           # needs the security extra

``aws_sigv4_headers(method, url, region, service, access_key, secret_key)`` 會為 AWS 簽署請求，同樣需要 ``security`` extra。在動作檔裡用
``extract`` 保留結果，見\ :doc:`動作檔 <../executor/executor_doc>`。

OAuth 2.0
~~~~~~~~~

.. code-block:: json

   [
     ["AT_fetch_oauth2_token", {"token_url": "{{auth}}/token", "client_id": "app", "client_secret": "{{secret}}",
                                "extract": {"token": "result.access_token"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me",
                             "headers": {"Authorization": "Bearer {{token}}"}}]
   ]

.. code-block:: python

   import os

   from je_api_testka.security import fetch_oauth2_token

   answer = fetch_oauth2_token(
       "https://auth.example.invalid/token", "app", os.environ["CLIENT_SECRET"], {"scope": "read"})
   headers = {"Authorization": f"Bearer {answer['access_token']}"}

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - 選項
     - 說明
   * - ``grant``
     - 該授權方式的表單欄位。沒有 ``grant_type`` 時是 ``client_credentials``；其他有 ``{"grant_type": "password", "username": ..., "password": ...}`` 與 ``{"grant_type": "refresh_token", "refresh_token": ...}``
   * - ``auth_style``
     - ``basic`` 把用戶端憑證放在標頭（預設），``body`` 放在表單
   * - ``client_secret``
     - public client 請省略

不會跟隨重新導向。回應沒有 token 時會丟出例外，並帶有端點的 ``error`` 與 ``error_description``。token 與 client secret 不會寫進日誌、
紀錄或 cassette。使用 ``--cassette-mode replay`` 時不會索取 token，而是使用佔位文字。

檢查
----

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.security import cors_preflight, scan_security_headers

   result = test_api_method_requests("get", "https://api.example.invalid/")
   if result is not None:
       for finding in scan_security_headers(result["response_data"]["headers"]):
           print(finding.header, finding.severity, finding.message)

   cors_preflight("https://api.example.invalid/items", origin="https://app.example.invalid", method="GET")

``scan_security_headers`` 會找出缺少的標頭，例如 HSTS、CSP 與 ``nosniff``。``cors_preflight`` 會像瀏覽器一樣詢問，並回報過寬的規則。

探測
----

.. code-block:: python

   from je_api_testka.security import probe_rate_limit, probe_ssrf

   limit = probe_rate_limit("https://api.example.invalid/items", burst=20)
   limit.triggered, limit.triggered_at_attempt, limit.retry_after

   probe_ssrf("https://api.example.invalid/fetch", parameter="url")

``probe_rate_limit`` 會依序送出少量請求，遇到第一個 429 就停止。它只用來確認是否有限制，不是負載測試。``probe_ssrf`` 會把伺服器本身、
它的網路與雲端 metadata 的位址放進參數，並回報每個低於 400 的回應。

異常的輸入
----------

.. code-block:: python

   from je_api_testka.security import fuzz_string_inputs, fuzz_value_pool

   fuzz_string_inputs(limit=50)
   for payload in fuzz_value_pool({"name": "ann", "age": 30}, fields=["name"]):
       print(payload)

會給出容易讓輸入處理出錯的字串，可以單獨使用，也可以代入某個欄位。

有已知弱點的套件
----------------

``run_pip_audit()`` 會對已安裝的套件執行 ``pip-audit`` 並回傳結果。請先以 ``pip install pip-audit`` 安裝。

APITestka 如何處理你的機密
--------------------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 位置
     - 處理方式
   * - :doc:`日誌 <../configuration/configuration_doc>`
     - 沒有標頭的值、內容或變數；URL 裡的憑證會遮罩
   * - :doc:`報告 <../report/report_doc>`
     - 依名稱遮罩，除非你關閉
   * - :doc:`Cassette <../connection/connection_doc>`
     - 沒有請求標頭，cookie 會遮罩；URL 與內容原樣保存
   * - :doc:`設定檔 <../data_layer/data_layer_doc>`
     - ``{"$env": "NAME"}`` 讓值不必寫在檔案裡
   * - :doc:`測試紀錄 <../test_record/test_record_doc>`
     - 與送出時相同，只在記憶體裡

要回報 APITestka 本身的弱點，見 `SECURITY.md <https://github.com/Jeffrey-Automations/APITestka/blob/main/SECURITY.md>`__。
