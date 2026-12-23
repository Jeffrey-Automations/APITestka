============================
Extra Protocol Backends
============================

In addition to the stock ``requests`` and ``httpx`` HTTP backends, APITestka
ships four lightweight wrappers for common modern protocols.

WebSocket (optional)
---------------------

Install the optional dependency:

.. code-block:: bash

   pip install 'je_api_testka[websocket]'

Send-then-receive helper, sync or async:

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

The record has ``messages_received``, ``json`` (every reply, parsed when it is JSON) and ``text``. Check them with
``result_check_dict``, for example ``{"json[0].type": "welcome"}``.

Server-Sent Events
------------------

``iter_sse_events`` is a generator over an SSE stream. ``test_api_method_sse``
captures up to ``max_events`` events and stores the result into the global
record.

.. code-block:: python

   from je_api_testka import iter_sse_events, test_api_method_sse

   for event in iter_sse_events("http://api/stream", max_events=5):
       print(event)

   record = test_api_method_sse("http://api/stream", max_events=5)

The record has ``events`` (``data``, ``event`` and ``id``), ``json`` (the data of each event, parsed when it is JSON),
``text``, ``status_code`` and ``headers``; ``result_check_dict`` and ``extract`` take the same paths:

.. code-block:: json

   ["AT_test_api_method_sse", {"url": "http://api/stream", "max_events": 2,
     "result_check_dict": {"events": {"$length": 2}, "json[0].state": "ready"},
     "extract": {"job": "json[0].job_id"}}]

GraphQL
-------

Thin wrapper that builds the JSON body and forwards to the httpx wrappers.

.. code-block:: python

   from je_api_testka import test_api_method_graphql, test_api_method_graphql_async

   test_api_method_graphql(
       "https://api/graphql",
       query="query Get($id: ID!) { user(id: $id) { id name } }",
       variables={"id": "42"},
   )

gRPC
----

``test_api_method_grpc`` (``AT_test_api_method_grpc``) calls a unary or server-streaming method by its path, without
generated code. It needs the ``grpc`` extra.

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

* With ``descriptor_set``, ``message`` is a JSON object that has to fit the request message, and ``json`` in the
  record is the response with the field names of the ``.proto`` file, defaults included. 64-bit integers are strings,
  as in protobuf's JSON mapping.
* Without one, ``bytes`` are sent unchanged, text as UTF-8 and any other value as JSON; a response is read as JSON or
  text. ``GrpcStubServer`` answers this way.
* A stream gives a list in ``json``. A descriptor set says which methods stream; without one set ``"stream": true``.
  Methods that take a stream of requests are not supported.
* ``tls`` uses the system's certificates, ``ca_file`` another authority, ``client_cert`` and ``client_key`` a client
  certificate. Without them the connection is not encrypted.
* ``status_code`` is the name of the status. Any status but ``OK``, ``UNAVAILABLE`` and ``DEADLINE_EXCEEDED``
  included, fails the call unless ``result_check_dict`` names it, as in ``{"status_code": "NOT_FOUND"}``.
* ``headers`` and ``trailers`` hold the response metadata; a binary value (``-bin``) is base64 text there.

``timeout`` is for the whole call. gRPC resolves host names itself, so a DNS override does not apply, and neither do
cassettes and tracing.
