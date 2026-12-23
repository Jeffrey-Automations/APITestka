==========
專案資料夾
==========

.. code-block:: bash

   apitestka create my_project

會寫出一個含有範例的資料夾：

.. code-block:: text

   my_project/
   └── APITestka/
       ├── keyword/
       │   ├── keyword1.json            一個 POST 請求
       │   ├── keyword2.json            預期得到 405 的請求
       │   └── bad_keyword_1.json       透過套件執行程式；說明套件閘門的用途
       └── executor/
           ├── executor_one_file.py     執行 keyword1.json
           ├── executor_folder.py       執行 keyword 裡的每個檔案
           └── executor_bad_file.py     先允許 os 套件，再執行 bad_keyword_1.json

在 Python 裡，``parent_name`` 是內層資料夾的名稱：

.. code-block:: python

   from je_api_testka import create_project_dir

   create_project_dir(project_path="my_project", parent_name="ShopTests")

沒有任何功能依賴這個結構。以下這種資料夾一樣可用，而且設定檔不會被 ``apitestka run tests/`` 執行：

.. code-block:: text

   shop-tests/
   ├── envs/
   │   ├── dev.json
   │   └── ci.json
   └── tests/
       ├── login.apitestka.json
       └── items.apitestka.json

檔名為 ``*.apitestka.json`` 的檔案也會被 :doc:`pytest <../pytest/pytest_doc>` 收集。
