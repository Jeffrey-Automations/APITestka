==================
Connection Layer
==================

ConnectionOptions
-----------------

Centralised mTLS, proxies, and SSL knobs that can be merged into either the
``requests`` or ``httpx`` kwargs without each wrapper having to know about
every option.

.. code-block:: python

   from je_api_testka.connection import (
       ConnectionOptions, apply_to_requests_kwargs,
   )

   options = ConnectionOptions(
       cert=("client.crt", "client.key"),     # mTLS
       proxies={"https": "http://proxy:8080"},
       verify="/etc/ssl/ca.pem",
   )
   merged = apply_to_requests_kwargs(options, {"timeout": 5})

``cert``, ``proxies`` and ``verify`` mean the same on the ``requests`` and both ``httpx`` backends, also when
they are given directly as keyword arguments of a request. For httpx the client certificate goes into the TLS
context and each proxy becomes a transport of the client. ``proxies`` is one URL or a mapping from scheme to URL.

DNS override
------------

A context manager that patches ``socket.getaddrinfo`` so specific hostnames
resolve to a chosen IP for the duration of the block. Useful for hitting
staging endpoints with prod IPs without editing ``/etc/hosts``.

.. code-block:: python

   from je_api_testka.connection import dns_override

   with dns_override({"api.example.invalid": "127.0.0.1"}):
       test_api_method_requests("get", "https://api.example.invalid/health")

VCR-style cassette
------------------

Record HTTP request/response pairs to a JSON file, then replay them on
later runs to make tests offline-deterministic.

.. code-block:: python

   from je_api_testka.connection import Cassette, CassetteRecord, replay_or_record

   cassette = Cassette("tape.json")

   def perform_request():
       return live_response

   def extract(live):
       return CassetteRecord(
           method="GET", url="https://x.invalid", request_body="",
           response_status=live.status_code, response_body=live.text,
       )

   replay_or_record(cassette, "GET", "https://x.invalid", "", perform_request, extract)

For a whole run
---------------

The override and the cassette can be switched on without wrapping requests in Python: in an action file with
``AT_set_dns_override`` and ``AT_use_cassette``, on the command line with ``--dns`` and ``--cassette``, or from
Python with ``set_dns_override`` and ``use_cassette`` (``cassette_in_use`` for a ``with`` block).

.. code-block:: bash

   apitestka run tests/ --cassette tape.json                          # answer what it holds, record the rest
   apitestka run tests/ --cassette tape.json --cassette-mode replay   # never use the network
   apitestka run tests/ --cassette tape.json --cassette-mode record   # send everything again
   apitestka run tests/ --dns api.example.invalid=127.0.0.1

What to know about a cassette in use:

* It covers the ``requests``, ``httpx`` and GraphQL backends. WebSocket, SSE and gRPC go to the network.
* A request is recognised by its method, URL and body. Headers are not compared, so the same URL with
  another token gets the same answer; use a second cassette for that.
* A request that was sent several times keeps all its responses. A replay gives them in the same order, so a poll
  goes through the same states, and the last one answers everything after that.
* Request headers are not stored and ``Set-Cookie`` values are masked. URLs, request bodies and response bodies
  are stored as they are, so record with test accounts and look through a cassette before sharing it. A replayed
  response has no ``Content-Length`` or ``Content-Encoding`` header: its body is stored decoded.
* A request whose body is a stream is refused, because it could be read only once.

With a DNS override the certificate and the ``Host`` header still go by the original name.

Executor commands
-----------------

* ``AT_use_cassette`` (``file_path``, ``mode``: ``auto``, ``replay`` or ``record``)
* ``AT_stop_cassette``
* ``AT_set_dns_override`` (``mapping``)
* ``AT_clear_dns_override``
* ``AT_cassette_lookup``
* ``AT_cassette_record``
