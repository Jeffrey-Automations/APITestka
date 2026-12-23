======
Checks
======

Guides: :doc:`checks <../Eng/doc/assertion/assertion_doc>`, :doc:`comparing <../Eng/doc/diff/diff_doc>`.

Values
------

.. currentmodule:: je_api_testka

.. autofunction:: check_json_schema

.. autofunction:: check_jsonpath

.. autofunction:: assert_snapshot

Differences
-----------

.. currentmodule:: je_api_testka.diff

.. autofunction:: diff_payloads

.. autofunction:: diff_openapi_specs

.. currentmodule:: je_api_testka.diff.response_diff

.. autoclass:: DiffResult
   :members:

.. currentmodule:: je_api_testka.diff.contract_diff

.. autoclass:: ContractDiff
   :members:

Response times
--------------

.. currentmodule:: je_api_testka.diff

.. autofunction:: assert_sla

.. autoclass:: ResponseSLA

Trying again
------------

.. currentmodule:: je_api_testka

.. autofunction:: retry_call

.. autoclass:: RetryPolicy
   :members:
