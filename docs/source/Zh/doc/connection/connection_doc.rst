==========
連線層
==========

ConnectionOptions
-----------------

把 mTLS、proxy、SSL 相關設定集中起來,可以套到 ``requests`` 或 ``httpx``
任一個 wrapper 的 kwargs 上,不必每個 wrapper 都認識所有 knob。

.. code-block:: python

   from je_api_testka.connection import (
       ConnectionOptions, apply_to_requests_kwargs,
   )

   options = ConnectionOptions(
       cert=("client.crt", "client.key"),     # mTLS
       proxies={"https": "http://proxy:8080"},
       verify="/etc/ssl/ca.pem",
   )
   merged = apply_to_requests_kwargs(options, {"timeout": 5})

``cert``、``proxies`` 與 ``verify`` 在 ``requests`` 和兩種 ``httpx`` 後端的意義相同,直接當成請求的關鍵字參數
也可以。httpx 會把用戶端憑證放進 TLS context,並讓每個 proxy 成為 client 的 transport。``proxies`` 可以是單一
URL,或 scheme 對應 URL 的 mapping。

DNS override
------------

Context manager,在 with block 內 patch ``socket.getaddrinfo``,讓特定
hostname 解析到指定 IP。適合「對 staging URL,但實際打 prod IP」的測試,
不需改 ``/etc/hosts``。

.. code-block:: python

   from je_api_testka.connection import dns_override

   with dns_override({"api.example.invalid": "127.0.0.1"}):
       test_api_method_requests("get", "https://api.example.invalid/health")

VCR-style cassette
------------------

把 request/response 對寫進 JSON 檔,後續 run 直接重播,讓測試離線可重現。

.. code-block:: python

   from je_api_testka.connection import Cassette, CassetteRecord, replay_or_record

   cassette = Cassette("tape.json")

   def perform_request():
       return live_response

   def extract(live):
       return CassetteRecord(
           method="GET", url="https://x.invalid", request_body="",
           response_status=live.status_code, response_body=live.text,
       )

   replay_or_record(cassette, "GET", "https://x.invalid", "", perform_request, extract)

整次執行都套用
--------------

DNS override 與 cassette 都可以直接開啟,不必在 Python 裡包住請求:action 檔用 ``AT_set_dns_override`` 與
``AT_use_cassette``,命令列用 ``--dns`` 與 ``--cassette``,Python 用 ``set_dns_override`` 與 ``use_cassette``
(``with`` 區塊用 ``cassette_in_use``)。

.. code-block:: bash

   apitestka run tests/ --cassette tape.json                          # 用裡面的回應,沒有的才送出並錄下
   apitestka run tests/ --cassette tape.json --cassette-mode replay   # 完全不使用網路
   apitestka run tests/ --cassette tape.json --cassette-mode record   # 全部重新送出
   apitestka run tests/ --dns api.example.invalid=127.0.0.1

使用 cassette 時要知道:

* 涵蓋 ``requests``、``httpx`` 與 GraphQL 後端。WebSocket、SSE 與 gRPC 仍會使用網路。
* 請求以 method、URL 與內容辨識,不比對標頭,所以同一個 URL 換了 token 會得到同樣的答案;這種情況請使用另一個
  cassette。
* 送出多次的請求會保存每一次的回應。重播時依同樣的順序給出,所以輪詢會經過同樣的狀態;之後的請求都得到最後
  一個回應。
* 請求標頭不會保存,``Set-Cookie`` 的值會遮蔽。URL、請求內容與回應內容會原樣保存,所以請用測試帳號錄製,
  分享之前先看過內容。重播的回應沒有 ``Content-Length`` 與 ``Content-Encoding`` 標頭,因為內容是解碼後保存的。
* 內容是串流的請求會被拒絕,因為它只能讀取一次。

使用 DNS override 時,憑證與 ``Host`` 標頭仍以原本的名稱為準。

Executor 命令
-------------

* ``AT_use_cassette``(``file_path``、``mode``:``auto``、``replay`` 或 ``record``)
* ``AT_stop_cassette``
* ``AT_set_dns_override``(``mapping``)
* ``AT_clear_dns_override``
* ``AT_cassette_lookup``
* ``AT_cassette_record``
