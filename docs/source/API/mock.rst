============
Mock Servers
============

Guide: :doc:`mock server <../Eng/doc/mock_server/mock_server_doc>`.

HTTP
----

.. currentmodule:: je_api_testka

.. py:data:: flask_mock_server_instance

   A server for ``localhost:8090``, the one the action commands use.

.. currentmodule:: je_api_testka.utils.mock_server.flask_mock_server

.. autoclass:: FlaskMockServer
   :members:

Parts of the HTTP mock
----------------------

.. currentmodule:: je_api_testka.utils.mock_server.dynamic_router

.. autoclass:: DynamicRouter
   :members:

.. autofunction:: json_match

.. autofunction:: static_response

.. currentmodule:: je_api_testka.utils.mock_server.fault_injection

.. autoclass:: FaultInjector
   :members:

.. currentmodule:: je_api_testka.utils.mock_server.stateful_store

.. autoclass:: StatefulStore
   :members:

.. currentmodule:: je_api_testka.utils.mock_server.webhook_receiver

.. autoclass:: WebhookReceiver
   :members:

WebSocket
---------

.. currentmodule:: je_api_testka.utils.mock_server.websocket_mock

.. autoclass:: WebSocketMockServer
   :members:

.. autoclass:: WebSocketRoute

gRPC
----

.. currentmodule:: je_api_testka.utils.mock_server.grpc_stub

.. autoclass:: GrpcStubServer
   :members:

Socket server
-------------

.. currentmodule:: je_api_testka

.. autofunction:: start_apitestka_socket_server
