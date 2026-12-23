========
其他協定
========

WebSocket、Server-Sent Events、GraphQL 與 gRPC 有各自的命令。它們和 :doc:`HTTP 請求 <../http/http_doc>`\ 一樣接受 ``result_check_dict`` 與
``extract``，紀錄也會出現在每一種報告裡。

WebSocket
---------

需要 ``websocket`` extra。

.. code-block:: json

   ["AT_test_api_method_websocket", {
     "url": "ws://127.0.0.1:8765/chat", "messages": ["ping"], "expected_replies": 1,
     "result_check_dict": {"messages_received[0]": "pong"}
   }]

它會送出訊息並等待回覆。``messages_received`` 是收到的回覆，``json`` 是同樣的回覆，內容是 JSON 時會解析（``json[0].type``），``text`` 則是
全部合在一起的文字。在 Python 裡有 ``test_api_method_websocket`` 與 ``test_api_method_websocket_async``。

Server-Sent Events
------------------

.. code-block:: json

   ["AT_test_api_method_sse", {
     "url": "https://api.example.invalid/stream", "max_events": 2,
     "result_check_dict": {"events": {"$length": 2}, "json[0].state": "ready"},
     "extract": {"job": "json[0].job_id"}
   }]

它會讀到收滿 ``max_events`` 筆為止。``events`` 含有每一筆的 ``data``、``event`` 與 ``id``，``json`` 是解析後的資料；也有 ``status_code``、
``headers`` 與 ``text``。在 Python 裡，``iter_sse_events`` 會逐一給出事件：

.. code-block:: python

   from je_api_testka import iter_sse_events

   for event in iter_sse_events("https://api.example.invalid/stream", max_events=5):
       print(event["data"])

GraphQL
-------

.. code-block:: json

   ["AT_test_api_method_graphql", {
     "url": "https://api.example.invalid/graphql",
     "query": "query Get($id: ID!) { user(id: $id) { name } }",
     "variables": {"id": "42"},
     "result_check_dict": {"json.data.user.name": "Ann", "json.errors": {"$exists": false}}
   }]

GraphQL 伺服器在查詢失敗時也會回應 200，所以請像上面一樣檢查 ``json.errors``。在 Python 裡有 ``test_api_method_graphql`` 與
``test_api_method_graphql_async``；其他選項與 ``httpx`` 後端相同。

gRPC
----

需要 ``grpc`` extra。以路徑呼叫方法，不需要產生的程式碼：

.. code-block:: json

   ["AT_test_api_method_grpc", {
     "target": "localhost:50051", "method": "shop.Catalog/Get", "message": {"sku": "a"},
     "metadata": {"authorization": "Bearer {{token}}"},
     "result_check_dict": {"status_code": "OK", "json.stock": {"$gt": 0}},
     "options": {"descriptor_set": "shop.binpb"}
   }]

.. code-block:: bash

   protoc --include_imports --descriptor_set_out=shop.binpb shop.proto

.. list-table::
   :header-rows: 1
   :widths: 31 69

   * - ``options`` 的選項
     - 說明
   * - ``descriptor_set``
     - 編譯後的 ``.proto`` 檔。此時 ``message`` 是必須符合請求的 JSON 物件，``json`` 是使用 ``.proto`` 檔名稱的回應，也包含預設值；64 位元整數是字串
   * - ``stream``
     - 方法是 server streaming 時設為 ``true``；有 descriptor set 時不需要。此時 ``json`` 是清單
   * - ``tls``
     - 以系統的憑證使用 TLS
   * - ``ca_file``
     - 信任另一個憑證機構
   * - ``client_cert``、``client_key``
     - 用戶端憑證

沒有 descriptor set 時，``bytes`` 原樣送出、文字以 UTF-8 送出、其他值以 JSON 送出，回應則以 JSON 或文字讀取。沒有任何 TLS 選項時連線
不加密。

``status_code`` 是狀態的名稱。``OK`` 以外的狀態都算失敗，包括 ``UNAVAILABLE`` 與 ``DEADLINE_EXCEEDED``，除非有檢查指定了它：
``{"status_code": "NOT_FOUND"}``。``headers`` 與 ``trailers`` 是回應的 metadata；二進位值（``-bin``）在這裡是 base64。``timeout`` 是整個呼叫的
時間。

不支援請求端是串流的方法，cassette、DNS 覆寫與追蹤也不適用於 gRPC。

測試的對象
----------

:doc:`模擬伺服器 <../mock_server/mock_server_doc>`\ 也能回應 WebSocket 與 gRPC。
