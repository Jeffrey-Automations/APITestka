====
回呼
====

``callback_executor`` 會先執行一個命令，再執行你的函式：

.. code-block:: python

   from je_api_testka import callback_executor


   def tell(message: str) -> None:
       print(message)


   result = callback_executor.callback_function(
       trigger_function_name="AT_test_api_method",
       callback_function=tell,
       callback_function_param={"message": "request sent"},
       callback_param_method="kwargs",
       http_method="get",
       test_url="https://httpbin.org/get",
   )

.. list-table::
   :header-rows: 1
   :widths: 37 63

   * - 參數
     - 說明
   * - ``trigger_function_name``
     - 要執行的命令
   * - ``callback_function``
     - 之後要呼叫的函式
   * - ``callback_function_param``
     - 它的參數：``kwargs`` 用 dict，``args`` 用 list
   * - ``callback_param_method``
     - ``kwargs``\ （預設）或 ``args``
   * - 其他關鍵字
     - 命令的參數

它會回傳命令的結果。請求失敗後也會呼叫回呼函式，此時 ``result`` 是 ``None``。

若要在動作檔裡發生，請改用 ``add_command_to_executor`` 加入命令，見\ :doc:`動作檔 <../executor/executor_doc>`。
