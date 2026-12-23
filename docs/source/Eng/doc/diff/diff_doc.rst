=========
Comparing
=========

Comparing finds changes that nobody wrote a check for.

Two answers
-----------

.. code-block:: python

   from je_api_testka.diff import diff_payloads

   diff = diff_payloads({"a": 1, "b": 2, "at": "10:01"}, {"a": 1, "b": 3, "at": "10:02"}, ignore_paths=["at"])
   diff.changed      # {'b': (2, 3)}
   diff.added        # {}
   diff.removed      # {}
   diff.is_empty     # False

The payloads can be the ``json`` of two :doc:`records <../test_record/test_record_doc>`, for example of the same request to two environments. The
**Records & Reports** page of the :doc:`GUI <../gui/gui_doc>` compares two answers as well. To compare with a stored answer, use a
:doc:`snapshot <../assertion/assertion_doc>`.

Two OpenAPI documents
---------------------

.. code-block:: python

   from je_api_testka.diff import diff_openapi_specs
   from je_api_testka.spec import openapi_changelog
   from je_api_testka.utils.file_process.document_file import read_document

   before, after = read_document("openapi.v1.json"), read_document("openapi.v2.json")
   drift = diff_openapi_specs(before, after)
   drift.added_paths, drift.removed_paths
   drift.added_operations, drift.removed_operations
   drift.schema_changes                                # by "METHOD /path"
   print(openapi_changelog(before, after))             # the same as Markdown

Response times
--------------

.. code-block:: python

   from je_api_testka.diff.sla_check import ResponseSLA, assert_sla

   assert_sla(sla=ResponseSLA(max_ms=2000, p95_ms=1500))      # the requests recorded so far

It raises ``APIAssertException`` when a request took longer than ``max_ms``, or the 95th percentile is above ``p95_ms``. In an action
file:

.. code-block:: json

   ["AT_assert_sla", {"sla": {"max_ms": 2000, "p95_ms": 1500}}]

To compare the times of a run with those before it, see :doc:`trends <../report/report_doc>`; to compare what failed in two runs, see
``diff_runs`` there.
