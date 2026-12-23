=====================================
Remote Automation (Socket Server)
=====================================

APITestka includes a TCP socket server for remote command execution.

Starting the Server
-------------------

.. code-block:: python

   from je_api_testka import start_apitestka_socket_server

   # Start the socket server (default: localhost:9939)
   server = start_apitestka_socket_server(host="localhost", port=9939)

Clients can send JSON-formatted action lists via TCP, and the server will
execute them and return results. Send ``quit_server`` to shut down the server.

CLI Usage
---------

.. code-block:: bash

   python -m je_api_testka.utils.socket_server.api_testka_socket_server localhost 9939

Asking for a secret
-------------------

Whoever can connect to the server can run actions. With a secret, a request must start with the line
``AUTH <secret>``, and the action list or ``quit_server`` follows it; anything else is answered with
``auth error`` and is not run.

.. code-block:: bash

   APITESTKA_SOCKET_TOKEN=... python -m je_api_testka.utils.socket_server.api_testka_socket_server

.. code-block:: python

   server = start_apitestka_socket_server(secret=os.environ["MY_SECRET"])   # instead of the variable

   client.sendall(f"AUTH {secret}\n{json.dumps(actions)}".encode("utf-8"))

The secret is ASCII text without whitespace. The connection is not encrypted, so the secret does not replace a
trusted network: starting on an address other machines can reach without a secret writes a warning to the log.
Requests are not written to the log, only their size.
