==============
Project Folder
==============

.. code-block:: bash

   apitestka create my_project

writes a folder with examples to start from:

.. code-block:: text

   my_project/
   └── APITestka/
       ├── keyword/
       │   ├── keyword1.json            a POST request
       │   ├── keyword2.json            a request that expects 405
       │   └── bad_keyword_1.json       runs programs through a package; shows what the package gate is for
       └── executor/
           ├── executor_one_file.py     runs keyword1.json
           ├── executor_folder.py       runs every file in keyword
           └── executor_bad_file.py     allows the package os, then runs bad_keyword_1.json

In Python, ``parent_name`` names the inner folder:

.. code-block:: python

   from je_api_testka import create_project_dir

   create_project_dir(project_path="my_project", parent_name="ShopTests")

Nothing depends on this layout. A folder such as this one works as well, and keeps profiles out of ``apitestka run tests/``:

.. code-block:: text

   shop-tests/
   ├── envs/
   │   ├── dev.json
   │   └── ci.json
   └── tests/
       ├── login.apitestka.json
       └── items.apitestka.json

Files named ``*.apitestka.json`` are also collected by :doc:`pytest <../pytest/pytest_doc>`.
