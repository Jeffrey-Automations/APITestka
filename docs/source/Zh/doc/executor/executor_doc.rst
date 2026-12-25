======
動作檔
======

動作檔是 JSON：一份由上到下執行的動作清單。它不需要 Python，可以\ :doc:`在執行前檢查 <../cli/cli_doc>`，而且在命令列、pytest、GUI 與 MCP
server 都能使用。

格式
----

.. code-block:: json

   {
     "api_testka": [
       ["AT_set_variable", ["base", "https://httpbin.org"]],
       ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/get"}]
     ],
     "teardown": [
       ["AT_clear_variables"]
     ]
   }

一個動作寫成 ``[命令]``、``[命令, {依名稱的參數}]`` 或 ``[命令, [依順序的參數]]``。所有命令列在\ :doc:`命令參考 <../commands/commands_doc>`。檔案也可以只有
清單本身，不含 ``teardown``。

失敗的動作不會中止檔案。其餘動作仍會執行，而整次執行最後算失敗。

每個動作都能用的選項
--------------------

這些 key 和參數寫在一起，但不會傳給命令：

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/items/{{id}}",
     "extract": {"name": "json.data.name", "etag": "headers.ETag"},
     "retry": {"max_attempts": 5, "initial_delay_seconds": 1},
     "id": "item", "depends_on": ["login"], "tags": ["smoke"]
   }]

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - 選項
     - 說明
   * - ``extract``
     - 從結果取值，設定成變數
   * - ``retry``
     - 嘗試幾次，以及每次之間等多久
   * - ``render_variables``
     - 是否填入 ``{{name}}``
   * - ``id``、``depends_on``
     - 同時執行時的先後關係，見\ :doc:`順序、標籤與平行執行 <../runner/runner_doc>`
   * - ``tags``
     - 給 ``apitestka run --tag`` 使用的標籤
   * - ``profiles``
     - 哪些執行方式包含這個動作，見\ :doc:`一個檔案，三種執行方式 <../integrations/integrations_doc>`

命令自己宣告了同名參數時，該選項仍是命令的參數。

變數
~~~~

在請求、授權、斷言與 webhook 命令裡會填入 ``{{name}}``。``{{user.id}}`` 與 ``{{items[0]}}`` 可以深入變數內部。整個字串只有一個
placeholder 時保留變數的型別，所以 ``id`` 是數字時，``{"id": "{{id}}"}`` 送出的就是數字。

變數未定義時，動作會在送出任何東西之前失敗。``"render_variables": false`` 會原樣送出 placeholder；``true`` 則讓你自己的命令也填入
變數。模擬伺服器、模板與執行其他動作的命令會保留 placeholder，因為那是要留到之後才用的。

變數的來源見\ :doc:`變數與資料 <../data_layer/data_layer_doc>`。

``extract``
~~~~~~~~~~~

路徑寫法與 :doc:`result_check_dict <../assertion/assertion_doc>` 相同：``json.data.id``、``headers.ETag``、``cookies.session``、``$.items[*].id``。
不是請求的命令用 ``result`` 代表整個回傳值：

.. code-block:: json

   ["AT_fake_email", {"extract": {"email": "result"}}]

路徑不存在時動作失敗。動作失敗時，原本要設定的變數會被移除，所以後面不會用到舊的值。

``retry``
~~~~~~~~~

嘗試次數，或含有 ``max_attempts``、``initial_delay_seconds``、``backoff_factor``、``max_delay_seconds`` 與 ``jitter`` 的物件。
動作丟出例外，或請求失敗時會再執行一次；只計入最後一次。動作本身寫錯時不會重試。執行其他動作的命令不接受 ``retry``，請寫在內層的
動作上。

以下範例會輪詢到工作完成為止：

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "{{base}}/jobs/{{job}}",
     "result_check_dict": {"json.state": "done"},
     "retry": {"max_attempts": 10, "initial_delay_seconds": 2, "backoff_factor": 1}
   }]

清理
----

``teardown`` 的動作最後才依序執行，前面的動作失敗或執行被中斷時也一樣，而且可以使用先前取出的值。它自己失敗時，整次執行也算失敗。
``--tag`` 不會略過它，除非沒有選到任何動作。

從 Python 執行
--------------

.. code-block:: python

   from je_api_testka import execute_action, execute_files, get_dir_files_as_list, read_action_json

   execute_action(read_action_json("shop.json"))
   execute_files(get_dir_files_as_list("tests"))

兩者都會回傳每個動作的結果，以動作的文字為 key。丟出例外的動作，結果就是該例外；失敗的請求則是 ``None``，內容在
:doc:`測試紀錄 <../test_record/test_record_doc>`\ 裡。

自訂命令
--------

.. code-block:: python

   from je_api_testka import add_command_to_executor, execute_action


   def order_total(prices: list) -> float:
       return sum(prices)


   add_command_to_executor({"order_total": order_total})
   execute_action([["order_total", {"prices": [1.5, 2.0], "extract": {"total": "result"}}]])

丟出例外時動作失敗。在動作上加 ``"render_variables": true`` 就會為它填入 placeholder。

套件閘門
--------

``AT_add_package_to_executor`` 會匯入 Python 套件，並把它的函式變成命令。能載入 ``os`` 或 ``subprocess`` 的檔案就能執行任何程式，
所以閘門預設關閉：只有執行動作的人允許的套件（含子模組）才能載入。

.. code-block:: bash

   apitestka run tests/ --allow-package my_helpers
   APITESTKA_ALLOWED_PACKAGES=my_helpers,other python -m je_api_testka -e tests.json

.. code-block:: python

   from je_api_testka import executor

   executor.allow_packages("my_helpers")

環境變數適用於每一種啟動方式，包括 socket server 與 MCP server。這三種都不是動作命令，所以動作檔無法打開自己的閘門。被拒絕的
套件不會被匯入，該動作失敗。``executor.set_allow_arbitrary_packages(True)`` 會放行所有套件，只適合用在自己寫的檔案。

套件獲准後，它的函式會成為以套件名稱開頭的命令：

.. code-block:: json

   [
     ["AT_add_package_to_executor", {"package": "my_helpers"}],
     ["my_helpers_make_order", {"items": 3}]
   ]
