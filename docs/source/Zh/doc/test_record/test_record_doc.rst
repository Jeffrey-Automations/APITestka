========
測試紀錄
========

每個請求都會在行程裡留下一筆紀錄。報告、趨勢、契約與反推出來的文件都由它產生。

.. code-block:: python

   from je_api_testka import test_api_method_requests, test_record_instance

   test_api_method_requests("get", "https://httpbin.org/get")
   test_api_method_requests("get", "https://httpbin.org/status/500")

   passed = test_record_instance.test_record_list        # one dict per request that passed
   failed = test_record_instance.error_record_list       # [what was asked, the reason] per request that failed
   test_record_instance.clean_record()

欄位
----

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 欄位
     - 內容
   * - ``status_code``
     - 狀態碼
   * - ``text``、``content``
     - 內容的文字與位元組
   * - ``json``
     - 內容是 JSON 時，解析後的值
   * - ``headers``、``cookies``、``encoding``、``history``
     - 回應的標頭、cookie、編碼與重新導向
   * - ``request_method``、``request_url``、``request_body``
     - 送出的內容
   * - ``request_time_sec``、``elapsed``
     - 花費的時間
   * - ``start_time``、``end_time``
     - 時間點

:doc:`其他協定 <../protocols/protocols_doc>`\ 的紀錄有自己的欄位，例如 ``events`` 與 ``messages_received``。

紀錄保存的是送出時的密碼與 token；報告會遮罩它們，見\ :doc:`報告 <../report/report_doc>`。每個行程只有一份紀錄，可以在多個執行緒中安全使用。

單次執行的紀錄
--------------

``RunContext`` 會把一次執行的請求分開保存，使用其他 Automation 專案共用的 RequestRecord v1 格式。它需要含有 ``request_context``
的 ``je_action_core`` 版本；沒有時匯入會丟出 ``RuntimeError``。

.. code-block:: python

   from je_api_testka import test_api_method_requests
   from je_api_testka.utils.test_record.run_context import RunContext, use_run_context

   run = RunContext(source="apitestka", phase="functional", engine="requests")
   with use_run_context(run):
       test_api_method_requests("get", "http://localhost:8091/get")
   records_json = run.to_json()

* 不包含內容與標頭。``from_legacy_record(..., capture_payload=True)`` 會納入它們，並遮罩敏感標頭。
* 檢查失敗時保留實際的狀態碼。沒有得到回應的請求，未測得的值是 null。
* 以 ``record_request_info=False`` 通過的請求不會納入；失敗的會保留。
* 方法、URL 或選項寫錯屬於測試本身的錯誤，不會在這裡留下紀錄。TLS 失敗被其他錯誤包住時，仍會是 TLS 失敗。
* 結束時間是開始時間加上測得的時間，所以調整系統時鐘不會讓兩者顛倒。
* ``clean_record()`` 只清空共用的紀錄，不影響 ``RunContext``。
