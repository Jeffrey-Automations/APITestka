====
比較
====

比較可以找出沒有人寫檢查的變化。

兩個回應
--------

.. code-block:: python

   from je_api_testka.diff import diff_payloads

   diff = diff_payloads({"a": 1, "b": 2, "at": "10:01"}, {"a": 1, "b": 3, "at": "10:02"}, ignore_paths=["at"])
   diff.changed      # {'b': (2, 3)}
   diff.added        # {}
   diff.removed      # {}
   diff.is_empty     # False

資料可以是兩筆\ :doc:`紀錄 <../test_record/test_record_doc>`\ 的 ``json``，例如同一個請求在兩個環境的結果。:doc:`GUI <../gui/gui_doc>` 的 **紀錄與報告** 頁面也能比較兩個
回應。要和存下的回應比較，請用\ :doc:`快照 <../assertion/assertion_doc>`。

兩份 OpenAPI 文件
-----------------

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

回應時間
--------

.. code-block:: python

   from je_api_testka.diff.sla_check import ResponseSLA, assert_sla

   assert_sla(sla=ResponseSLA(max_ms=2000, p95_ms=1500))      # the requests recorded so far

有請求超過 ``max_ms``，或第 95 百分位數高於 ``p95_ms`` 時，會丟出 ``APIAssertException``。在動作檔裡：

.. code-block:: json

   ["AT_assert_sla", {"sla": {"max_ms": 2000, "p95_ms": 1500}}]

要和先前執行的時間比較，見\ :doc:`趨勢 <../report/report_doc>`；要比較兩次執行失敗的項目，見該頁的 ``diff_runs``。
