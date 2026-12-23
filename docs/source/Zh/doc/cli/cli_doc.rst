======
命令列
======

.. code-block:: bash

   apitestka --help
   apitestka run --help

.. list-table::
   :header-rows: 1
   :widths: 44 56

   * - 命令
     - 作用
   * - ``apitestka run PATH``
     - 執行一個動作檔，或資料夾底下的每個 JSON 檔
   * - ``apitestka validate PATH...``
     - 不送出任何請求，找出動作檔的錯誤
   * - ``apitestka import INPUT OUTPUT``
     - 把 OpenAPI 文件或 Postman collection 轉成動作檔，見\ :doc:`匯入 <../importing/importing_doc>`
   * - ``apitestka scaffold URL OUTPUT``
     - 為一個 URL 寫出第一個動作檔；``--method`` 指定方法
   * - ``apitestka create PATH``
     - 寫出含有範例的\ :doc:`專案資料夾 <../project/project_doc>`
   * - ``apitestka mock``
     - 啟動\ :doc:`模擬伺服器 <../mock_server/mock_server_doc>`：``--host``、``--port``、``--config``
   * - ``apitestka summary NAME``
     - 印出以 ``--report json:NAME`` 寫出的報告的筆數與最近的失敗
   * - ``apitestka openapi``
     - 用錄到的請求描述出 OpenAPI，見\ :doc:`OpenAPI 與測試 <../spec_loop/spec_loop_doc>`
   * - ``apitestka spec check SPEC``
     - 比對 OpenAPI 文件與測試
   * - ``apitestka generate-tests SPEC``
     - 為文件的每個 operation 寫出動作，見 :doc:`AI 後端 <../ai/ai_doc>`
   * - ``apitestka contract record``、``verify``、``compare``
     - :doc:`消費者契約 <../contract/contract_doc>`
   * - ``apitestka trend record``、``check``、``report``
     - 多次執行的回應時間，見\ :doc:`報告 <../report/report_doc>`
   * - ``apitestka load convert``、``run``
     - 以 LoadDensity 進行\ :doc:`負載測試 <../integrations/integrations_doc>`
   * - ``apitestka profile check``、``functional``、``load``、``synthetic``
     - 把同一個檔案當成\ :doc:`功能測試、負載測試或監控 <../integrations/integrations_doc>`\ 執行，或只檢查它
   * - ``apitestka repl``
     - 輸入動作並看到結果，每行一個 JSON 動作
   * - ``apitestka mcp``
     - :doc:`MCP server <../mcp/mcp_doc>`
   * - ``apitestka completion SHELL``
     - ``bash``、``zsh``、``fish`` 或 ``powershell`` 的補全腳本

``apitestka run``
-----------------

.. code-block:: bash

   apitestka run tests/ --env envs/dev.json --var user=ann --tag smoke --parallel 8 --report junit:junit.xml

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - 選項
     - 說明
   * - ``--env FILE``
     - 先載入\ :doc:`環境設定檔 <../data_layer/data_layer_doc>`；可重複，後面的優先
   * - ``--var NAME=VALUE``
     - 設定一個變數，優先於設定檔；可重複
   * - ``--tag TAG``
     - 只執行有這個\ :doc:`標籤 <../runner/runner_doc>`\ 的動作，以及它們依賴的動作；可重複
   * - ``--include-untagged``
     - 搭配 ``--tag``，也執行沒有標籤的動作
   * - ``--parallel N``
     - 最多同時送出 N 個互不相依的請求
   * - ``--report FORMAT:PATH``
     - 寫出\ :doc:`報告 <../report/report_doc>`：``html``、``json``、``xml``、``junit``、``markdown`` 或 ``allure``；可重複
   * - ``--show-secrets``
     - 報告不遮罩密碼、token 與 cookie
   * - ``--cassette FILE``
     - 用這份\ :doc:`錄製檔 <../connection/connection_doc>`\ 回答 HTTP 請求，沒有的才送出並錄下
   * - ``--cassette-mode MODE``
     - ``auto``\ （預設）；``replay`` 完全不使用網路；``record`` 全部重新送出
   * - ``--dns HOST=ADDRESS``
     - 該主機改連到這個位址；可重複
   * - ``--allow-package NAME``
     - 允許 :doc:`AT_add_package_to_executor <../executor/executor_doc>` 載入這個套件；可重複

每筆失敗在 stderr 印一行。全部通過時結束碼是 0；有失敗或報告寫不出來時是 1；沒有東西可執行時是 2，也就是路徑不存在、設定檔無法
載入，或沒有動作具有該標籤。

報告只會寫到已存在的資料夾。資料夾與其子資料夾裡的檔案會依路徑順序執行，變數會延續到下一個檔案；要讓檔案互不影響，請用
:doc:`pytest <../pytest/pytest_doc>`。

``apitestka validate``
----------------------

.. code-block:: bash

   apitestka validate tests/ --env envs/dev.json --var user=ann
   apitestka validate tests/login.json --json      # for a tool
   apitestka validate tests/ --strict              # fail on warnings too

.. code-block:: text

   tests/login.json: api_testka[2]: AT_test_api_method has no option 'result_check_dit', did you mean result_check_dict?
   tests/login.json: api_testka[3]: the variable tokn is not set before this action, did you mean token?

檢查的項目有：命令與選項名稱、必要選項、HTTP 方法、URL、``extract``、``retry``、``result_check_dict`` 的運算子、``id`` 與
``depends_on``，以及每個變數在使用之前是否已設定。檔案依執行順序檢查。``--env`` 與 ``--var`` 給的是執行時會有的變數；只看名稱，所以
設定檔的機密不必存在，``--var token`` 也可以不寫值。

取決於它看不到的 Python 程式的項目，例如來自套件的命令，只會是警告。沒有錯誤時結束碼是 0，有錯誤是 1，沒有東西可檢查是 2。

編輯器補全
~~~~~~~~~~

.. code-block:: bash

   apitestka validate --schema -o apitestka.schema.json

會寫出動作檔的 JSON Schema。以 VS Code 為例，在設定裡加入：

.. code-block:: json

   {"json.schemas": [{"fileMatch": ["*.apitestka.json"], "url": "./apitestka.schema.json"}]}

從 Python 使用
~~~~~~~~~~~~~~

.. code-block:: python

   from je_api_testka.validation import check_document

   for problem in check_document([["AT_test_api_method", {"http_method": "get"}]], variables=["base"]):
       print(problem.level, problem.where, problem.message)

它也認得你用 ``add_command_to_executor`` 加入的命令。

``python -m je_api_testka``
---------------------------

較舊的形式只會執行檔案，沒有上述選項：

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 選項
     - 說明
   * - ``-e FILE``、``--execute_file FILE``
     - 執行一個動作檔
   * - ``-d FOLDER``、``--execute_dir FOLDER``
     - 執行資料夾底下的每個 JSON 檔
   * - ``--execute_str JSON``
     - 執行以文字提供的動作
   * - ``-c PATH``、``--create_project PATH``
     - 寫出專案資料夾

有任何失敗時以 1 結束，並印出 ``N action(s) failed``。
