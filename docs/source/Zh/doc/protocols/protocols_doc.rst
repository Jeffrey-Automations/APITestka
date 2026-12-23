============================
其他協定後端
============================

除了內建的 ``requests`` 與 ``httpx`` 兩個 HTTP 後端之外,APITestka 還提供
四個輕量 wrapper,涵蓋常見的現代協定。

WebSocket(可選)
-----------------

裝 optional 套件:

.. code-block:: bash

   pip install 'je_api_testka[websocket]'

Send-then-receive helper,同步 / 非同步皆可:

.. code-block:: python

   from je_api_testka import (
       test_api_method_websocket,
       test_api_method_websocket_async,
   )

   test_api_method_websocket(
       url="ws://echo.invalid",
       messages=["ping"],
       expected_replies=1,
   )

紀錄裡有 ``messages_received``、``json``(每則回覆,是 JSON 就解析)與 ``text``,用 ``result_check_dict`` 檢查,
例如 ``{"json[0].type": "welcome"}``。

Server-Sent Events
------------------

``iter_sse_events`` 是 SSE stream 的 generator;``test_api_method_sse``
擷取最多 ``max_events`` 筆並寫進全域紀錄。

.. code-block:: python

   from je_api_testka import iter_sse_events, test_api_method_sse

   for event in iter_sse_events("http://api/stream", max_events=5):
       print(event)

   record = test_api_method_sse("http://api/stream", max_events=5)

紀錄裡有 ``events``(``data``、``event``、``id``)、``json``(每個事件的資料,是 JSON 就解析)、``text``、
``status_code`` 與 ``headers``;``result_check_dict`` 與 ``extract`` 用同樣的路徑:

.. code-block:: json

   ["AT_test_api_method_sse", {"url": "http://api/stream", "max_events": 2,
     "result_check_dict": {"events": {"$length": 2}, "json[0].state": "ready"},
     "extract": {"job": "json[0].job_id"}}]

GraphQL
-------

薄薄的 wrapper,組好 JSON body 然後丟給 httpx wrapper。

.. code-block:: python

   from je_api_testka import test_api_method_graphql, test_api_method_graphql_async

   test_api_method_graphql(
       "https://api/graphql",
       query="query Get($id: ID!) { user(id: $id) { id name } }",
       variables={"id": "42"},
   )

gRPC
----

``test_api_method_grpc``\ （``AT_test_api_method_grpc``）以路徑呼叫 unary 或 server-streaming 方法，不需要產生的程式碼。
需要 ``grpc`` extra。

.. code-block:: python

   from je_api_testka import test_api_method_grpc

   test_api_method_grpc(
       "localhost:50051", "shop.Catalog/Get", {"sku": "a"},
       metadata={"authorization": f"Bearer {token}"},
       result_check_dict={"status_code": "OK", "json.stock": {"$gt": 0}},
       options={"descriptor_set": "shop.binpb"},
   )

.. code-block:: bash

   protoc --include_imports --descriptor_set_out=shop.binpb shop.proto

* 有 ``descriptor_set`` 時，``message`` 是必須符合請求訊息的 JSON 物件；紀錄裡的 ``json`` 是回應，欄位名稱與
  ``.proto`` 檔相同，也包含預設值。64 位元整數是字串，與 protobuf 的 JSON 對應相同。
* 沒有時，``bytes`` 原樣送出、文字以 UTF-8 送出、其他值以 JSON 送出；回應以 JSON 或文字讀取。``GrpcStubServer``
  就是這樣回應的。
* stream 的 ``json`` 是清單。descriptor set 會說明哪些方法是 stream；沒有時請設定 ``"stream": true``。
  不支援請求端是 stream 的方法。
* ``tls`` 使用系統的憑證，``ca_file`` 使用另一個憑證機構，``client_cert`` 與 ``client_key`` 是用戶端憑證。
  都沒有時連線不加密。
* ``status_code`` 是狀態的名稱。``OK`` 以外的狀態（包括 ``UNAVAILABLE`` 與 ``DEADLINE_EXCEEDED``）都算失敗，
  除非 ``result_check_dict`` 指定了它，例如 ``{"status_code": "NOT_FOUND"}``。
* ``headers`` 與 ``trailers`` 是回應的 metadata；二進位值（``-bin``）在這裡是 base64 文字。

``timeout`` 是整個呼叫的時間。gRPC 會自己解析主機名稱，所以 DNS override 不適用，cassette 與追蹤也不適用。
