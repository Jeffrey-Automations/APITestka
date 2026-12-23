======
pytest
======

安裝套件時會一併加入 pytest 外掛，不需要任何設定。

把動作檔當成測試
----------------

檔名以 ``.apitestka.json`` 結尾的每個檔案都是一個測試，和用 Python 寫的測試一起執行：

.. code-block:: bash

   pytest tests/ --apitestka-env envs/dev.json
   pytest tests/login.apitestka.json

.. code-block:: ini

   [pytest]
   apitestka_env = envs/base.json

* 測試失敗時，每個失敗的動作或請求各列一行；檔案沒有動作或無法讀取時也算失敗。
* 先載入 ``apitestka_env`` 的設定檔（路徑相對於 ini 檔），再載入 ``--apitestka-env`` 的設定檔，後者可以重複。
* 紀錄一開始是空的，變數最後會恢復原狀，所以檔案之間互不依賴。``conftest.py`` 設定的變數看得到。
* 檔案開啟的模擬伺服器、cassette 或 DNS 覆寫會一直維持，直到有人關閉。

Fixture
-------

.. list-table::
   :header-rows: 1
   :widths: 27 73

   * - Fixture
     - 提供給測試的內容
   * - ``apitestka_record``
     - :doc:`測試紀錄 <../test_record/test_record_doc>`，測試結束後清空
   * - ``apitestka_clean_record``
     - 測試前後都是空的紀錄
   * - ``apitestka_mock_server``
     - :doc:`模擬伺服器 <../mock_server/mock_server_doc>`，使用 ``127.0.0.1`` 的可用連接埠，直到測試結束

.. code-block:: python

   from je_api_testka import test_api_method_requests


   def test_item(apitestka_mock_server, apitestka_record):
       apitestka_mock_server.add_router({"/items/7": lambda: {"id": 7}}, methods=["GET"])
       url = f"http://127.0.0.1:{apitestka_mock_server.port}/items/7"
       test_api_method_requests("get", url, result_check_dict={"status_code": 200, "json.id": 7})
       assert not apitestka_record.error_record_list

請在第一個請求之前加入所有路由。失敗的請求不會丟出例外，所以要像上面一樣檢查紀錄，或檢查結果不是 ``None``。

報告
----

報告由 pytest 產生，例如 ``--junitxml=junit.xml``。
