==========
結果斷言
==========

傳入 ``result_check_dict`` 可自動斷言回應欄位：

.. code-block:: python

   from je_api_testka import test_api_method_requests

   # 若 status_code 不是 200，將拋出 APIAssertException
   test_api_method_requests(
       "get",
       "http://httpbin.org/get",
       result_check_dict={"status_code": 200}
   )

可斷言的欄位
-------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 欄位
     - 說明
   * - ``status_code``
     - HTTP 狀態碼
   * - ``text``
     - 回應內容（文字）
   * - ``content``
     - 回應內容（位元組）
   * - ``headers``
     - 回應標頭
   * - ``cookies``
     - 回應 Cookies
   * - ``encoding``
     - 回應編碼
   * - ``elapsed``
     - 請求耗時
   * - ``request_time_sec``
     - 請求持續時間（秒）
   * - ``request_method``
     - 使用的 HTTP 方法
   * - ``request_url``
     - 請求 URL
   * - ``request_body``
     - 請求內容
   * - ``start_time``
     - 請求開始時間
   * - ``end_time``
     - 請求結束時間

路徑與運算子
------------

key 也可以是欄位底下的點分路徑(``json.data.items[0].id``、``headers.Content-Type``、``cookies.session``),
或對 JSON 內容的 JSONPath(``$.items[*].id``,需要 ``schema`` extra)。JSONPath 只符合一個時得到該值,
符合多個時得到清單。任何狀態碼的 JSON 內容都可以檢查。

value 預設比對相等;若是所有 key 都以 ``$`` 開頭的物件,每個 key 就是一個運算子,必須全部成立。要和長得像這樣的
物件比對時,寫成 ``{"$eq": {...}}``。

.. code-block:: python

   test_api_method_requests(
       "get",
       "https://api.example.invalid/items/7",
       result_check_dict={
           "status_code": {"$gte": 200, "$lt": 300},
           "json.data.id": 7,
           "headers.Content-Type": {"$regex": "^application/json"},
           "$.data.tags[*]": {"$contains": "new"},
       },
   )

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - 運算子
     - 意義
   * - ``$eq``, ``$ne``
     - 相等、不相等
   * - ``$gt``, ``$gte``, ``$lt``, ``$lte``
     - 大小比較;型別不同一律不成立
   * - ``$in``, ``$not_in``
     - 值在清單內、不在清單內
   * - ``$contains``, ``$not_contains``
     - 子字串、清單項目或物件的 key
   * - ``$regex``
     - 值符合正規表示式
   * - ``$length``
     - 長度:數字,或另一組運算子
   * - ``$type``
     - ``string``、``integer``、``number``、``boolean``、``object``、``array`` 或 ``null``
   * - ``$exists``
     - ``true``:路徑必須存在;``false``:必須不存在
   * - ``$schema``
     - 值必須符合的 JSON Schema(``schema`` extra)

預期的錯誤回應
--------------

4xx 與 5xx 回應會記為失敗,除非 ``result_check_dict`` 指明預期這個 ``status_code``;此時會和其他回應一樣
由斷言判定:

.. code-block:: python

   result_check_dict={"status_code": 404, "json.error.code": "not_found"}
