=============
Socket Server
=============

The socket server runs action lists that other programs send over TCP. Whoever can connect to it can run them, so keep it on
``localhost`` or a network you trust, and ask for a secret.

.. code-block:: bash

   APITESTKA_SOCKET_TOKEN=... python -m je_api_testka.utils.socket_server.api_testka_socket_server localhost 9939

.. code-block:: python

   import json
   import os
   import socket

   from je_api_testka import start_apitestka_socket_server

   secret = os.environ["MY_SECRET"]
   server = start_apitestka_socket_server(host="localhost", port=9939, secret=secret)

   with socket.create_connection(("localhost", 9939)) as client:
       client.sendall(f"AUTH {secret}\n{json.dumps([['AT_fake_uuid']])}".encode("utf-8"))
       print(client.recv(8192).decode("utf-8"))

* The first line of a request is ``AUTH <secret>``, and the action list follows. Anything else is answered with ``auth error`` and is
  not run. Without a secret, the request is only the action list.
* The secret is ASCII text without spaces. The connection is not encrypted, so a secret does not replace a trusted network.
* Starting without a secret on an address that other machines can reach writes a warning to the log.
* ``quit_server`` instead of an action list ends the server.
* The log names the size of a request, not its content.
* The :doc:`package gate <../executor/executor_doc>` is closed here too.
