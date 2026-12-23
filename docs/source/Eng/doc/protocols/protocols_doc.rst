===============
Other Protocols
===============

WebSocket, Server-Sent Events, GraphQL and gRPC have commands of their own. They take ``result_check_dict`` and ``extract`` like an
:doc:`HTTP request <../http/http_doc>`, and their records are in every report.

WebSocket
---------

Needs the ``websocket`` extra.

.. code-block:: json

   ["AT_test_api_method_websocket", {
     "url": "ws://127.0.0.1:8765/chat", "messages": ["ping"], "expected_replies": 1,
     "result_check_dict": {"messages_received[0]": "pong"}
   }]

It sends the messages and waits for the replies. ``messages_received`` holds them, ``json`` the same replies parsed when they are
JSON (``json[0].type``), and ``text`` all of them together. In Python there are ``test_api_method_websocket`` and
``test_api_method_websocket_async``.

Server-Sent Events
------------------

.. code-block:: json

   ["AT_test_api_method_sse", {
     "url": "https://api.example.invalid/stream", "max_events": 2,
     "result_check_dict": {"events": {"$length": 2}, "json[0].state": "ready"},
     "extract": {"job": "json[0].job_id"}
   }]

It reads until ``max_events`` have arrived. ``events`` holds ``data``, ``event`` and ``id`` of each, ``json`` the parsed data;
``status_code``, ``headers`` and ``text`` are there too. In Python, ``iter_sse_events`` gives the events one by one:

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

A GraphQL server answers 200 even when the query failed, so check ``json.errors`` as above. In Python there are
``test_api_method_graphql`` and ``test_api_method_graphql_async``; other options are those of the ``httpx`` backend.

gRPC
----

Needs the ``grpc`` extra. A method is called by its path, without generated code:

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

   * - Option in ``options``
     - Meaning
   * - ``descriptor_set``
     - The compiled ``.proto`` files. ``message`` is then a JSON object that must fit the request, and ``json`` is the response with the names of the ``.proto`` file, defaults included; 64-bit integers are strings
   * - ``stream``
     - ``true`` for a server-streaming method; not needed with a descriptor set. ``json`` is then a list
   * - ``tls``
     - Use TLS with the certificates of the system
   * - ``ca_file``
     - Trust another authority
   * - ``client_cert``, ``client_key``
     - A client certificate

Without a descriptor set, ``bytes`` are sent as they are, text as UTF-8 and other values as JSON, and the answer is read as JSON or
text. Without a TLS option the connection is not encrypted.

``status_code`` is the name of the status. Any status but ``OK`` fails, ``UNAVAILABLE`` and ``DEADLINE_EXCEEDED`` included, unless a
check names it: ``{"status_code": "NOT_FOUND"}``. ``headers`` and ``trailers`` hold the metadata of the answer; a binary value (``-bin``) is
base64 there. ``timeout`` is for the whole call.

Methods that take a stream of requests are not supported, and cassettes, DNS overrides and tracing do not apply to gRPC.

Something to test against
-------------------------

The :doc:`mock server <../mock_server/mock_server_doc>` also answers WebSocket and gRPC.
