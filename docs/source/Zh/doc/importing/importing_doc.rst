========
匯入請求
========

從手邊已有的東西開始。每個匯入工具產生的都是一般的動作，所以結果可以像手寫的檔案一樣執行、編輯與檢查。:doc:`GUI <../gui/gui_doc>` 的 **匯入**
頁面也有全部的匯入方式。

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 來源
     - 做法
   * - OpenAPI 3，JSON 或 YAML
     - ``apitestka import openapi.yaml actions.json``
   * - Postman 2.1 collection
     - ``apitestka import collection.json actions.json``
   * - HAR 錄製
     - ``convert_har("traffic.har")``、``AT_convert_har``
   * - cURL 指令
     - ``curl_to_action("curl ...")``、``AT_curl_to_action``

``apitestka import`` 會自行辨識格式；也可以用 ``--format openapi`` 或 ``--format postman`` 指定。YAML 需要 ``yaml`` extra。

OpenAPI
-------

.. code-block:: bash

   apitestka import openapi.yaml actions.json --base-url '{{base}}'
   apitestka run actions.json --var base=http://localhost:8000

每個 operation 會變成一個請求，並預期文件裡最小的 2xx 狀態碼。路徑參數、必填的查詢與標頭參數以及 JSON 內容，會用文件的範例、
預設值或 schema 型別填入。``--base-url`` 會取代文件裡的 server；``'{{base}}'`` 則留給變數決定。

之後要讓文件與測試保持一致，見\ :doc:`OpenAPI 與測試 <../spec_loop/spec_loop_doc>`。

Postman
-------

.. code-block:: bash

   apitestka import collection.json actions.json --profile dev.json
   apitestka run actions.json --env dev.json --var token=...

會匯入的內容：

* 資料夾，成為 ``tags``；
* 路徑與查詢參數、標頭，以及 raw、表單、multipart 與 GraphQL 內容；
* basic、bearer、API key 與 OAuth 2.0 授權，包括由資料夾或 collection 設定的；
* 測試腳本以 ``to.have.status(...)`` 預期的狀態碼。

Postman 的 ``{{name}}`` 變數可以直接使用，``--profile`` 會把 collection 自己的變數寫成\ :doc:`環境設定檔 <../data_layer/data_layer_doc>`。無法轉換的內容會
列在 stderr，並一併列出你還需要設定的變數：其他腳本程式碼、要上傳的檔案、``{{$guid}}`` 這類變數，以及其他授權方式。

HAR 與 cURL
-----------

HAR 檔可以從瀏覽器的網路分頁、Charles 或 mitmproxy 存下：

.. code-block:: python

   from je_api_testka import write_action_json
   from je_api_testka.integrations import convert_har, curl_to_action

   write_action_json("actions.json", convert_har("traffic.har"))
   curl_to_action("""curl -X POST https://api.example.invalid/items -H 'X-Team: shop' -d '{"name": "pen"}'""")

內容是 JSON 物件或陣列時以 ``json`` 送出，其他以 ``data`` 送出。錄製檔含有你連線階段的 cookie 與 token，所以提交之前請先看過結果。
