========
使用指南
========

APITestka 用 JSON 檔、Python 或視窗測試 API。下面的測試會登入，再使用取得的 token：

.. code-block:: json

   {"api_testka": [
     ["AT_test_api_method", {"http_method": "post", "test_url": "{{base}}/login",
                             "json": {"user": "ann", "password": "{{password}}"},
                             "extract": {"token": "json.token"}}],
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/orders",
                             "headers": {"Authorization": "Bearer {{token}}"},
                             "result_check_dict": {"status_code": 200, "json.orders": {"$length": 2}}}]
   ]}

.. code-block:: bash

   apitestka run orders.json --env staging.json --report html:orders

請從 :doc:`安裝 <doc/installation/installation_doc>` 與 :doc:`快速開始 <doc/quick_start/quick_start_doc>` 開始。\ :doc:`教學 <doc/getting_started/getting_started_doc>`\ 會在你自己的電腦上，用模擬伺服器建立一整套測試。

.. rubric:: 功能

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - 領域
     - 內容
   * - 請求
     - 使用 ``requests`` 或 ``httpx``\ （同步、非同步、HTTP/2）的 :doc:`HTTP <doc/http/http_doc>`，以及 :doc:`GraphQL、WebSocket、Server-Sent Events 與 gRPC <doc/protocols/protocols_doc>`
   * - 動作檔
     - :doc:`以 JSON 撰寫測試 <doc/executor/executor_doc>`，支援\ :doc:`變數與資料檔 <doc/data_layer/data_layer_doc>`、\ :doc:`檢查 <doc/assertion/assertion_doc>`、重試、清理步驟、\ :doc:`標籤與相依 <doc/runner/runner_doc>`，執行前就能先檢查
   * - 執行方式
     - :doc:`命令列 <doc/cli/cli_doc>`、\ :doc:`pytest <doc/pytest/pytest_doc>`、\ :doc:`視窗 <doc/gui/gui_doc>`、\ :doc:`CI <doc/ci/ci_doc>`，或讓 :doc:`Claude <doc/mcp/mcp_doc>` 透過 MCP 執行
   * - 報告
     - :doc:`HTML、JSON、XML、JUnit、Allure、Markdown 與徽章 <doc/report/report_doc>`，機密會遮罩，也能呈現多次執行的趨勢
   * - 不依賴真實伺服器
     - HTTP、WebSocket 與 gRPC 的\ :doc:`模擬伺服器 <doc/mock_server/mock_server_doc>`，以及真實回應的\ :doc:`錄製檔 <doc/connection/connection_doc>`
   * - 規格
     - :doc:`匯入 <doc/importing/importing_doc>` OpenAPI、Postman、HAR 與 cURL；\ :doc:`把測試與 OpenAPI 比對 <doc/spec_loop/spec_loop_doc>`；\ :doc:`消費者契約 <doc/contract/contract_doc>`
   * - 安全
     - :doc:`登入輔助函式，以及標頭、CORS、速率限制與 SSRF 檢查 <doc/security_advanced/security_advanced_doc>`

.. toctree::
   :maxdepth: 1
   :caption: 開始

   doc/installation/installation_doc
   doc/quick_start/quick_start_doc
   doc/getting_started/getting_started_doc

.. toctree::
   :maxdepth: 1
   :caption: 撰寫測試

   doc/executor/executor_doc
   doc/assertion/assertion_doc
   doc/data_layer/data_layer_doc
   doc/runner/runner_doc
   doc/pytest/pytest_doc
   doc/project/project_doc
   doc/commands/commands_doc

.. toctree::
   :maxdepth: 1
   :caption: 請求

   doc/http/http_doc
   doc/protocols/protocols_doc
   doc/connection/connection_doc
   doc/importing/importing_doc

.. toctree::
   :maxdepth: 1
   :caption: 執行

   doc/cli/cli_doc
   doc/ci/ci_doc
   doc/gui/gui_doc
   doc/configuration/configuration_doc

.. toctree::
   :maxdepth: 1
   :caption: 結果

   doc/test_record/test_record_doc
   doc/report/report_doc

.. toctree::
   :maxdepth: 1
   :caption: 伺服器與規格

   doc/mock_server/mock_server_doc
   doc/spec_loop/spec_loop_doc
   doc/diff/diff_doc
   doc/contract/contract_doc

.. toctree::
   :maxdepth: 1
   :caption: 安全

   doc/security_advanced/security_advanced_doc
   doc/socket_server/socket_server_doc

.. toctree::
   :maxdepth: 1
   :caption: 擴充

   doc/integrations/integrations_doc
   doc/callback/callback_doc
   doc/mcp/mcp_doc
   doc/ai/ai_doc

.. toctree::
   :maxdepth: 1
   :caption: 協助

   doc/troubleshooting/troubleshooting_doc
