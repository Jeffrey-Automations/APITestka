====
契約
====

消費者契約寫的是用戶端依賴哪些回應。用戶端從自己的測試錄下它，伺服器再依它檢查，所以兩邊都不需要對方正在執行。檔案使用 Pact 規格
v2，可以送到 Pact Broker 或 Pactflow。

.. code-block:: bash

   apitestka contract record --report run_success.json --consumer web --provider shop -o pacts/web-shop.json
   apitestka contract verify pacts/web-shop.json --base-url http://localhost:8000
   apitestka contract compare pacts/web-shop.json openapi.json

``verify`` 與 ``compare`` 會印出報告，加上 ``--json`` 則是 JSON。契約不成立時以 1 結束，檔案無法讀取時以 2 結束。在動作檔裡的命令是
``AT_write_contract``、``AT_verify_contract`` 與 ``AT_check_contract_against_openapi``；後兩者失敗時，原因就是該報告。

錄製
----

方法、路徑、查詢與狀態碼都相同的請求會合併成一個互動。預設要求提供端回傳相同的結構與型別，而不是相同的值；
``--body-rule equality`` 則要求值也相同。``--base-path /api/v1`` 會去掉路徑的前綴，``--run tests/`` 會先執行動作檔。

在 Python 裡也可以手寫互動：

.. code-block:: python

   from je_api_testka.contract import add_interaction, new_pact, write_contract, write_pact

   write_contract("pacts/web-shop.json", consumer="web", provider="shop",
                  report_paths=["run_success.json"], base_path="/api/v1")

   pact = new_pact("web", "shop")
   add_interaction(pact, "get item 1", {"method": "GET", "path": "/items/1"},
                   {"status": 200, "body": {"id": 1, "name": "a"}},
                   provider_state="item 1 exists",
                   matching_rules={"$.body": {"match": "type"}})
   write_pact(pact, "pacts/by-hand.json")

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - 規則
     - 成立條件
   * - 無
     - 值相等
   * - ``{"match": "type"}``
     - JSON 型別相同。清單的每個元素都必須符合預期的第一個元素；``"min"`` 是最少的元素數量
   * - ``{"match": "regex", "regex": "..."}``
     - 值的整段文字符合

規則作用於它的路徑及底下的一切，最具體的優先；``[*]`` 與 ``.*`` 代表任何索引或 key。回應可以有契約沒提到的 key。標頭名稱不分大小寫，
``Content-Type`` 只比較媒體類型。

對執行中的提供端驗證
--------------------

每個互動都會送到提供端，再比較它的回應。互動指定了狀態時，例如「item 1 exists」，``--provider-states-url`` 是在每個互動之前接收
``{"consumer": ..., "state": ...}`` 的 URL。在 Python 裡可以由函式處理：

.. code-block:: python

   from je_api_testka.contract import ProviderTarget, read_pact, verify_pact


   def prepare(state: str) -> None:
       print(f"make sure that {state}")


   report = verify_pact(read_pact("pacts/web-shop.json"),
                        ProviderTarget("http://localhost:8000", state_handler=prepare, timeout=10))
   print(report.render_text())
   report.ok, report.to_dict()

只會送出基底 URL 底下的路徑。會離開它的路徑（``..``，包括百分比編碼）、指定其他主機的路徑，或含有查詢與片段的路徑都會被拒絕；查詢
請寫在 ``query`` 欄位。

與 OpenAPI 文件比對
-------------------

這項檢查不需要提供端正在執行。對每個互動，文件都必須有該 operation、宣告它的查詢參數且必填的都有送出、接受請求內容、宣告狀態碼
（完全相同、``2XX`` 或 ``default``），並接受回應內容。

``/items/{id}`` 這類路徑模板可以比對，第一個 server URL 的路徑會忽略。schema 可以使用本地 ``$ref``、``allOf``、``anyOf``、``oneOf``、
``nullable``、``enum``、``required`` 與 ``additionalProperties: false``。

.. code-block:: python

   from je_api_testka.contract import check_contract_against_openapi

   check_contract_against_openapi("pacts/web-shop.json", "openapi.json")      # raises APIContractException on a problem

提供端則以\ :doc:`自己的測試 <../spec_loop/spec_loop_doc>`\ 讓文件保持正確。
