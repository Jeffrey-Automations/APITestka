==========
變數與資料
==========

變數讓同一組測試能在多個環境執行、把回應的值帶到下一個請求，並對多列資料重複執行。

變數的來源
----------

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - 來源
     - 做法
   * - 設定檔
     - ``apitestka run tests/ --env envs/dev.json``、``["AT_load_env_profile", {"file_path": "envs/dev.json"}]``
   * - 命令列
     - ``apitestka run tests/ --var user=ann``
   * - 回應
     - 在動作上寫 ``"extract": {"token": "json.access_token"}``
   * - 動作檔本身
     - ``["AT_set_variable", ["user", "ann"]]``
   * - 一列資料
     - ``AT_for_each_row``，見下文

使用時寫成 ``{{name}}``，見\ :doc:`動作檔 <../executor/executor_doc>`。``--var`` 優先於設定檔，後面的設定檔優先於前面的。來自 ``--var`` 與 CSV 檔的變數
都是文字。

環境設定檔
----------

設定檔是一個 JSON 物件：

.. code-block:: json

   {
     "base": "https://staging.example.invalid",
     "user": "ann",
     "token": {"$env": "SHOP_TOKEN"}
   }

``{"$env": "SHOP_TOKEN"}`` 會從同名的環境變數讀取，所以檔案可以提交到版本庫而不含機密。該環境變數未設定時會是錯誤。設定檔請放在
動作檔的資料夾之外：``apitestka run tests/`` 會執行其下的每個 JSON 檔。

資料列
------

``AT_for_each_row`` 會對 ``.csv``、``.tsv`` 或 ``.json`` 檔的每一列，或寫在檔案裡的清單，各執行一次動作：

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

執行該列的動作時，各欄位就是變數，並會遮住同名的共用變數。某一列失敗不會中止下一列；完全沒有資料列則是錯誤。

用 Python
---------

.. code-block:: python

   from je_api_testka.data import load_env_profile, render_template, variable_store
   from je_api_testka.data.variable_store import extract_and_store

   load_env_profile("envs/dev.json")
   variable_store.set("user_id", 7)
   render_template({"path": "/users/{{user_id}}"})             # {'path': '/users/7'}
   extract_and_store({"data": {"id": 7}}, "data.id", "item")   # 7, also stored as item
   variable_store.snapshot()                                   # every variable as a dict

``render_template`` 會保留沒有對應變數的 placeholder；加上 ``strict=True`` 則會丟出例外。``AT_render_template`` 預設就是嚴格模式，除非
給 ``"strict": false``。

``iter_csv_rows`` 與 ``iter_json_rows`` 以 dict 回傳檔案的每一列，``je_api_testka.runner`` 的 ``run_for_each_row`` 則是 Python 版的
``AT_for_each_row``。變數儲存區每個行程只有一份，可以在多個執行緒中安全使用。

假資料
------

``fake_uuid()``、``fake_word()`` 與 ``fake_email()`` 會產生不重複的值。在動作檔裡用 ``extract`` 保留：

.. code-block:: json

   [
     ["AT_fake_email", {"extract": {"email": "result"}}],
     ["AT_test_api_method", {"http_method": "post", "test_url": "{{base}}/users", "json": {"email": "{{email}}"}}]
   ]

``AT_generate_fake_payload`` 可以依整份 JSON Schema 產生值，見 :doc:`AI 後端 <../ai/ai_doc>`。
