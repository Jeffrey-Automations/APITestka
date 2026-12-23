=============
命令列介面
=============

APITestka 提供完整的 CLI 介面，支援 CI/CD 整合。

命令
----

執行單一 JSON 動作檔案：

.. code-block:: bash

   python -m je_api_testka -e test_actions.json

執行目錄中所有 JSON 檔案：

.. code-block:: bash

   python -m je_api_testka -d path/to/json_dir

直接執行 JSON 字串：

.. code-block:: bash

   python -m je_api_testka --execute_str '[["AT_test_api_method", {"http_method": "get", "test_url": "http://httpbin.org/get"}]]'

建立新專案（含範本）：

.. code-block:: bash

   python -m je_api_testka -c MyProject

CLI 參數
--------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 參數
     - 說明
   * - ``-e``, ``--execute_file``
     - 執行單一 JSON 動作檔案
   * - ``-d``, ``--execute_dir``
     - 執行目錄中所有 JSON 檔案
   * - ``--execute_str``
     - 直接執行 JSON 字串
   * - ``-c``, ``--create_project``
     - 建立專案目錄及範本檔案

結束狀態
--------

``python -m je_api_testka`` 搭配 ``-e``、``-d`` 或 ``--execute_str``，以及 ``apitestka run``，
在有動作丟出例外或有請求被記錄為失敗時，會以狀態 1 結束，並印出 ``N action(s) failed``。
失敗的動作不會中止清單：其餘動作仍會先執行完。其他會執行動作檔的子命令
（``openapi --run``、``contract``、``spec check``、``trend``）維持各自的結束狀態。

在 TestPioneer 之下執行
-----------------------

TestPioneer 啟動 runner 時會把 ``TEST_PIONEER_ARTIFACT_DIR`` 設為該次執行的輸出目錄。
以相對名稱要求的報告（HTML、JSON、XML、JUnit、Markdown、Allure、badge）會寫到該目錄底下，
所需的資料夾會自動建立。絕對路徑，以及會離開該目錄的名稱，則照原樣使用。
沒有設定這個變數時，行為不變。

子命令 CLI
--------------

安裝套件後會有 ``apitestka`` 指令，把常用工作集中在一起：

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 子命令
     - 說明
   * - ``run PATH``
     - 執行一個動作 JSON 檔，或目錄裡每個 JSON 檔（選項見下節）
   * - ``create PATH``
     - 建立專案目錄
   * - ``mock [--host] [--port] [--config]``
     - 啟動 Flask 模擬伺服器；``--config`` 另外加上 WebSocket 與 gRPC 端點（見模擬伺服器一章）
   * - ``import INPUT OUTPUT [--format auto|openapi|postman] [--base-url URL] [--profile FILE]``
     - 把 OpenAPI 3 文件（JSON 或 YAML）或 Postman collection 轉成動作 JSON
   * - ``repl``
     - 互動式 JSON 動作 REPL
   * - ``summary [NAME]``
     - 印出以 ``--report json:NAME`` 寫出的報告的筆數與最近的失敗
   * - ``scaffold URL OUTPUT [--method]``
     - 為一個 URL 寫出起始的動作 JSON
   * - ``completion SHELL``
     - 印出 bash、zsh、fish 或 PowerShell 的補全腳本
   * - ``mcp``
     - 以 stdio 啟動 MCP server
   * - ``openapi``
     - 從錄下的流量反推 OpenAPI 文件（見下節）
   * - ``contract record|verify|compare``
     - 產生、驗證與比對 Pact 風格消費者契約（見契約測試一章）
   * - ``generate-tests SPEC [-o OUT] [--ai noop|anthropic] [--model] [--effort]``
     - 為 OpenAPI 文件產生測試 action（見可插拔 AI 後端一章）
   * - ``load convert|run``
     - 把 APITestka 的請求轉成或跑成 LoadDensity 負載測試（見生態整合一章）
   * - ``trend record|check|report``
     - 記錄各端點延遲、檢查最近一次執行是否異常（異常時結束碼 1）、寫出 HTML 趨勢報告
   * - ``spec check SPEC``
     - 拿已提交的 OpenAPI 文件和測試比對：偏移、覆蓋率、缺少的測試（見測試即規格迴路一章）

``run`` 的選項
--------------

.. code-block:: bash

   apitestka run tests/ --env envs/dev.json --var user=ann --tag smoke --parallel 8 --report junit:junit.xml

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 選項
     - 說明
   * - ``--env FILE``
     - 先載入環境設定檔；可重複，後面的檔案優先
   * - ``--var NAME=VALUE``
     - 設定一個變數，優先於設定檔；可重複
   * - ``--tag TAG``
     - 只執行有這個標籤的動作，以及它們 ``depends_on`` 的動作；可重複
   * - ``--include-untagged``
     - 搭配 ``--tag``，也執行沒有標籤的動作
   * - ``--parallel N``
     - 最多同時送出 N 個互不相依的請求
   * - ``--report FORMAT:PATH``
     - 執行後寫出報告：``html``、``json``、``xml``、``junit``、``markdown`` 或 ``allure``；可重複
   * - ``--cassette FILE``
     - 用這份錄製檔回答 HTTP 請求，沒有的才送出並錄下（見連線層）
   * - ``--cassette-mode MODE``
     - ``auto``（預設）、``replay``：完全不使用網路、``record``：全部重新送出
   * - ``--dns HOST=ADDRESS``
     - 該主機改連到這個位址；可重複
   * - ``--show-secrets``
     - 報告不遮罩密碼、token 與 cookie。
   * - ``--allow-package NAME``
     - 允許 ``AT_add_package_to_executor`` 載入這個套件；可重複（見套件閘門）

使用 ``--parallel`` 時，請求會等待它 ``depends_on`` 的動作，以及用 ``extract`` 設定它所用變數的請求。
其他命令（載入設定檔、啟動模擬伺服器、寫報告）會在原本的位置單獨執行。

每筆失敗都會印到 stderr。全部通過時結束狀態是 0；有失敗或報告寫不出來時是 1；沒有東西可執行時是 2，
也就是路徑不存在、設定檔無法載入，或沒有動作具有該標籤。

檢查動作檔
----------

``apitestka validate`` 不送出任何請求就能找出動作檔的錯誤：

.. code-block:: bash

   apitestka validate tests/ --env envs/dev.json --var user=ann
   apitestka validate tests/login.json --json      # 給其他工具讀取
   apitestka validate tests/ --strict              # 有警告也算失敗

.. code-block:: text

   tests/login.json: api_testka[2]: AT_test_api_method has no option 'result_check_dit', did you mean result_check_dict?
   tests/login.json: api_testka[3]: the variable tokn is not set before this action, did you mean token?

檢查的項目有：命令與選項名稱、必要選項、HTTP 方法、URL、``extract``、``retry``、``result_check_dict`` 的運算子、
``id`` 與 ``depends_on``，以及每個變數在使用之前是否已由先執行的動作設定。目錄裡的檔案依執行順序檢查，變數會延續到
下一個檔案。``--env`` 與 ``--var`` 給的是執行時會有的變數；只看名稱，所以設定檔引用的機密不必存在。

取決於它看不到的 Python 程式的項目（例如來自套件的命令）只會是警告。沒有錯誤時結束碼是 0，有錯誤是 1，沒有東西可檢查是
2。在 Python 裡可以用 ``je_api_testka.validation`` 的 ``check_document``，它也認得你自己加入的命令。

``apitestka validate --schema -o apitestka.schema.json`` 會寫出 JSON Schema，讓編輯器補齊命令與選項。以 VS Code
為例：

.. code-block:: json

   {"json.schemas": [{"fileMatch": ["*.apitestka.json"], "url": "./apitestka.schema.json"}]}

反推 OpenAPI 文件
----------------------

``apitestka openapi`` 用成功的請求建出 OpenAPI 3.1 文件。來源可以是存下的 JSON 成功報告
（``generate_json_report`` 產生的 ``<name>_success.json``）、先執行的動作檔，或兩者都給；每個選項都可以重複。

.. code-block:: bash

   apitestka openapi --report run_success.json -o openapi.json
   apitestka openapi --run tests/ --title "Shop API" --api-version 2.0

沒有 ``-o`` 時文件印到 stdout。沒給任何來源、或 ``--run`` 的路徑不存在時結束碼是 2；
找不到任何成功紀錄時結束碼是 1，而且不寫檔。

在 pytest 裡執行動作檔
----------------------

安裝套件時會一併安裝 pytest 外掛。檔名以 ``.apitestka.json`` 結尾的每個檔案都會被收集成一個測試，與用 Python 寫的測試
一起執行：

.. code-block:: bash

   pytest tests/ --apitestka-env envs/dev.json
   pytest tests/login.apitestka.json

.. code-block:: ini

   [pytest]
   apitestka_env = envs/base.json

* 測試失敗時，每個失敗的動作或請求各列一行；檔案沒有任何動作或無法讀取時也算失敗。
* 先載入 ``apitestka_env`` 的設定檔（路徑相對於 ini 檔），再載入 ``--apitestka-env`` 的設定檔，後者可以重複。
* 測試紀錄一開始是空的，結束後會清空，變數也會恢復原狀，所以檔案之間互不依賴。``conftest.py`` 設定的變數看得到。
* 檔案開啟的模擬伺服器、cassette 或 DNS override 會一直維持，直到有人關閉。
* 報告由 pytest 產生，例如 ``--junitxml``。
