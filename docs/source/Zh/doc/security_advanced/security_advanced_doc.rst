==========
安全套件
==========

APITestka 提供一組精簡但實用的 helper 處理身分驗證、Header 加固與主動探測。
重的密碼學 / 雲 SDK 都走 optional ``[security]`` extras。

Auth helper
-----------

.. code-block:: python

   from je_api_testka.security import (
       basic_auth_header, bearer_token_header, build_jwt, aws_sigv4_headers,
   )

   basic_auth_header("alice", "s3cret")
   bearer_token_header("abc.def.ghi")
   build_jwt({"sub": "alice"}, "secret")            # 需要 PyJWT
   aws_sigv4_headers("GET", url, "us-east-1", "s3", access_key, secret_key)

OAuth 2.0
---------

``fetch_oauth2_token``（``AT_fetch_oauth2_token``）向 token 端點取得 token，並回傳端點的回應：

.. code-block:: python

   from je_api_testka.security import fetch_oauth2_token

   answer = fetch_oauth2_token("https://auth.example.invalid/token", "app", client_secret, {"scope": "read"})
   headers = {"Authorization": f"Bearer {answer['access_token']}"}

* ``grant`` 是該授權方式的表單欄位。沒有 ``grant_type`` 時是 ``client_credentials``；其他方式請用
  ``{"grant_type": "password", "username": ..., "password": ...}`` 或
  ``{"grant_type": "refresh_token", "refresh_token": ...}``。
* ``auth_style`` 是 ``basic``\ （憑證放在 ``Authorization`` 標頭，預設）或 ``body``\ （放在表單）。
  public client 請省略 ``client_secret``。
* 不會跟隨重新導向。回應裡沒有 token 時會拋出例外，內容是端點的 ``error`` 與 ``error_description``。

在 action 檔裡，``extract`` 會把 token 留給後面的請求：

.. code-block:: json

   [
     ["AT_fetch_oauth2_token", {"token_url": "{{auth}}/token", "client_id": "app", "client_secret": "{{secret}}",
                                "extract": {"token": "result.access_token"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me",
                             "headers": {"Authorization": "Bearer {{token}}"}}]
   ]

token 與 client secret 不會寫進日誌、測試紀錄或 cassette。cassette 只重播時（``replay`` 模式）不會去取 token，
而是回傳佔位文字；``auto`` 與 ``record`` 每次執行都會取一次。

Header scan
-----------

被動掃描 response 是否帶齊加固 header(HSTS、CSP、nosniff…)。

.. code-block:: python

   from je_api_testka.security import scan_security_headers

   findings = scan_security_headers(response.headers)
   for finding in findings:
       print(finding.header, finding.severity, finding.message)

CORS preflight
--------------

.. code-block:: python

   from je_api_testka.security import cors_preflight

   findings = cors_preflight("https://api/x", origin="https://app", method="GET")

Rate-limit 探測
---------------

發一小串連續 request(預設 20 次),回報第一個 ``429`` 的位置與
``Retry-After``。**這是探測,不是壓測。**

.. code-block:: python

   from je_api_testka.security import probe_rate_limit

   result = probe_rate_limit("https://api/x", burst=20)
   result.triggered, result.triggered_at_attempt, result.retry_after

SSRF 探測
---------

把 loopback / link-local / 雲 metadata URL 塞進指定欄位,回報任何
非錯誤回應。

.. code-block:: python

   from je_api_testka.security import probe_ssrf

   probe_ssrf("https://api/fetch", parameter="url")

CVE 掃描
--------

包 ``pip-audit`` 取得相依套件的弱點 JSON。沒裝 binary 時會 raise。

.. code-block:: python

   from je_api_testka.security import run_pip_audit

   for dep in run_pip_audit():
       ...

Fuzz seed
---------

.. code-block:: python

   from je_api_testka.security import fuzz_string_inputs, fuzz_value_pool

   fuzz_string_inputs(limit=50)
   for mutated in fuzz_value_pool({"name": "alice", "age": 30}, fields=["name"]):
       ...

Executor 命令
-------------

* ``AT_cors_preflight``
* ``AT_probe_rate_limit``
* ``AT_probe_ssrf``
