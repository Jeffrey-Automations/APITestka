====
設定
====

沒有設定檔。一次執行由命令列描述，而以下環境變數適用於每一種啟動方式。

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - 變數
     - 作用
   * - ``APITESTKA_ALLOWED_PACKAGES``
     - ``AT_add_package_to_executor`` 可以載入的套件，以逗號分隔；見\ :doc:`動作檔 <../executor/executor_doc>`
   * - ``APITESTKA_LOG_FILE``
     - 日誌的寫入位置
   * - ``APITESTKA_SOCKET_TOKEN``
     - :doc:`Socket server <../socket_server/socket_server_doc>` 要求的密碼
   * - ``APITESTKA_OTEL``
     - ``1``、``console`` 或 ``otlp``：追蹤每個請求，見\ :doc:`報告 <../report/report_doc>`
   * - ``APITESTKA_AI_BACKEND``
     - ``noop`` 或 ``anthropic``，見 :doc:`AI 後端 <../ai/ai_doc>`
   * - ``APITESTKA_AI_MODEL``、``APITESTKA_AI_EFFORT``
     - ``anthropic`` 後端的模型與 effort
   * - ``ANTHROPIC_API_KEY``、``ANTHROPIC_AUTH_TOKEN``
     - ``anthropic`` 後端的憑證，由它的 SDK 讀取
   * - ``TEST_PIONEER_ARTIFACT_DIR``
     - 報告的資料夾，由 TestPioneer 設定；見\ :doc:`持續整合 <../ci/ci_doc>`

這些變數在匯入套件或第一次用到時讀取，所以請在程式啟動前設定。

日誌
----

日誌是 ``~/.je_api_testka/logs/APITestka.log``。它記錄命令、方法、URL 與錯誤。標頭的值、內容、cookie 與變數絕不會寫入，URL 裡的
密碼、token 與金鑰會遮罩。每個行程都附加到同一個檔案；超過 10 MB 時，下次啟動會把它移到 ``APITestka.log.1``。

.. code-block:: bash

   APITESTKA_LOG_FILE=run.log apitestka run tests/

執行後留下的檔案
----------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 檔案
     - 由誰寫入
   * - 日誌
     - 每個行程
   * - 報告、cassette、契約、趨勢資料庫
     - 只寫在你指定的位置
   * - ``__snapshots__/``
     - ``assert_snapshot``
   * - 主題、語言與視窗大小
     - GUI，存在作業系統的設定裡
