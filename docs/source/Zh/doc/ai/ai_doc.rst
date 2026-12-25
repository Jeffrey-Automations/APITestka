=======
AI 後端
=======

有三個函式可以詢問語言模型。沒有模型時它們依固定規則運作，所以其他功能都不需要這一頁的內容；除非你選擇後端，否則不會送出任何資料。

.. list-table::
   :header-rows: 1
   :widths: 24 45 31

   * - 函式
     - 結果
     - 沒有模型時
   * - ``generate_tests_from_openapi(spec)``
     - 文件每個 operation 的動作
     - 每個 operation 一個請求，內容取自範例與 schema
   * - ``generate_fake_payload(schema)``
     - 符合 JSON Schema 的值
     - 依型別產生的值
   * - ``classify_failures(records)``
     - ``network``、``auth``、``validation``、``server`` 與 ``other`` 各有多少失敗
     - 相同，依規則判斷；模型只會被問到 ``other`` 的部分

回覆是空的、被截斷，或不符合要求時不會採用，改由固定規則回答。

使用 Anthropic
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

* 金鑰由 ``anthropic`` 套件從環境讀取（``ANTHROPIC_API_KEY``、``ANTHROPIC_AUTH_TOKEN`` 或 ``ant auth login`` 設定檔）。APITestka 不接收
  也不保存金鑰。
* 預設模型是 ``claude-opus-5-5``，effort 是 ``medium``。
* 模型拒絕回答時，API 會改用針對該情況建議的模型再試一次。``fallbacks=None`` 可以關閉。
* 遇到速率限制、伺服器錯誤或網路失敗時改用固定規則。金鑰、模型或參數錯誤則丟出 ``APIAIBackendException``。

送出的內容是 OpenAPI 文件、schema，或失敗的文字。依賴產生的測試之前，請先看過內容。

選擇後端
--------

* 在 Python 裡：``set_ai_backend(backend)``，或 ``select_ai_backend("anthropic", model=..., effort=...)``。
* 在動作檔裡：``["AT_select_ai_backend", {"name": "anthropic"}]``。
* 在命令列：``apitestka generate-tests ... --ai anthropic --model MODEL --effort EFFORT``。
* 套用到所有地方，包括 MCP server：``APITESTKA_AI_BACKEND``、``APITESTKA_AI_MODEL`` 與 ``APITESTKA_AI_EFFORT``，見
  :doc:`設定 <../configuration/configuration_doc>`。

其他供應商
----------

.. code-block:: python

   from je_api_testka.ai import AIBackend, set_ai_backend


   class MyBackend(AIBackend):
       def complete(self, prompt, *, context=None):
           return ""                                      # the reply of your model; empty means "no answer"


   set_ai_backend(MyBackend())
