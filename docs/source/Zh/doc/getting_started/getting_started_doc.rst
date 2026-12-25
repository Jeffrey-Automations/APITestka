====
教學
====

這份教學測試一個小商店：登入、建立商品、讀取、刪除。商店是你機器上的模擬伺服器，所以整份教學都不需要網路。

1. 要測試的對象
---------------

把以下內容存成 ``mock.json``，並讓伺服器在另一個終端機裡持續執行。

.. code-block:: json

   {
     "http": {"routes": [
       {"rule": "/login", "methods": ["POST"], "body": {"access_token": "demo-token"}},
       {"rule": "/items", "methods": ["POST"], "status": 201, "body": {"id": 7, "name": "{{request.json.name}}"}},
       {"rule": "/items/7", "body": {"id": 7, "name": "pen", "price": 1.5}},
       {"rule": "/items/7", "methods": ["DELETE"], "status": 204}
     ]}
   }

.. code-block:: bash

   apitestka mock --config mock.json

2. 環境
-------

每台機器不同的部分應該放在設定檔，不要寫在測試裡。存成 ``dev.json``：

.. code-block:: json

   {
     "base": "http://127.0.0.1:8090",
     "user": "ann",
     "password": {"$env": "SHOP_PASSWORD"}
   }

``{"$env": "SHOP_PASSWORD"}`` 會從環境變數讀取，所以這個檔案可以提交到版本庫。

3. 測試
-------

存成 ``shop.json``：

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {
         "http_method": "post", "test_url": "{{base}}/login",
         "json": {"user": "{{user}}", "password": "{{password}}"},
         "extract": {"token": "json.access_token"}
       }],
       ["AT_test_api_method", {
         "http_method": "post", "test_url": "{{base}}/items",
         "headers": {"Authorization": "Bearer {{token}}"},
         "json": {"name": "pen"},
         "result_check_dict": {"status_code": 201, "json.name": "pen"},
         "extract": {"item": "json.id"}
       }],
       ["AT_test_api_method", {
         "http_method": "get", "test_url": "{{base}}/items/{{item}}",
         "headers": {"Authorization": "Bearer {{token}}"},
         "result_check_dict": {"status_code": 200, "json.price": {"$gt": 0}, "request_time_sec": {"$lt": 2}}
       }]
     ],
     "teardown": [
       ["AT_test_api_method", {
         "http_method": "delete", "test_url": "{{base}}/items/{{item}}",
         "headers": {"Authorization": "Bearer {{token}}"}
       }]
     ]
   }

* ``{{base}}`` 來自設定檔，``{{token}}`` 與 ``{{item}}`` 來自前面的回應。
* ``extract`` 把回應的一部分留給後面的動作使用。
* ``result_check_dict`` 寫的是必須成立的條件。沒有它時，低於 400 的狀態碼都算通過。
* ``teardown`` 最後執行，前面有失敗時也一樣。

4. 先檢查，再執行
-----------------

.. code-block:: bash

   export SHOP_PASSWORD=secret                     # PowerShell: $env:SHOP_PASSWORD = "secret"
   apitestka validate shop.json --env dev.json
   apitestka run shop.json --env dev.json --report html:shop

把第一個指令的 ``--env dev.json`` 拿掉，就能看出 ``validate`` 的用途：

.. code-block:: text

   shop.json: api_testka[0]: the variable base is not set before this action

打開 ``shop.html``，裡面的密碼與 token 已經遮罩。

5. 看它失敗
-----------

把 ``{"$gt": 0}`` 改成 ``{"$gt": 2}`` 再執行一次：

.. code-block:: text

   apitestka run: FAILED GET http://127.0.0.1:8090/items/7: APIAssertException('json.price: should match $gt 2 but value was 1.5')

商品仍然會被刪除，因為刪除寫在 ``teardown`` 裡。

6. 多個案例
-----------

``AT_for_each_row`` 會對檔案的每一列各執行一次動作。假設有 ``names.csv``：

.. code-block:: text

   name
   pen
   ink

.. code-block:: json

   ["AT_for_each_row", {"data_file": "names.csv", "actions": [
     ["AT_test_api_method", {
       "http_method": "post", "test_url": "{{base}}/items", "json": {"name": "{{name}}"},
       "result_check_dict": {"status_code": 201, "json.name": "{{name}}"}
     }]
   ]}]

7. 放進流程
-----------

.. code-block:: bash

   apitestka run shop.json --env ci.json --report junit:junit.xml

有任何失敗時結束碼是 1，而且多數 CI 系統都能顯示 JUnit 檔。見\ :doc:`持續整合 <../ci/ci_doc>`。

專案資料夾
----------

.. code-block:: bash

   apitestka create my_project

會寫出含有範例動作檔的 ``keyword`` 資料夾，以及執行它們的 Python 腳本所在的 ``executor`` 資料夾。見\ :doc:`專案資料夾 <../project/project_doc>`。
