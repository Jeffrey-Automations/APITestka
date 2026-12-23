==================
Importing Requests
==================

Start from what you already have. Every importer gives ordinary actions, so you can run, edit and check the result like a file
written by hand. The :doc:`GUI <../gui/gui_doc>` has them all on its **Import** page.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Source
     - How
   * - OpenAPI 3, JSON or YAML
     - ``apitestka import openapi.yaml actions.json``
   * - Postman 2.1 collection
     - ``apitestka import collection.json actions.json``
   * - HAR recording
     - ``convert_har("traffic.har")``, ``AT_convert_har``
   * - cURL command
     - ``curl_to_action("curl ...")``, ``AT_curl_to_action``

``apitestka import`` recognises the format itself; ``--format openapi`` or ``--format postman`` sets it. YAML needs the ``yaml`` extra.

OpenAPI
-------

.. code-block:: bash

   apitestka import openapi.yaml actions.json --base-url '{{base}}'
   apitestka run actions.json --var base=http://localhost:8000

Each operation becomes one request that expects the lowest 2xx status of the document. Path parameters, required query and
header parameters and the JSON body are filled from the document's examples, its defaults or the types of its schemas.
``--base-url`` replaces the server of the document; ``'{{base}}'`` leaves it to a variable.

To keep the document and the tests in step from then on, see :doc:`OpenAPI and tests <../spec_loop/spec_loop_doc>`.

Postman
-------

.. code-block:: bash

   apitestka import collection.json actions.json --profile dev.json
   apitestka run actions.json --env dev.json --var token=...

The import takes:

* folders, which become ``tags``;
* path and query parameters, headers, and raw, form, multipart and GraphQL bodies;
* basic, bearer, API key and OAuth 2.0 authorization, also when a folder or the collection sets it;
* the status that a test script expects with ``to.have.status(...)``.

Postman's ``{{name}}`` variables work as they are, and ``--profile`` writes the collection's own variables to an
:doc:`environment profile <../data_layer/data_layer_doc>`. What cannot be converted is listed on stderr, together with the variables you still have
to set: other script code, files to upload, variables like ``{{$guid}}`` and other kinds of authorization.

HAR and cURL
------------

Save a HAR file from the network tab of a browser, or from Charles or mitmproxy:

.. code-block:: python

   from je_api_testka import write_action_json
   from je_api_testka.integrations import convert_har, curl_to_action

   write_action_json("actions.json", convert_har("traffic.har"))
   curl_to_action("""curl -X POST https://api.example.invalid/items -H 'X-Team: shop' -d '{"name": "pen"}'""")

A body that is a JSON object or array is sent as ``json``, any other as ``data``. A recording holds the cookies and tokens of your
session, so look through the result before you commit it.
