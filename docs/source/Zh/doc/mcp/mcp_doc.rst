==========
MCP Server
==========

MCP server 讓 Claude Code，或任何支援 `Model Context Protocol <https://modelcontextprotocol.io/>`__ 的用戶端，能夠撰寫、檢查並執行
API 測試。

.. code-block:: bash

   pip install "je_api_testka[mcp]"
   claude mcp add apitestka -- apitestka-mcp

其他用戶端以 stdio 啟動 ``apitestka-mcp`` 指令。若要用在單一專案，把以下內容放進專案根目錄的 ``.mcp.json``：

.. code-block:: json

   {
     "mcpServers": {
       "apitestka": {"command": "apitestka-mcp"}
     }
   }

``apitestka mcp`` 與 ``python -m je_api_testka.mcp_server`` 啟動的是同一個 server。

工具
----

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 工具
     - 作用
   * - ``apitestka_validate_actions``
     - 不送出任何請求，找出動作清單的錯誤
   * - ``apitestka_run_action``
     - 執行動作清單
   * - ``apitestka_test_api``
     - 送出一個 HTTP 請求
   * - ``apitestka_curl_to_action``
     - 把 cURL 指令轉成動作
   * - ``apitestka_har_import``
     - 把 HAR 檔轉成動作
   * - ``apitestka_get_records``
     - 到目前為止通過與失敗的請求
   * - ``apitestka_clear_records``
     - 清空紀錄
   * - ``apitestka_render_markdown``
     - 以 Markdown 報告呈現紀錄
   * - ``apitestka_records_to_openapi``
     - 把紀錄或已存的報告（``report_paths``）描述成 OpenAPI 文件
   * - ``apitestka_check_spec``
     - 把紀錄或已存的報告與文件比對（``spec_path``、``min_coverage``）
   * - ``apitestka_verify_contract``
     - 對執行中的提供端重播契約（``contract_path``、``base_url``）
   * - ``apitestka_compare_contract``
     - 比對契約與 OpenAPI 文件（``contract_path``、``openapi_path``）

最後三個以 JSON 回傳報告，檢查失敗時 ``ok`` 是 ``false``。以 ``error:`` 開頭的回答表示檢查無法進行，例如缺少檔案。

限制
----

用戶端可以送出這台機器能送出的任何請求。:doc:`套件閘門 <../executor/executor_doc>`\ 在這裡同樣關閉，除非在啟動 server 之前設定了
``APITESTKA_ALLOWED_PACKAGES``。

從 Python 使用
--------------

.. code-block:: python

   from je_api_testka.mcp_server import dispatch_tool

   dispatch_tool("apitestka_run_action", {"actions": [["AT_fake_uuid"]]})
   dispatch_tool("apitestka_render_markdown", {})
