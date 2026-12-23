================
Result Assertion
================

Pass a ``result_check_dict`` to automatically assert response fields:

.. code-block:: python

   from je_api_testka import test_api_method_requests

   # This will raise APIAssertException if status_code is not 200
   test_api_method_requests(
       "get",
       "http://httpbin.org/get",
       result_check_dict={"status_code": 200}
   )

Assertable Fields
-----------------

You can assert on any field in the response data:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Field
     - Description
   * - ``status_code``
     - HTTP status code
   * - ``text``
     - Response body as text
   * - ``content``
     - Response body as bytes
   * - ``headers``
     - Response headers
   * - ``cookies``
     - Response cookies
   * - ``encoding``
     - Response encoding
   * - ``elapsed``
     - Time elapsed for the request
   * - ``request_time_sec``
     - Request duration in seconds
   * - ``request_method``
     - HTTP method used
   * - ``request_url``
     - Request URL
   * - ``request_body``
     - Request body sent
   * - ``start_time``
     - Request start time
   * - ``end_time``
     - Request end time

Paths and operators
-------------------

A key can also be a dotted path below a field (``json.data.items[0].id``, ``headers.Content-Type``,
``cookies.session``) or a JSONPath over the JSON body (``$.items[*].id``, needs the ``schema`` extra). One
JSONPath match gives that value, several give the list of them. The JSON body is available for every status.

A value is compared for equality, unless it is an object whose keys all start with ``$``: then each key is
an operator and all of them must hold. Write ``{"$eq": {...}}`` to compare with an object that looks like that.

.. code-block:: python

   test_api_method_requests(
       "get",
       "https://api.example.invalid/items/7",
       result_check_dict={
           "status_code": {"$gte": 200, "$lt": 300},
           "json.data.id": 7,
           "headers.Content-Type": {"$regex": "^application/json"},
           "$.data.tags[*]": {"$contains": "new"},
       },
   )

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Operator
     - Meaning
   * - ``$eq``, ``$ne``
     - Equal, not equal
   * - ``$gt``, ``$gte``, ``$lt``, ``$lte``
     - Order; values of different types never match
   * - ``$in``, ``$not_in``
     - The value is, or is not, one of a list
   * - ``$contains``, ``$not_contains``
     - Substring, list item or object key
   * - ``$regex``
     - Regular expression found in the value
   * - ``$length``
     - Length: a number, or another operator object
   * - ``$type``
     - ``string``, ``integer``, ``number``, ``boolean``, ``object``, ``array`` or ``null``
   * - ``$exists``
     - ``true``: the path must exist; ``false``: it must not
   * - ``$schema``
     - JSON Schema the value must satisfy (``schema`` extra)

Expected error responses
------------------------

A 4xx or 5xx response is recorded as a failure, unless ``result_check_dict`` expects its ``status_code``.
Then it is judged by the checks like any other response:

.. code-block:: python

   result_check_dict={"status_code": 404, "json.error.code": "not_found"}
