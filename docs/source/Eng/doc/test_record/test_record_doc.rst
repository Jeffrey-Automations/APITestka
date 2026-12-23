===========
Test Record
===========

Every request leaves a record in the process. Reports, trends, contracts and inferred documents are all made from it.

.. code-block:: python

   from je_api_testka import test_api_method_requests, test_record_instance

   test_api_method_requests("get", "https://httpbin.org/get")
   test_api_method_requests("get", "https://httpbin.org/status/500")

   passed = test_record_instance.test_record_list        # one dict per request that passed
   failed = test_record_instance.error_record_list       # [what was asked, the reason] per request that failed
   test_record_instance.clean_record()

Fields
------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Field
     - What it is
   * - ``status_code``
     - The status
   * - ``text``, ``content``
     - The body as text, as bytes
   * - ``json``
     - The body read as JSON, if it is
   * - ``headers``, ``cookies``, ``encoding``, ``history``
     - Headers, cookies, encoding and redirects of the answer
   * - ``request_method``, ``request_url``, ``request_body``
     - What was sent
   * - ``request_time_sec``, ``elapsed``
     - How long it took
   * - ``start_time``, ``end_time``
     - When

Records of :doc:`other protocols <../protocols/protocols_doc>` add their own, such as ``events`` and ``messages_received``.

The record holds passwords and tokens as they were sent. Reports mask them, see :doc:`Reports <../report/report_doc>`. It is one per process
and safe to use from several threads.

Records of one run
------------------

``RunContext`` keeps the requests of one run apart, in the format RequestRecord v1 that the other Automation projects share. It
needs a release of ``je_action_core`` with ``request_context``; without it, the import raises ``RuntimeError``.

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.utils.test_record.run_context import RunContext, use_run_context

   run = RunContext(source="apitestka", phase="functional", engine="requests")
   with use_run_context(run):
       test_api_method_requests("get", "http://localhost:8091/get")
   records_json = run.to_json()

* Bodies and headers are left out. ``from_legacy_record(..., capture_payload=True)`` takes them in and masks sensitive headers.
* A failed check keeps the actual status. A request that got no answer has null for what was not measured.
* A request that passed with ``record_request_info=False`` is left out; one that failed is kept.
* A wrong method, URL or option is a mistake in the test and gives no record here. A TLS failure stays one when another
  error wraps it.
* The end time is the start plus the measured duration, so setting the clock cannot turn the two around.
* ``clean_record()`` empties only the shared record, not a ``RunContext``.
