==========
模擬伺服器
==========

模擬伺服器用來代替尚未完成、需要付費，或無法刻意讓它出錯的服務。它在你的機器上提供 HTTP、WebSocket 與 gRPC。它是測試工具，請不要
放在公開的位址上。

使用設定檔
----------

.. code-block:: bash

   apitestka mock --config mock.json --port 8090

.. code-block:: json

   {
     "http": {
       "routes": [
         {"rule": "/health", "body": {"ok": true}},
         {"rule": "/items", "methods": ["POST"], "status": 201, "body": {"id": 7, "name": "{{request.json.name}}"}}
       ],
       "openapi": "spec.json"
     },
     "websocket": {"port": 8765, "routes": {"/chat": {"greeting": "hi", "replies": {"ping": "pong"}}}},
     "grpc": {"port": 50051, "methods": {
       "/shop.Catalog/Get": {"response": {"id": 1}},
       "/shop.Catalog/List": {"stream": [{"id": 1}, {"id": 2}]},
       "/shop.Catalog/Delete": {"error": {"code": "PERMISSION_DENIED", "details": "read only"}}
     }}
   }

每個區段都可以省略。伺服器監聽 ``127.0.0.1``，可用 ``--host`` 更改。HTTP 路由需要 ``rule``，另外可以有 ``body``、``status`` 與
``methods``。``openapi`` 的路徑相對於這個檔案。WebSocket 與 gRPC 區段需要各自的 :doc:`extra <../installation/installation_doc>`。

從 Python 使用
--------------

.. code-block:: python

   import requests

   from je_api_testka.utils.mock_server.flask_mock_server import FlaskMockServer

   server = FlaskMockServer("127.0.0.1", 0)                       # port 0 takes any free port
   server.add_router({"/health": lambda: {"ok": True}}, methods=["GET"])
   url = server.start_in_background()
   try:
       requests.get(f"{url}/health", timeout=5).json()            # {'ok': True}
   finally:
       server.stop()

請在第一個請求之前加入所有路由。``start_mock_server()`` 則在目前的執行緒提供服務，不會返回。``flask_mock_server_instance`` 是一個
現成的 ``localhost:8090`` 伺服器，動作命令使用的就是它。在 pytest 裡請使用 fixture :doc:`apitestka_mock_server <../pytest/pytest_doc>`。

路由的種類
----------

以下範例使用上面的 ``server``。

函式
~~~~

``add_router`` 接受 Flask 的規則與 view 函式；``request`` 就是 Flask 的 ``request``：

.. code-block:: python

   from je_api_testka import flask_mock_server_instance, request


   def search():
       return {"query": request.args.get("q"), "hits": []}


   flask_mock_server_instance.add_router({"/search": search}, methods=["GET"])

固定內容
~~~~~~~~

.. code-block:: python

   server.add_template_route("/hello", {"path": "{{request.path}}", "user": "{{user}}"}, status=200, methods=["GET"])

placeholder 會用請求（``request.method``、``request.path``、``request.json.NAME``）與\ :doc:`變數 <../data_layer/data_layer_doc>`\ 填入。

規則
~~~~

由第一個條件成立的規則回應。都不成立時狀態碼是 404。

.. code-block:: python

   from je_api_testka.utils.mock_server.dynamic_router import json_match, static_response

   server.dynamic_router.add(json_match("user.role", "admin"), static_response({"ok": True}))
   server.dynamic_router.add(lambda request: True, static_response({"error": "forbidden"}, 403))
   server.add_dynamic_route("/access", methods=["POST"])

故障
~~~~

.. code-block:: python

   server.fault_injector.configure(latency_seconds=0.5, failure_probability=0.2, failure_status=503)

會讓 ``add_dynamic_route`` 的路由變慢，並讓一部分請求失敗。其他 view 請使用 ``server.fault_injector.wrap(view)``。

狀態
~~~~

``server.state`` 是給需要記住內容的 view 使用的儲存區，有 ``get``、``set``、``delete`` 與 ``clear``：

.. code-block:: python

   def visit():
       server.state.set("visits", server.state.get("visits", 0) + 1)
       return {"visits": server.state.get("visits")}


   server.add_router({"/visit": visit}, methods=["GET"])

Webhook
~~~~~~~

.. code-block:: python

   server.add_webhook("/hook")
   server.webhook_receiver.all()          # what was sent to it: method, path, headers, json, form, data
   server.webhook_receiver.clear()

會記住結果的 proxy
~~~~~~~~~~~~~~~~~~

.. code-block:: python

   server.add_proxy("https://api.example.invalid", "tape.json")

會把 ``/proxy/...`` 轉送到另一台伺服器一次，之後就用 ``tape.json`` 回應。``replay_only=True`` 則完全不轉送。

OpenAPI 文件
~~~~~~~~~~~~

``server.load_openapi(document)`` 會加入每個 operation，並以其回應的第一個範例作答。

WebSocket
---------

.. code-block:: python

   from je_api_testka.utils.mock_server.websocket_mock import WebSocketMockServer, WebSocketRoute

   with WebSocketMockServer(port=0) as ws:
       ws.add_route("/chat", WebSocketRoute(greeting="hi", replies={"ping": "pong"}))
       print(f"{ws.url}/chat")
       ws.received("/chat")                       # the text frames the route received

路由會問候新連線，用 ``replies`` 回覆已知的訊息，其餘交給 ``fallback``。回覆裡的 ``{{message}}`` 是收到的訊息，所以預設的 fallback 就是
回聲，``None`` 則不回應。``handler`` 函式可以取代兩者。未知的路徑會在握手前以 404 拒絕。

gRPC
----

.. code-block:: python

   from je_api_testka.utils.mock_server.grpc_stub import GrpcStubServer

   with GrpcStubServer(port=0) as mock:
       mock.add_unary_response("/shop.Catalog/Get", {"id": 1})
       mock.add_stream_responses("/shop.Catalog/List", [{"id": 1}, {"id": 2}])
       mock.add_error("/shop.Catalog/Delete", "PERMISSION_DENIED", "read only")
       print(mock.address)
       mock.received("/shop.Catalog/Get")         # the raw requests

方法以完整路徑提供，不需要編譯 stub。``bytes`` 會原樣送出，所以序列化好的 protobuf 可供產生出來的用戶端使用；文字是 UTF-8，其他值是
精簡 JSON。``register`` 接受一個由 bytes 到 bytes 的函式。在設定檔裡，``response_base64`` 存放原始位元組。

從動作檔使用
------------

.. code-block:: json

   [
     ["AT_mock_start_websocket_server", {"port": 8765, "routes": {"/chat": {"replies": {"ping": "pong"}}}}],
     ["AT_test_api_method_websocket", {"url": "ws://127.0.0.1:8765/chat", "messages": ["ping"]}],
     ["AT_mock_websocket_received", {"path": "/chat"}],
     ["AT_mock_stop_websocket_server"]
   ]

``AT_mock_start_grpc_server`` 的 ``methods`` 使用設定檔的格式。每一種模擬伺服器同時只能執行一個。``AT_start_flask_mock_server`` 會
一直等待，所以 HTTP 請在測試旁另外執行 ``apitestka mock``。
