==============
OpenAPI 與測試
==============

測試知道 API 實際怎麼運作，OpenAPI 文件則寫著它應該怎麼運作。APITestka 兩個方向都支援：把錄到的請求描述成文件，也能把文件和測試
實際做的事比對。

描述錄到的內容
--------------

.. code-block:: bash

   apitestka openapi --report run_success.json -o openapi.json
   apitestka openapi --run tests/ --title "Shop API" --api-version 2.0

``--report`` 接受以 ``--report json:run`` 寫出的報告，``--run`` 會先執行動作檔；兩者都可以重複。結果是 OpenAPI 3.1 文件，沒有 ``-o`` 時會
直接印出。沒有提供來源或路徑不存在時結束碼是 2；找不到任何成功的請求時是 1，而且不寫檔。

方法與路徑相同的請求會合併成一個 operation：每個出現過的狀態碼都有一個回應，查詢參數的名稱成為參數，JSON 或文字內容成為 schema。

.. code-block:: python

   from je_api_testka.spec import build_openapi, export_openapi, infer_schema, load_report_records, records_to_openapi

   records_to_openapi(title="Shop API", version="0.1.0")          # from the test record
   build_openapi(["run_success.json"], title="Shop API")          # from the record and saved reports
   export_openapi("openapi.json", ["run_success.json"])           # the same, written to a file
   records = load_report_records("run_success.json")
   infer_schema({"id": 7, "tags": ["new"]})                       # JSON Schema of one sample

讓文件與測試保持一致
--------------------

``apitestka spec check`` 需要你放在版本庫裡的文件，以及一次測試執行：

.. code-block:: bash

   apitestka spec check openapi.json --run tests/ --min-coverage 0.8 \
       --missing-actions tests/generated.json --inferred-spec build/openapi.inferred.json

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - 問題
     - 做法
   * - 回應符合文件嗎？
     - 檢查每個錄到的請求：operation 存在、查詢參數已宣告且必填的有送出、請求內容符合、狀態碼已宣告、回應內容符合。文件沒有的請求會列為未記載，例如 ``GET /orders/{id}``
   * - 哪些沒有測試碰到？
     - 列出沒有請求的 operation；``--min-coverage``\ （0 到 1）是必須涵蓋的比例
   * - 缺少哪些測試？
     - ``--missing-actions`` 為沒有測試的 operation 寫出動作，內容取自文件的範例與 schema；有選擇 :doc:`AI 後端 <../ai/ai_doc>`\ 時由它產生
   * - 測試會怎麼描述？
     - ``--inferred-spec`` 寫出測試所描述的文件，沿用你的路徑模板、``info`` 與 ``servers``。取代任何內容之前請先審閱

有請求不符合、有未記載的 operation 或涵蓋率太低時以 1 結束。``--json`` 以 JSON 印出報告。在動作檔裡的寫法是：

.. code-block:: json

   ["AT_check_spec_against_tests", {"spec_path": "openapi.json", "min_coverage": 0.8,
                                    "missing_actions_path": "tests/generated.json"}]

在 Python 裡：

.. code-block:: python

   from je_api_testka.spec import load_report_records
   from je_api_testka.spec.spec_loop import check_records_against_spec, infer_spec_from_tests, missing_test_actions
   from je_api_testka.utils.file_process.document_file import read_document

   spec = read_document("openapi.json")
   records = load_report_records("run_success.json")
   report = check_records_against_spec(records, spec)
   report.coverage, report.covered, report.uncovered, report.undocumented, report.problems
   report.failures(min_coverage=0.8)
   actions = missing_test_actions(spec, report)
   inferred = infer_spec_from_tests(records, spec)

從文件產生測試
--------------

:doc:`匯入 <../importing/importing_doc>`\ 會把文件的每個 operation 變成一個請求。要比較兩個版本的文件，見\ :doc:`比較 <../diff/diff_doc>`。
