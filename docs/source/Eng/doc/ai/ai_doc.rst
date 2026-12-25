==========
AI Backend
==========

Three functions can ask a language model. Without one they work by fixed rules, so nothing here is needed for anything else,
and nothing is sent anywhere unless you choose a backend.

.. list-table::
   :header-rows: 1
   :widths: 22 42 36

   * - Function
     - What it gives
     - Without a model
   * - ``generate_tests_from_openapi(spec)``
     - Actions for every operation of a document
     - One request per operation, from the examples and schemas
   * - ``generate_fake_payload(schema)``
     - A value that fits a JSON Schema
     - A value from the types
   * - ``classify_failures(records)``
     - How many failures were ``network``, ``auth``, ``validation``, ``server`` or ``other``
     - The same, by rules; the model is asked only about ``other``

A reply that is empty, cut off or not what was asked for is not used, and the fixed rules answer instead.

With Anthropic
--------------

.. code-block:: bash

   pip install "je_api_testka[ai]"
   export ANTHROPIC_API_KEY=...
   apitestka generate-tests openapi.json -o tests/generated.json --ai anthropic --effort high

.. code-block:: python

   from je_api_testka.ai import AnthropicAIBackend, generate_tests_from_openapi, set_ai_backend
   from je_api_testka.utils.file_process.document_file import read_document

   set_ai_backend(AnthropicAIBackend())
   set_ai_backend(AnthropicAIBackend(model="claude-sonnet-5-5", effort="low", timeout=60))
   actions = generate_tests_from_openapi(read_document("openapi.json"))

* The key is read from the environment by the ``anthropic`` package (``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN`` or an
  ``ant auth login`` profile). APITestka never takes or stores one.
* The default model is ``claude-opus-5-5`` with effort ``medium``.
* When the model declines, the API tries again with the model recommended for that case. ``fallbacks=None`` turns this off.
* A rate limit, a server error or a network failure leads to the fixed rules. A wrong key, model or parameter raises
  ``APIAIBackendException``.

The OpenAPI document, the schema or the text of the failures is what is sent. Look at generated tests before you rely on them.

Choosing a backend
------------------

* In Python: ``set_ai_backend(backend)``, or ``select_ai_backend("anthropic", model=..., effort=...)``.
* In an action file: ``["AT_select_ai_backend", {"name": "anthropic"}]``.
* On the command line: ``apitestka generate-tests ... --ai anthropic --model MODEL --effort EFFORT``.
* For everything, the MCP server included: ``APITESTKA_AI_BACKEND``, ``APITESTKA_AI_MODEL`` and ``APITESTKA_AI_EFFORT``, see
  :doc:`Configuration <../configuration/configuration_doc>`.

Another provider
----------------

.. code-block:: python

   from je_api_testka.ai import AIBackend, set_ai_backend


   class MyBackend(AIBackend):
       def complete(self, prompt, *, context=None):
           return ""                                      # the reply of your model; empty means "no answer"


   set_ai_backend(MyBackend())
