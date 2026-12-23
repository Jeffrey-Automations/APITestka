=========
Callbacks
=========

``callback_executor`` runs a command and then a function of yours:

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
   :widths: 32 68

   * - Parameter
     - Meaning
   * - ``trigger_function_name``
     - The command to run
   * - ``callback_function``
     - The function to call afterwards
   * - ``callback_function_param``
     - Its arguments: a dict for ``kwargs``, a list for ``args``
   * - ``callback_param_method``
     - ``kwargs`` (default) or ``args``
   * - Any other keyword
     - An argument of the command

It returns the result of the command. The callback is called after a request that failed as well; ``result`` is ``None`` then.

For something that should happen in an action file, add a command with ``add_command_to_executor`` instead, see
:doc:`Action files <../executor/executor_doc>`.
