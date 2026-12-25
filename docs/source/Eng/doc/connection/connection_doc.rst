==========
Connection
==========

How requests reach the server: recordings instead of the network, another address for a host, client certificates and proxies.

Record and replay
-----------------

A cassette is a file with the answers of a server. With it, tests run without the network and always see the same data:

.. code-block:: bash

   apitestka run tests/ --cassette tape.json                          # answer what it holds, record the rest
   apitestka run tests/ --cassette tape.json --cassette-mode replay   # never use the network
   apitestka run tests/ --cassette tape.json --cassette-mode record   # send everything again

In an action file, and in Python:

.. code-block:: json

   [
     ["AT_use_cassette", {"file_path": "tape.json", "mode": "replay"}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.example.invalid/items"}],
     ["AT_stop_cassette"]
   ]

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.connection import cassette_in_use

   with cassette_in_use("tape.json", mode="auto"):
       test_api_method_requests("get", "https://api.example.invalid/items")

* It covers the ``requests``, ``httpx`` and GraphQL commands. WebSocket, SSE and gRPC go to the network.
* A request is recognised by its method, URL and body. Headers are not compared, so another token gets the same answer; use a
  second cassette for that.
* A request that was sent several times keeps all its answers. A replay gives them in the same order, so a poll goes through the
  same states, and the last one answers everything after that.
* Request headers are not stored, and ``Set-Cookie`` values are masked. URLs and bodies are stored as they are, so record with
  test accounts, and look through a cassette before you share it.
* A replayed answer has no ``Content-Length`` and no ``Content-Encoding``, because its body is stored decoded.
* A request whose body is a stream is refused: it can be read only once.

Another address for a host
--------------------------

.. code-block:: bash

   apitestka run tests/ --dns api.example.invalid=127.0.0.1

sends the requests for that host to another machine, for example to one server behind a load balancer. The certificate and the
``Host`` header still go by the original name. In an action file use ``AT_set_dns_override`` with a ``mapping``, and
``AT_clear_dns_override``; in Python:

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.connection import dns_override

   with dns_override({"api.example.invalid": "127.0.0.1"}):
       test_api_method_requests("get", "https://api.example.invalid/health")

gRPC looks up names itself, so this does not apply to it.

Client certificates and proxies
-------------------------------

``cert``, ``proxies`` and ``verify`` mean the same on every HTTP command:

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "https://api.example.invalid/items",
     "cert": "client.pem",
     "proxies": {"https": "http://proxy.example.invalid:8080"},
     "verify": "company-ca.pem"
   }]

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Option
     - Meaning
   * - ``cert``
     - A file with the certificate and its key; in Python also a pair of files, ``("client.crt", "client.key")``
   * - ``proxies``
     - One URL, or a URL per scheme
   * - ``verify``
     - The certificates to trust. ``false`` accepts any server; use it only for a test server with a certificate of its own

``ConnectionOptions`` holds them for many calls in Python:

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.connection import ConnectionOptions, apply_to_requests_kwargs

   options = ConnectionOptions(cert=("client.crt", "client.key"), verify="company-ca.pem")
   test_api_method_requests("get", "https://api.example.invalid/items", **apply_to_requests_kwargs(options, {"timeout": 5}))

``apply_to_httpx_kwargs`` does the same for the ``httpx`` functions.

Requests of your own
--------------------

``Cassette`` and ``replay_or_record`` record what another client sends:

.. code-block:: python

   import requests

   from je_api_testka.connection import Cassette, CassetteRecord, replay_or_record

   URL = "https://api.example.invalid/items"


   def send():
       return requests.get(URL, timeout=5)


   def to_record(answer) -> CassetteRecord:
       return CassetteRecord(method="GET", url=URL, request_body="",
                             response_status=answer.status_code, response_body=answer.text)


   record = replay_or_record(Cassette("tape.json"), "GET", URL, "", send, to_record)
