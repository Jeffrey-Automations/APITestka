==================
Variables and Data
==================

Guide: :doc:`variables and data <../Eng/doc/data_layer/data_layer_doc>`.

Variables
---------

.. currentmodule:: je_api_testka.data

.. autoclass:: VariableStore
   :members:

.. autofunction:: render_template

.. autofunction:: render_value

.. autofunction:: load_env_profile

.. autoclass:: EnvProfile

.. py:data:: variable_store

   The store that action files use.

.. currentmodule:: je_api_testka.data.variable_store

.. autofunction:: extract_and_store

Rows
----

.. currentmodule:: je_api_testka.data

.. autofunction:: iter_csv_rows

.. autofunction:: iter_json_rows

Fake data
---------

.. currentmodule:: je_api_testka.data

.. autofunction:: fake_uuid

.. autofunction:: fake_word

.. autofunction:: fake_email
