========
Security
========

Helpers to sign in, and checks for common weaknesses. Send probes only to servers you are allowed to test.

Signing in
----------

.. code-block:: python

   from je_api_testka.security import basic_auth_header, bearer_token_header, build_jwt

   basic_auth_header("ann", "secret")                 # {'Authorization': 'Basic ...'}
   bearer_token_header("abc.def.ghi")                 # {'Authorization': 'Bearer abc.def.ghi'}
   build_jwt({"sub": "ann"}, "signing-key")           # needs the security extra

``aws_sigv4_headers(method, url, region, service, access_key, secret_key)`` signs a request for AWS; it needs the ``security`` extra
too. In an action file, keep the result with ``extract``, see :doc:`Action files <../executor/executor_doc>`.

OAuth 2.0
~~~~~~~~~

.. code-block:: json

   [
     ["AT_fetch_oauth2_token", {"token_url": "{{auth}}/token", "client_id": "app", "client_secret": "{{secret}}",
                                "extract": {"token": "result.access_token"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me",
                             "headers": {"Authorization": "Bearer {{token}}"}}]
   ]

.. code-block:: python

   import os

   from je_api_testka.security import fetch_oauth2_token

   answer = fetch_oauth2_token(
       "https://auth.example.invalid/token", "app", os.environ["CLIENT_SECRET"], {"scope": "read"})
   headers = {"Authorization": f"Bearer {answer['access_token']}"}

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Option
     - Meaning
   * - ``grant``
     - The form fields of the grant. Without a ``grant_type`` it is ``client_credentials``; others are ``{"grant_type": "password", "username": ..., "password": ...}`` and ``{"grant_type": "refresh_token", "refresh_token": ...}``
   * - ``auth_style``
     - ``basic`` sends the client's credentials in a header (default), ``body`` in the form
   * - ``client_secret``
     - Leave it out for a public client

Redirects are not followed. An answer without a token raises, with the ``error`` and ``error_description`` of the endpoint. The token
and the client secret are not logged, recorded or written to a cassette. With ``--cassette-mode replay`` no token is fetched and a
placeholder is used.

Checks
------

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.security import cors_preflight, scan_security_headers

   result = test_api_method_requests("get", "https://api.example.invalid/")
   if result is not None:
       for finding in scan_security_headers(result["response_data"]["headers"]):
           print(finding.header, finding.severity, finding.message)

   cors_preflight("https://api.example.invalid/items", origin="https://app.example.invalid", method="GET")

``scan_security_headers`` looks for missing headers such as HSTS, CSP and ``nosniff``. ``cors_preflight`` asks as a browser would and
reports rules that are too open.

Probes
------

.. code-block:: python

   from je_api_testka.security import probe_rate_limit, probe_ssrf

   limit = probe_rate_limit("https://api.example.invalid/items", burst=20)
   limit.triggered, limit.triggered_at_attempt, limit.retry_after

   probe_ssrf("https://api.example.invalid/fetch", parameter="url")

``probe_rate_limit`` sends a few requests one after the other and stops at the first 429. It shows whether there is a limit; it is
no load test. ``probe_ssrf`` puts addresses of the server itself, its network and cloud metadata into a parameter and reports
every answer below 400.

Odd input
---------

.. code-block:: python

   from je_api_testka.security import fuzz_string_inputs, fuzz_value_pool

   fuzz_string_inputs(limit=50)
   for payload in fuzz_value_pool({"name": "ann", "age": 30}, fields=["name"]):
       print(payload)

give strings that often break input handling, alone or in place of a field.

Packages with known weaknesses
------------------------------

``run_pip_audit()`` runs ``pip-audit`` for the installed packages and returns its findings. Install it with ``pip install pip-audit``.

What APITestka does with your secrets
-------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - Where
     - What happens
   * - :doc:`Log <../configuration/configuration_doc>`
     - No header values, bodies or variables; credentials in URLs are masked
   * - :doc:`Reports <../report/report_doc>`
     - Masked by name, unless you turn that off
   * - :doc:`Cassettes <../connection/connection_doc>`
     - No request headers, cookies masked; URLs and bodies as they are
   * - :doc:`Profiles <../data_layer/data_layer_doc>`
     - ``{"$env": "NAME"}`` keeps the value out of the file
   * - :doc:`Test record <../test_record/test_record_doc>`
     - As they were sent, in memory only

To report a weakness in APITestka itself, see
`SECURITY.md <https://github.com/Jeffrey-Automations/APITestka/blob/main/SECURITY.md>`__.
