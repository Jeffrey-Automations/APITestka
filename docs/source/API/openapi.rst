=====================
OpenAPI and Contracts
=====================

Guides: :doc:`OpenAPI and tests <../Eng/doc/spec_loop/spec_loop_doc>`, :doc:`contracts <../Eng/doc/contract/contract_doc>`.

Describing requests
-------------------

.. currentmodule:: je_api_testka.spec

.. autofunction:: records_to_openapi

.. autofunction:: build_openapi

.. autofunction:: export_openapi

.. autofunction:: load_report_records

.. autofunction:: infer_schema

.. autofunction:: openapi_changelog

Comparing with tests
--------------------

.. currentmodule:: je_api_testka.spec.spec_loop

.. autofunction:: check_records_against_spec

.. autofunction:: missing_test_actions

.. autofunction:: infer_spec_from_tests

.. autofunction:: check_spec_against_tests

.. autoclass:: SpecLoopReport
   :members:

Contracts
---------

.. currentmodule:: je_api_testka.contract

.. autofunction:: write_contract

.. autofunction:: verify_contract

.. autofunction:: check_contract_against_openapi

.. autofunction:: new_pact

.. autofunction:: add_interaction

.. autofunction:: write_pact

.. autofunction:: read_pact

.. autofunction:: verify_pact

.. autoclass:: ProviderTarget

.. autoclass:: VerificationReport
   :members:
