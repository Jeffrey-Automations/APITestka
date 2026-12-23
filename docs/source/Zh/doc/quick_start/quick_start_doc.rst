========
快速開始
========

一個測試就是一個請求，加上回應必須符合的條件。可以寫成 JSON、Python，或 pytest 測試；三者使用同一個引擎。

寫成動作檔
----------

把以下內容存成 ``smoke.json``。一個動作就是一個命令加上它的參數。

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {
         "http_method": "get",
         "test_url": "https://httpbin.org/get",
         "result_check_dict": {
           "status_code": 200,
           "headers.Content-Type": {"$contains": "json"},
           "request_time_sec": {"$lt": 5}
         }
       }]
     ]
   }

.. code-block:: bash

   apitestka validate smoke.json                    # finds typing mistakes, sends nothing
   apitestka run smoke.json --report html:smoke     # runs it and writes smoke.html

全部通過時不會印出任何東西，結束碼是 0。把 ``200`` 改成 ``201`` 再執行一次：它會指出是哪個請求、哪項檢查，並以 1 結束。

.. code-block:: text

   apitestka run: FAILED GET https://httpbin.org/get: APIAssertException('status_code: value should be 201 but value was 200')

``apitestka scaffold https://httpbin.org/get smoke.json`` 可以為任何 URL 寫出這樣的檔案。

用 Python
---------

.. code-block:: python

   from je_api_testka import generate_html_report, test_api_method_requests, test_record_instance

   result = test_api_method_requests(
       "get", "https://httpbin.org/get", result_check_dict={"status_code": 200})

   if result is None:                                     # the request or a check failed
       print(test_record_instance.error_record_list[-1])
   else:
       print(result["response_data"]["json"])

   generate_html_report("smoke")

失敗的請求不會丟出例外，而是回傳 ``None``，並保留在\ :doc:`測試紀錄 <../test_record/test_record_doc>`\ 裡，所以後面的請求仍會執行，報告也會列出全部結果。

用 pytest
---------

.. code-block:: python

   from je_api_testka import test_api_method_requests


   def test_health(apitestka_record):
       test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
       assert not apitestka_record.error_record_list

檔名為 ``smoke.apitestka.json`` 的動作檔本身就是一個 pytest 測試。見 :doc:`pytest <../pytest/pytest_doc>`。

用視窗
------

.. code-block:: bash

   pip install "je_api_testka[gui]"
   python -m je_api_testka.gui.main_window

見 :doc:`GUI <../gui/gui_doc>`。

下一步
------

* :doc:`教學 <../getting_started/getting_started_doc>`：登入、串接請求、清理、切換環境。
* :doc:`動作檔 <../executor/executor_doc>`：動作可以寫的所有內容。
* :doc:`檢查 <../assertion/assertion_doc>`：路徑、運算子、schema 與快照。
* :doc:`匯入 <../importing/importing_doc>`：從 OpenAPI 文件、Postman collection、HAR 錄製或 cURL 指令開始。
