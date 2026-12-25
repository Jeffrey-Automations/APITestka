==================
Variables and Data
==================

Variables let one set of tests run against several environments, carry values from one answer to the next request, and
repeat for many rows of data.

Where variables come from
-------------------------

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Source
     - How
   * - A profile
     - ``apitestka run tests/ --env envs/dev.json``, ``["AT_load_env_profile", {"file_path": "envs/dev.json"}]``
   * - The command line
     - ``apitestka run tests/ --var user=ann``
   * - An answer
     - ``"extract": {"token": "json.access_token"}`` on the action
   * - The file itself
     - ``["AT_set_variable", ["user", "ann"]]``
   * - A row of data
     - ``AT_for_each_row``, below

They are used as ``{{name}}``, see :doc:`Action files <../executor/executor_doc>`. ``--var`` wins over the profiles, and a later profile wins over an
earlier one. Variables from ``--var`` and from a CSV file are text.

Environment profiles
--------------------

A profile is a JSON object:

.. code-block:: json

   {
     "base": "https://staging.example.invalid",
     "user": "ann",
     "token": {"$env": "SHOP_TOKEN"}
   }

``{"$env": "SHOP_TOKEN"}`` is read from the environment variable of that name, so the file can be committed without the secret.
It is an error when that variable is not set. Keep profiles outside the folder of the action files:
``apitestka run tests/`` runs every JSON file below it.

Data rows
---------

``AT_for_each_row`` runs its actions once per row of a ``.csv``, ``.tsv`` or ``.json`` file, or of a list in the file itself:

.. code-block:: json

   [
     ["AT_for_each_row", {"data_file": "users.csv", "actions": [
       ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/users/{{id}}",
                               "result_check_dict": {"json.name": "{{name}}"}}]
     ]}],
     ["AT_for_each_row", {"rows": [{"sku": "a"}, {"sku": "b"}], "actions": [
       ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/stock/{{sku}}"}]
     ]}]
   ]

The columns are variables while the actions of that row run, and hide shared variables of the same name. A row that fails
does not stop the next one. No rows at all is an error.

In Python
---------

.. code-block:: python

   from je_api_testka.data import load_env_profile, render_template, variable_store
   from je_api_testka.data.variable_store import extract_and_store

   load_env_profile("envs/dev.json")
   variable_store.set("user_id", 7)
   render_template({"path": "/users/{{user_id}}"})             # {'path': '/users/7'}
   extract_and_store({"data": {"id": 7}}, "data.id", "item")   # 7, also stored as item
   variable_store.snapshot()                                   # every variable as a dict

``render_template`` leaves a placeholder without a variable as it is; ``strict=True`` raises instead. ``AT_render_template`` is
strict unless ``"strict": false`` is given.

``iter_csv_rows`` and ``iter_json_rows`` give the rows of a file as dicts, and ``run_for_each_row`` of ``je_api_testka.runner`` is
``AT_for_each_row`` for Python. The store is one per process and safe to use from several threads.

Fake data
---------

``fake_uuid()``, ``fake_word()`` and ``fake_email()`` give values that do not collide. In an action file, keep one with ``extract``:

.. code-block:: json

   [
     ["AT_fake_email", {"extract": {"email": "result"}}],
     ["AT_test_api_method", {"http_method": "post", "test_url": "{{base}}/users", "json": {"email": "{{email}}"}}]
   ]

``AT_generate_fake_payload`` makes a value for a whole JSON Schema, see :doc:`AI backend <../ai/ai_doc>`.
