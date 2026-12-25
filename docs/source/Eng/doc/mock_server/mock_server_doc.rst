===========
Mock Server
===========

A mock stands in for a service that is not ready, costs money or cannot be made to fail. It serves HTTP, WebSocket and gRPC
on your machine. It is a test tool: do not put it on a public address.

From a file
-----------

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

Every section is optional. The server listens on ``127.0.0.1``; ``--host`` changes that. An HTTP route has a ``rule`` and optionally a
``body``, a ``status`` and ``methods``. The path of ``openapi`` is relative to this file. The sections for WebSocket and gRPC need
their :doc:`extras <../installation/installation_doc>`.

From Python
-----------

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

Add every route before the first request. ``start_mock_server()`` serves in the calling thread instead and does not return.
``flask_mock_server_instance`` is a ready server for ``localhost:8090``, the one the action commands use. In pytest, take the fixture
:doc:`apitestka_mock_server <../pytest/pytest_doc>`.

Kinds of routes
---------------

The examples below use the ``server`` from above.

A function
~~~~~~~~~~

``add_router`` takes Flask rules and view functions; ``request`` is Flask's:

.. code-block:: python

   from je_api_testka import flask_mock_server_instance, request


   def search():
       return {"query": request.args.get("q"), "hits": []}


   flask_mock_server_instance.add_router({"/search": search}, methods=["GET"])

A body
~~~~~~

.. code-block:: python

   server.add_template_route("/hello", {"path": "{{request.path}}", "user": "{{user}}"}, status=200, methods=["GET"])

Placeholders are filled from the request (``request.method``, ``request.path``, ``request.json.NAME``) and from the
:doc:`variables <../data_layer/data_layer_doc>`.

Rules
~~~~~

The first rule whose condition holds answers. Without one the status is 404.

.. code-block:: python

   from je_api_testka.utils.mock_server.dynamic_router import json_match, static_response

   server.dynamic_router.add(json_match("user.role", "admin"), static_response({"ok": True}))
   server.dynamic_router.add(lambda request: True, static_response({"error": "forbidden"}, 403))
   server.add_dynamic_route("/access", methods=["POST"])

Faults
~~~~~~

.. code-block:: python

   server.fault_injector.configure(latency_seconds=0.5, failure_probability=0.2, failure_status=503)

slows down the routes of ``add_dynamic_route`` and lets a part of the requests fail. For another view, use
``server.fault_injector.wrap(view)``.

State
~~~~~

``server.state`` is a store for views that must remember something, with ``get``, ``set``, ``delete`` and ``clear``:

.. code-block:: python

   def visit():
       server.state.set("visits", server.state.get("visits", 0) + 1)
       return {"visits": server.state.get("visits")}


   server.add_router({"/visit": visit}, methods=["GET"])

Webhooks
~~~~~~~~

.. code-block:: python

   server.add_webhook("/hook")
   server.webhook_receiver.all()          # what was sent to it: method, path, headers, json, form, data
   server.webhook_receiver.clear()

A proxy that remembers
~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

   server.add_proxy("https://api.example.invalid", "tape.json")

forwards ``/proxy/...`` to the other server once and answers from ``tape.json`` from then on. ``replay_only=True`` never forwards.

An OpenAPI document
~~~~~~~~~~~~~~~~~~~

``server.load_openapi(document)`` adds every operation and answers with the first example of its responses.

WebSocket
---------

.. code-block:: python

   from je_api_testka.utils.mock_server.websocket_mock import WebSocketMockServer, WebSocketRoute

   with WebSocketMockServer(port=0) as ws:
       ws.add_route("/chat", WebSocketRoute(greeting="hi", replies={"ping": "pong"}))
       print(f"{ws.url}/chat")
       ws.received("/chat")                       # the text frames the route received

A route greets a new connection, answers known messages from ``replies`` and the rest with ``fallback``. ``{{message}}`` in a reply
is the message received, so the default fallback is an echo, and ``None`` sends nothing. A ``handler`` function can replace both.
An unknown path is refused with 404 before the handshake.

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

Methods are served by their full path, without compiled stubs. ``bytes`` are sent as they are, so serialized protobuf works with
generated clients; text is UTF-8 and any other value compact JSON. ``register`` takes a function from bytes to bytes. In a
config file, ``response_base64`` holds raw bytes.

From action files
-----------------

.. code-block:: json

   [
     ["AT_mock_start_websocket_server", {"port": 8765, "routes": {"/chat": {"replies": {"ping": "pong"}}}}],
     ["AT_test_api_method_websocket", {"url": "ws://127.0.0.1:8765/chat", "messages": ["ping"]}],
     ["AT_mock_websocket_received", {"path": "/chat"}],
     ["AT_mock_stop_websocket_server"]
   ]

``AT_mock_start_grpc_server`` takes ``methods`` in the form of the config file. One mock of each kind runs at a time.
``AT_start_flask_mock_server`` blocks, so for HTTP run ``apitestka mock`` next to the tests.
