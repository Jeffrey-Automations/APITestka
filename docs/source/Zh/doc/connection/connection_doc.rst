====
連線
====

請求如何到達伺服器：用錄製檔代替網路、讓主機改連到另一個位址、用戶端憑證與 proxy。

錄製與重播
----------

cassette 是存放伺服器回應的檔案。有了它，測試不需要網路，而且每次看到的資料都相同：

.. code-block:: bash

   apitestka run tests/ --cassette tape.json                          # answer what it holds, record the rest
   apitestka run tests/ --cassette tape.json --cassette-mode replay   # never use the network
   apitestka run tests/ --cassette tape.json --cassette-mode record   # send everything again

在動作檔與 Python 裡：

.. code-block:: json

   [
     ["AT_use_cassette", {"file_path": "tape.json", "mode": "replay"}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.example.invalid/items"}],
     ["AT_stop_cassette"]
   ]

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.connection import cassette_in_use

   with cassette_in_use("tape.json", mode="auto"):
       test_api_method_requests("get", "https://api.example.invalid/items")

* 涵蓋 ``requests``、``httpx`` 與 GraphQL 命令。WebSocket、SSE 與 gRPC 仍會使用網路。
* 請求以方法、URL 與內容辨識。不比對標頭，所以換了 token 也會得到同樣的回應；這種情況請使用另一個 cassette。
* 送出多次的請求會保存每一次的回應。重播時依同樣的順序給出，所以輪詢會經過同樣的狀態，之後的請求都得到最後一個回應。
* 不保存請求標頭，``Set-Cookie`` 的值會遮罩。URL 與內容會原樣保存，所以請用測試帳號錄製，分享之前先看過內容。
* 重播的回應沒有 ``Content-Length`` 與 ``Content-Encoding``，因為內容是解碼後保存的。
* 內容是串流的請求會被拒絕，因為它只能讀取一次。

讓主機改連到另一個位址
----------------------

.. code-block:: bash

   apitestka run tests/ --dns api.example.invalid=127.0.0.1

會把該主機的請求送到另一台機器，例如負載平衡器後方的某一台伺服器。憑證與 ``Host`` 標頭仍以原本的名稱為準。在動作檔裡使用
``AT_set_dns_override``\ （參數是 ``mapping``）與 ``AT_clear_dns_override``；在 Python 裡：

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.connection import dns_override

   with dns_override({"api.example.invalid": "127.0.0.1"}):
       test_api_method_requests("get", "https://api.example.invalid/health")

gRPC 會自己解析名稱，所以不適用。

用戶端憑證與 proxy
------------------

``cert``、``proxies`` 與 ``verify`` 在每個 HTTP 命令的意義都相同：

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "https://api.example.invalid/items",
     "cert": "client.pem",
     "proxies": {"https": "http://proxy.example.invalid:8080"},
     "verify": "company-ca.pem"
   }]

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - 選項
     - 說明
   * - ``cert``
     - 含有憑證與金鑰的檔案；在 Python 裡也可以是一對檔案 ``("client.crt", "client.key")``
   * - ``proxies``
     - 一個 URL，或每個 scheme 各一個 URL
   * - ``verify``
     - 要信任的憑證。``false`` 會接受任何伺服器，只適合用在使用自簽憑證的測試伺服器

在 Python 裡，``ConnectionOptions`` 可以保存這些設定，供多個呼叫使用：

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.connection import ConnectionOptions, apply_to_requests_kwargs

   options = ConnectionOptions(cert=("client.crt", "client.key"), verify="company-ca.pem")
   test_api_method_requests("get", "https://api.example.invalid/items", **apply_to_requests_kwargs(options, {"timeout": 5}))

``apply_to_httpx_kwargs`` 則用於 ``httpx`` 的函式。

你自己送出的請求
----------------

``Cassette`` 與 ``replay_or_record`` 可以錄下其他用戶端送出的請求：

.. code-block:: python

   import requests

   from je_api_testka.connection import Cassette, CassetteRecord, replay_or_record

   URL = "https://api.example.invalid/items"


   def send():
       return requests.get(URL, timeout=5)


   def to_record(answer) -> CassetteRecord:
       return CassetteRecord(method="GET", url=URL, request_body="",
                             response_status=answer.status_code, response_body=answer.text)


   record = replay_or_record(Cassette("tape.json"), "GET", URL, "", send, to_record)
