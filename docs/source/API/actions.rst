============
Action Files
============

Guides: :doc:`action files <../Eng/doc/executor/executor_doc>`, :doc:`order, tags and parallel runs <../Eng/doc/runner/runner_doc>`.

Running
-------

.. currentmodule:: je_api_testka

.. autofunction:: execute_action

.. autofunction:: execute_files

.. autofunction:: add_command_to_executor

.. autofunction:: read_action_json

.. autofunction:: write_action_json

.. autofunction:: get_dir_files_as_list

.. py:data:: executor

   The executor behind the functions above. Its ``event_dict`` holds every command by name.

.. currentmodule:: je_api_testka.utils.executor.action_executor

.. autoclass:: Executor
   :members: allow_packages, set_allow_arbitrary_packages

Checking
--------

.. currentmodule:: je_api_testka.validation

.. autofunction:: check_document

.. autofunction:: action_file_schema

.. autoclass:: ActionProblem

Selecting and ordering
----------------------

.. currentmodule:: je_api_testka.runner

.. autofunction:: filter_actions_by_tag

.. autofunction:: order_actions

.. autofunction:: run_actions_parallel

.. autofunction:: run_for_each_row

Callbacks
---------

.. currentmodule:: je_api_testka

.. py:data:: callback_executor

   The shared :class:`~je_api_testka.utils.callback.callback_function_executor.CallbackFunctionExecutor`.

.. currentmodule:: je_api_testka.utils.callback.callback_function_executor

.. autoclass:: CallbackFunctionExecutor
   :members: callback_function

Projects and files
------------------

.. currentmodule:: je_api_testka

.. autofunction:: create_project_dir

.. autofunction:: reformat_json

.. autofunction:: reformat_xml_file

.. autofunction:: dict_to_elements_tree

.. autofunction:: elements_tree_to_dict

.. autoclass:: XMLParser
   :members:
