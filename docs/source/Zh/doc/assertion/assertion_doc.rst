====
檢查
====

``result_check_dict`` 寫的是回應必須符合的條件。所有請求命令都接受它：HTTP、WebSocket、SSE、GraphQL 與 gRPC。

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "https://api.example.invalid/items",
     "result_check_dict": {
       "status_code": {"$in": [200, 206]},
       "json.items[0].id": {"$type": "integer", "$gt": 0},
       "$.items[*].name": {"$length": {"$gte": 1}},
       "headers.Content-Type": {"$regex": "^application/json"},
       "request_time_sec": {"$lt": 2}
     }
   }]

每一項都必須成立。第一個不成立的項目就是失敗的原因。

檢查什麼
--------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Key
     - 內容
   * - ``status_code``
     - 狀態碼
   * - ``json.data.items[0].id``
     - JSON 內容裡的一個值
   * - ``$.items[*].id``
     - 對 JSON 內容使用 JSONPath（``schema`` extra）。只有一個結果時就是該值，多個結果時是清單
   * - ``headers.Content-Type``
     - 標頭，不分大小寫
   * - ``cookies.session``
     - Cookie
   * - ``text``、``content``
     - 內容的文字與位元組
   * - ``request_time_sec``
     - 請求花費的秒數
   * - ``request_url``、``request_method``、``request_body``
     - 送出的內容
   * - ``encoding``、``elapsed``、``start_time``、``end_time``、``history``
     - :doc:`測試紀錄 <../test_record/test_record_doc>`\ 的其他欄位

不論狀態碼為何都有 JSON 內容，所以錯誤回應也能用同樣方式檢查。:doc:`其他協定 <../protocols/protocols_doc>`\ 的訊息有自己的 key，例如 ``events[0].data``。

怎麼檢查
--------

直接寫值表示必須相等。所有 key 都以 ``$`` 開頭的物件則是運算子，而且全部都要成立：

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 運算子
     - 成立條件
   * - ``$eq``、``$ne``
     - 相等、不相等
   * - ``$gt``、``$gte``、``$lt``、``$lte``
     - 大於、大於等於、小於、小於等於；型別不同一律不成立
   * - ``$in``、``$not_in``
     - 是清單中的一個、不是清單中的任何一個
   * - ``$contains``、``$not_contains``
     - 含有、不含這個子字串、清單項目或物件 key
   * - ``$regex``
     - 能在其中找到這個正規表示式
   * - ``$length``
     - 長度：一個數字，或運算子
   * - ``$type``
     - 型別是 ``string``、``integer``、``number``、``boolean``、``object``、``array`` 或 ``null``
   * - ``$exists``
     - ``true``：路徑存在；``false``：不存在
   * - ``$schema``
     - 符合這份 JSON Schema（``schema`` extra）

要和長得像運算子的物件比較時，寫成 ``{"$eq": {...}}``。

預期的錯誤
----------

狀態碼 400 以上算失敗，除非 ``status_code`` 預期它：

.. code-block:: json

   ["AT_test_api_method", {
     "http_method": "get", "test_url": "https://api.example.invalid/items/0",
     "result_check_dict": {"status_code": 404, "json.error.code": "not_found"}
   }]

對任何值使用 JSON Schema 與 JSONPath
------------------------------------

.. code-block:: python

   from je_api_testka import check_json_schema, check_jsonpath

   payload = {"data": {"id": 7}}
   check_json_schema(payload, {"type": "object", "required": ["data"]})
   check_jsonpath(payload, "$.data.id", expected=7)

兩者不符時都會丟出 ``APIAssertException``，並需要 ``schema`` extra。

快照
----

``assert_snapshot`` 第一次會存下值，之後都與它比較：

.. code-block:: python

   from je_api_testka import assert_snapshot

   assert_snapshot("user-by-id", {"id": 7, "seen_at": "10:02"}, ignore_keys=["seen_at"])

檔案放在 ``__snapshots__``，或 ``snapshot_dir`` 指定的位置；請提交到版本庫。``update=True`` 會寫入新的值。

整次執行的回應時間
------------------

.. code-block:: json

   ["AT_assert_sla", {"sla": {"max_ms": 2000, "p95_ms": 1500}}]

有通過的請求超過 ``max_ms``，或第 95 百分位數高於 ``p95_ms`` 時會失敗。要和先前的執行比較，見\ :doc:`趨勢 <../report/report_doc>`。
