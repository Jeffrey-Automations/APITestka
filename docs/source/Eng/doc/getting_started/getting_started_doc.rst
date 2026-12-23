========
Tutorial
========

This tutorial tests a small shop: log in, create an item, read it, delete it. The shop is a mock on your machine, so
nothing here needs a network.

1. Something to test
--------------------

Save this as ``mock.json`` and leave the server running in its own terminal.

.. code-block:: json

   {
     "http": {"routes": [
       {"rule": "/login", "methods": ["POST"], "body": {"access_token": "demo-token"}},
       {"rule": "/items", "methods": ["POST"], "status": 201, "body": {"id": 7, "name": "{{request.json.name}}"}},
       {"rule": "/items/7", "body": {"id": 7, "name": "pen", "price": 1.5}},
       {"rule": "/items/7", "methods": ["DELETE"], "status": 204}
     ]}
   }

.. code-block:: bash

   apitestka mock --config mock.json

2. The environment
------------------

What differs between machines belongs in a profile, not in the tests. Save this as ``dev.json``:

.. code-block:: json

   {
     "base": "http://127.0.0.1:8090",
     "user": "ann",
     "password": {"$env": "SHOP_PASSWORD"}
   }

``{"$env": "SHOP_PASSWORD"}`` reads the value from an environment variable, so the file can be committed.

3. The tests
------------

Save this as ``shop.json``:

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {
         "http_method": "post", "test_url": "{{base}}/login",
         "json": {"user": "{{user}}", "password": "{{password}}"},
         "extract": {"token": "json.access_token"}
       }],
       ["AT_test_api_method", {
         "http_method": "post", "test_url": "{{base}}/items",
         "headers": {"Authorization": "Bearer {{token}}"},
         "json": {"name": "pen"},
         "result_check_dict": {"status_code": 201, "json.name": "pen"},
         "extract": {"item": "json.id"}
       }],
       ["AT_test_api_method", {
         "http_method": "get", "test_url": "{{base}}/items/{{item}}",
         "headers": {"Authorization": "Bearer {{token}}"},
         "result_check_dict": {"status_code": 200, "json.price": {"$gt": 0}, "request_time_sec": {"$lt": 2}}
       }]
     ],
     "teardown": [
       ["AT_test_api_method", {
         "http_method": "delete", "test_url": "{{base}}/items/{{item}}",
         "headers": {"Authorization": "Bearer {{token}}"}
       }]
     ]
   }

* ``{{base}}`` is filled from the profile, ``{{token}}`` and ``{{item}}`` from the answers before.
* ``extract`` keeps a part of an answer for the actions after it.
* ``result_check_dict`` says what must hold. Without it, any status below 400 passes.
* ``teardown`` runs last, also when something before it failed.

4. Check, then run
------------------

.. code-block:: bash

   export SHOP_PASSWORD=secret                     # PowerShell: $env:SHOP_PASSWORD = "secret"
   apitestka validate shop.json --env dev.json
   apitestka run shop.json --env dev.json --report html:shop

Leave ``--env dev.json`` out of the first command to see what ``validate`` is for:

.. code-block:: text

   shop.json: api_testka[0]: the variable base is not set before this action

Open ``shop.html``. The password and the token are masked in it.

5. See it fail
--------------

Change ``{"$gt": 0}`` to ``{"$gt": 2}`` and run again:

.. code-block:: text

   apitestka run: FAILED GET http://127.0.0.1:8090/items/7: APIAssertException('json.price: should match $gt 2 but value was 1.5')

The item is deleted all the same, because that is in ``teardown``.

6. More than one case
---------------------

``AT_for_each_row`` runs actions once per row of a file. With ``names.csv``:

.. code-block:: text

   name
   pen
   ink

.. code-block:: json

   ["AT_for_each_row", {"data_file": "names.csv", "actions": [
     ["AT_test_api_method", {
       "http_method": "post", "test_url": "{{base}}/items", "json": {"name": "{{name}}"},
       "result_check_dict": {"status_code": 201, "json.name": "{{name}}"}
     }]
   ]}]

7. In your pipeline
-------------------

.. code-block:: bash

   apitestka run shop.json --env ci.json --report junit:junit.xml

The exit status is 1 when anything failed, and most CI systems show a JUnit file. See :doc:`Continuous integration <../ci/ci_doc>`.

A folder for a project
----------------------

.. code-block:: bash

   apitestka create my_project

writes a ``keyword`` folder with example action files and an ``executor`` folder with Python scripts that run them. See
:doc:`Project folder <../project/project_doc>`.
