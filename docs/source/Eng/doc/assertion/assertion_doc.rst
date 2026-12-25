======
Checks
======

``result_check_dict`` says what must hold for an answer. Every request command takes it: HTTP, WebSocket, SSE, GraphQL and gRPC.

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "https://api.example.invalid/items",
     "result_check_dict": {
       "status_code": {"$in": [200, 206]},
       "json.items[0].id": {"$type": "integer", "$gt": 0},
       "$.items[*].name": {"$length": {"$gte": 1}},
       "headers.Content-Type": {"$regex": "^application/json"},
       "request_time_sec": {"$lt": 2}
     }
   }]

Every entry must hold. The first one that does not is the reason of the failure.

What to check
-------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Key
     - What it is
   * - ``status_code``
     - The status
   * - ``json.data.items[0].id``
     - A value in the JSON body
   * - ``$.items[*].id``
     - A JSONPath over the JSON body (``schema`` extra). One match gives that value, several give their list
   * - ``headers.Content-Type``
     - A header; upper and lower case do not matter
   * - ``cookies.session``
     - A cookie
   * - ``text``, ``content``
     - The body as text, as bytes
   * - ``request_time_sec``
     - How long the request took
   * - ``request_url``, ``request_method``, ``request_body``
     - What was sent
   * - ``encoding``, ``elapsed``, ``start_time``, ``end_time``, ``history``
     - The other fields of the :doc:`test record <../test_record/test_record_doc>`

The JSON body is there for every status, so an error answer can be checked like any other. Messages of
:doc:`other protocols <../protocols/protocols_doc>` have keys of their own, such as ``events[0].data``.

How to check
------------

A plain value must be equal. An object whose keys all start with ``$`` holds operators, and all of them must hold:

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - Operator
     - Holds when
   * - ``$eq``, ``$ne``
     - The value is equal, is not equal
   * - ``$gt``, ``$gte``, ``$lt``, ``$lte``
     - It is greater, at least, less, at most; values of different types never match
   * - ``$in``, ``$not_in``
     - It is one of a list, is none of them
   * - ``$contains``, ``$not_contains``
     - It has this substring, list item or object key; does not have it
   * - ``$regex``
     - The regular expression is found in it
   * - ``$length``
     - It has this length: a number, or operators
   * - ``$type``
     - It is a ``string``, ``integer``, ``number``, ``boolean``, ``object``, ``array`` or ``null``
   * - ``$exists``
     - ``true``: the path is there; ``false``: it is not
   * - ``$schema``
     - It satisfies this JSON Schema (``schema`` extra)

To compare with an object that looks like operators, write ``{"$eq": {...}}``.

Expected errors
---------------

A status of 400 or more is a failure, unless ``status_code`` expects it:

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "https://api.example.invalid/items/0",
     "result_check_dict": {"status_code": 404, "json.error.code": "not_found"}
   }]

JSON Schema and JSONPath on any value
-------------------------------------

.. code-block:: python

   from je_api_testka import check_json_schema, check_jsonpath

   payload = {"data": {"id": 7}}
   check_json_schema(payload, {"type": "object", "required": ["data"]})
   check_jsonpath(payload, "$.data.id", expected=7)

Both raise ``APIAssertException`` and need the ``schema`` extra.

Snapshots
---------

``assert_snapshot`` stores a value the first time and compares with it from then on:

.. code-block:: python

   from je_api_testka import assert_snapshot

   assert_snapshot("user-by-id", {"id": 7, "seen_at": "10:02"}, ignore_keys=["seen_at"])

The files are in ``__snapshots__``, or in ``snapshot_dir``; commit them. ``update=True`` writes the new value.

Response times of a whole run
-----------------------------

.. code-block:: json

   ["AT_assert_sla", {"sla": {"max_ms": 2000, "p95_ms": 1500}}]

fails when a request that passed took longer than ``max_ms``, or the 95th percentile is above ``p95_ms``. To compare with earlier
runs, see :doc:`trends <../report/report_doc>`.
