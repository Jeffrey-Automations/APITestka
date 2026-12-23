============
Integrations
============

Guides: :doc:`importing <../Eng/doc/importing/importing_doc>`, :doc:`notifications and load tests <../Eng/doc/integrations/integrations_doc>`, :doc:`security <../Eng/doc/security_advanced/security_advanced_doc>`, :doc:`AI backend <../Eng/doc/ai/ai_doc>`.

Importing
---------

.. currentmodule:: je_api_testka.integrations

.. autofunction:: curl_to_action

.. autofunction:: convert_har

.. currentmodule:: je_api_testka.cli.import_specs

.. autofunction:: convert_spec_file

.. autofunction:: import_spec_file

Notifying
---------

.. currentmodule:: je_api_testka.integrations

.. autofunction:: notify_via_webhook

.. autofunction:: post_pr_comment

.. autofunction:: build_pr_comment_body

Load tests
----------

.. currentmodule:: je_api_testka.integrations.load_density

.. autofunction:: actions_to_load_plan

.. autofunction:: records_to_load_plan

.. autofunction:: build_load_test

.. autoclass:: LoadProfile

.. autoclass:: LoadPlan

.. currentmodule:: je_api_testka.integrations.load_density_runner

.. autofunction:: run_load_test

.. autoclass:: LoadThresholds

.. autoclass:: LoadRunResult
   :members:

Security
--------

.. currentmodule:: je_api_testka.security

.. autofunction:: basic_auth_header

.. autofunction:: bearer_token_header

.. autofunction:: build_jwt

.. autofunction:: aws_sigv4_headers

.. autofunction:: fetch_oauth2_token

.. autofunction:: scan_security_headers

.. autofunction:: cors_preflight

.. autofunction:: probe_rate_limit

.. autofunction:: probe_ssrf

.. autofunction:: fuzz_string_inputs

.. autofunction:: fuzz_value_pool

.. autofunction:: run_pip_audit

AI backend
----------

.. currentmodule:: je_api_testka.ai

.. autofunction:: generate_tests_from_openapi

.. autofunction:: generate_fake_payload

.. autofunction:: classify_failures

.. autofunction:: set_ai_backend

.. autofunction:: select_ai_backend

.. autoclass:: AIBackend
   :members: complete

.. autoclass:: AnthropicAIBackend
