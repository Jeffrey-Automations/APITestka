====================
順序、標籤與平行執行
====================

動作上的三個選項決定它何時執行，以及是否屬於這次執行：

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {"id": "login", "http_method": "post", "test_url": "{{base}}/login",
                               "json": {"user": "ann"}, "extract": {"token": "json.token"}}],
       ["AT_test_api_method", {"id": "profile", "depends_on": ["login"], "tags": ["smoke"],
                               "http_method": "get", "test_url": "{{base}}/me"}],
       ["AT_test_api_method", {"tags": ["slow"], "http_method": "get", "test_url": "{{base}}/export"}]
     ]
   }

依標籤選擇
----------

.. code-block:: bash

   apitestka run tests/ --tag smoke
   apitestka run tests/ --tag smoke --tag slow --include-untagged

第一個指令會執行 ``profile``，並因為 ``profile`` 依賴 ``login`` 而一併執行它。沒有任何動作具有該標籤時，結束碼是 2，所以打錯字不會看起來
像成功。只要有選到動作，``teardown`` 就會執行。

同時送出多個請求
----------------

.. code-block:: bash

   apitestka run tests/ --parallel 8

請求會等待它 ``depends_on`` 的動作，以及用 ``extract`` 設定它所用變數的請求。其餘請求會一起送出，數量以指定的值為上限。不是請求的
命令，例如載入設定檔、啟動模擬伺服器或寫報告，會在原本的位置單獨執行。

用 Python
---------

.. code-block:: python

   from je_api_testka.runner import filter_actions_by_tag, order_actions, run_actions_parallel

   actions = [
       ["AT_fake_word", {"id": "second", "depends_on": ["first"], "tags": ["smoke"]}],
       ["AT_fake_uuid", {"id": "first", "tags": ["smoke"]}],
   ]
   ordered = order_actions(filter_actions_by_tag(actions, {"smoke"}))     # first, second
   results = run_actions_parallel(ordered, max_workers=8)                 # results by index

``order_actions`` 依 ``depends_on`` 排序，動作互相等待時會丟出例外。``run_actions_parallel`` 會同時啟動所有動作，不看 ``depends_on``。

``RetryPolicy`` 與 ``retry_call`` 可以重試任何函式：

.. code-block:: python

   from je_api_testka import RetryPolicy, retry_call

   retry_call(print, "ready", policy=RetryPolicy(max_attempts=5, initial_delay_seconds=1))
