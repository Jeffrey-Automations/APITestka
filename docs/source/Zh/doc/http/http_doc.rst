=========
HTTP 請求
=========

有三個後端可以送出 HTTP 請求。它們使用相同的檢查，也留下相同的紀錄，所以依請求的需要選擇即可。

.. list-table::
   :header-rows: 1
   :widths: 29 26 45

   * - Python
     - 動作命令
     - 用途
   * - ``test_api_method_requests``
     - ``AT_test_api_method``
     - 預設選擇，使用 ``requests``；支援 session 與 SOAP
   * - ``test_api_method_httpx``
     - ``AT_test_api_method_httpx``
     - 相同功能，使用 ``httpx``
   * - ``test_api_method_httpx_async``
     - ``AT_delegate_async_httpx``
     - 從 Python 同時送出大量請求，以及 HTTP/2

WebSocket、SSE、GraphQL 與 gRPC 有\ :doc:`各自的命令 <../protocols/protocols_doc>`。

選項
----

.. code-block:: python

   from je_api_testka import test_api_method_requests

   test_api_method_requests(
       "post", "https://api.example.invalid/items",
       params={"dry_run": "1"},
       headers={"Accept": "application/json"},
       json={"name": "pen"},
       timeout=10,
       result_check_dict={"status_code": 201},
   )

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 選項
     - 說明
   * - ``http_method``
     - ``get``、``post``、``put``、``patch``、``delete``、``head`` 或 ``options``
   * - ``test_url``
     - 完整的 URL，含 ``http://`` 或 ``https://``
   * - ``params``、``headers``、``cookies``
     - 以物件表示的查詢參數、標頭與 cookie
   * - ``json``、``data``
     - JSON 內容，或表單與原始內容
   * - ``timeout``
     - 秒數，預設 5
   * - ``verify``
     - 是否檢查 TLS 憑證，預設 ``true``；給路徑時表示 CA 憑證檔
   * - ``cert``、``proxies``
     - 用戶端憑證與 proxy，見\ :doc:`連線 <../connection/connection_doc>`
   * - ``allow_redirects``
     - 是否跟隨重新導向，預設 ``false``；``httpx`` 後端使用 ``follow_redirects``
   * - ``result_check_dict``
     - 回應必須符合的條件，見\ :doc:`檢查 <../assertion/assertion_doc>`
   * - ``record_request_info``
     - ``false`` 表示通過的請求不留下紀錄
   * - ``clean_record``
     - ``true`` 表示先清空紀錄

其他關鍵字會原樣交給後端使用的函式庫。

錯誤
----

狀態碼 400 以上算失敗，除非 ``result_check_dict`` 預期該狀態：

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/items/0",
     "result_check_dict": {"status_code": 404, "json.error.code": "not_found"}
   }]

在 Python 裡，失敗的請求回傳 ``None``，並連同原因保留在 ``test_record_instance.error_record_list``。它不會丟出例外，所以後面的請求仍會執行。

授權
----

.. code-block:: json

   [
     ["AT_basic_auth_header", {"username": "{{user}}", "password": "{{password}}",
                               "extract": {"basic": "result.Authorization"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me", "headers": {"Authorization": "{{basic}}"}}]
   ]

在 Python 裡也可以用 ``auth=("ann", "secret")``；JSON 沒有 tuple，所以動作檔要送出標頭。token、OAuth 2.0、JWT 與 AWS
簽章見\ :doc:`安全 <../security_advanced/security_advanced_doc>`。

Session
-------

``session_get``、``session_post`` 等方法會在請求之間保留連線與 cookie（``requests`` 後端）：

.. code-block:: python

   from je_api_testka import test_api_method_requests

   test_api_method_requests("session_post", "https://api.example.invalid/login", json={"user": "ann"})
   test_api_method_requests("session_get", "https://api.example.invalid/me")     # sends the cookie of the login

它們共用整個行程的同一個 session。

SOAP
----

``soap=True`` 會送出 ``Content-Type: application/soap+xml``，除非 ``headers`` 指定了其他類型（``requests`` 後端）：

.. code-block:: python

   from je_api_testka import test_api_method_requests

   test_api_method_requests("post", "https://api.example.invalid/soap", soap=True, data="<soap:Envelope>...</soap:Envelope>")

非同步與 HTTP/2
---------------

.. code-block:: python

   import asyncio

   from je_api_testka import test_api_method_httpx_async


   async def main():
       urls = [f"https://api.example.invalid/items/{number}" for number in range(20)]
       return await asyncio.gather(*(test_api_method_httpx_async("get", url, http2=True) for url in urls))


   asyncio.run(main())

``http2=True`` 需要 ``pip install "httpx[http2]"``。``AT_delegate_async_httpx`` 可以從動作檔執行同一個函式並等它完成。要同時送出一個檔案裡的動作，請用 :doc:`apitestka run --parallel <../runner/runner_doc>`。
