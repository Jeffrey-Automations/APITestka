=============
HTTP Requests
=============

Three backends send HTTP requests. They take the same checks and keep the same record, so choose by what the request needs.

.. list-table::
   :header-rows: 1
   :widths: 28 25 46

   * - Python
     - Action command
     - Use it for
   * - ``test_api_method_requests``
     - ``AT_test_api_method``
     - The default, on ``requests``; has sessions and SOAP
   * - ``test_api_method_httpx``
     - ``AT_test_api_method_httpx``
     - The same on ``httpx``
   * - ``test_api_method_httpx_async``
     - ``AT_delegate_async_httpx``
     - Many requests at once from Python, and HTTP/2

WebSocket, SSE, GraphQL and gRPC have :doc:`their own commands <../protocols/protocols_doc>`.

Options
-------

.. code-block:: python

   from je_api_testka import test_api_method_requests

   test_api_method_requests(
       "post", "https://api.example.invalid/items",
       params={"dry_run": "1"},
       headers={"Accept": "application/json"},
       json={"name": "pen"},
       timeout=10,
       result_check_dict={"status_code": 201},
   )

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - Option
     - Meaning
   * - ``http_method``
     - ``get``, ``post``, ``put``, ``patch``, ``delete``, ``head`` or ``options``
   * - ``test_url``
     - A whole URL, with ``http://`` or ``https://``
   * - ``params``, ``headers``, ``cookies``
     - Query parameters, headers and cookies as objects
   * - ``json``, ``data``
     - A JSON body, or a form or raw body
   * - ``timeout``
     - Seconds, 5 by default
   * - ``verify``
     - Check the TLS certificate, ``true`` by default; a path names a CA bundle
   * - ``cert``, ``proxies``
     - Client certificate and proxies, see :doc:`Connection <../connection/connection_doc>`
   * - ``allow_redirects``
     - Follow redirects, ``false`` by default; ``follow_redirects`` on the ``httpx`` backends
   * - ``result_check_dict``
     - What must hold for the answer, see :doc:`Checks <../assertion/assertion_doc>`
   * - ``record_request_info``
     - ``false`` leaves a request that passed out of the record
   * - ``clean_record``
     - ``true`` empties the record first

Any other keyword goes to the library behind the backend.

Errors
------

A status of 400 or more is a failure unless ``result_check_dict`` expects it:

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/items/0",
     "result_check_dict": {"status_code": 404, "json.error.code": "not_found"}
   }]

A failed request returns ``None`` in Python and is kept in ``test_record_instance.error_record_list`` with the reason. It does
not raise, so the requests after it still run.

Authorization
-------------

.. code-block:: json

   [
     ["AT_basic_auth_header", {"username": "{{user}}", "password": "{{password}}",
                               "extract": {"basic": "result.Authorization"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me", "headers": {"Authorization": "{{basic}}"}}]
   ]

In Python, ``auth=("ann", "secret")`` works too; JSON has no tuples, so an action file sends the header. Tokens, OAuth 2.0, JWT
and AWS signatures are in :doc:`Security <../security_advanced/security_advanced_doc>`.

Sessions
--------

``session_get``, ``session_post`` and so on keep connections and cookies between requests (``requests`` backend):

.. code-block:: python

   from je_api_testka import test_api_method_requests

   test_api_method_requests("session_post", "https://api.example.invalid/login", json={"user": "ann"})
   test_api_method_requests("session_get", "https://api.example.invalid/me")     # sends the cookie of the login

All of them share one session of the process.

SOAP
----

``soap=True`` sends ``Content-Type: application/soap+xml`` unless ``headers`` names another type (``requests`` backend):

.. code-block:: python

   from je_api_testka import test_api_method_requests

   test_api_method_requests("post", "https://api.example.invalid/soap", soap=True, data="<soap:Envelope>...</soap:Envelope>")

Async and HTTP/2
----------------

.. code-block:: python

   import asyncio

   from je_api_testka import test_api_method_httpx_async


   async def main():
       urls = [f"https://api.example.invalid/items/{number}" for number in range(20)]
       return await asyncio.gather(*(test_api_method_httpx_async("get", url, http2=True) for url in urls))


   asyncio.run(main())

``http2=True`` needs ``pip install "httpx[http2]"``. ``AT_delegate_async_httpx`` runs the same function from an action file and waits
for it. To send the actions of a file at the same time, use :doc:`apitestka run --parallel <../runner/runner_doc>`.
