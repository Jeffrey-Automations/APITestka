========
命令參考
========

:doc:`動作檔 <../executor/executor_doc>`\ 可以使用的所有命令。參數就是命令背後 Python 函式的參數；``apitestka validate`` 會檢查名稱，
``apitestka validate --schema`` 則讓編輯器能夠補全。

請求
----

.. list-table::
   :header-rows: 1
   :widths: 31 69

   * - 命令
     - 作用
   * - ``AT_test_api_method``
     - 使用 ``requests`` 的 HTTP 請求，見 :doc:`HTTP 請求 <../http/http_doc>`
   * - ``AT_test_api_method_httpx``
     - 使用 ``httpx`` 的 HTTP 請求
   * - ``AT_delegate_async_httpx``
     - 使用非同步 ``httpx`` 的 HTTP 請求，包含 HTTP/2
   * - ``AT_test_api_method_graphql``
     - GraphQL 查詢或 mutation，見\ :doc:`其他協定 <../protocols/protocols_doc>`
   * - ``AT_test_api_method_websocket``
     - 送出 WebSocket 訊息並收集回覆
   * - ``AT_test_api_method_sse``
     - 讀取 Server-Sent Events
   * - ``AT_test_api_method_grpc``
     - gRPC 的 unary 或 server streaming 呼叫

變數與資料
----------

.. list-table::
   :header-rows: 1
   :widths: 43 57

   * - 命令
     - 作用
   * - ``AT_set_variable``、``AT_get_variable``
     - 設定或讀取一個變數，見\ :doc:`變數與資料 <../data_layer/data_layer_doc>`
   * - ``AT_clear_variables``
     - 移除所有變數
   * - ``AT_load_env_profile``
     - 載入環境設定檔
   * - ``AT_extract_and_store``
     - 從你提供的資料裡取出並保留一個值
   * - ``AT_render_template``
     - 填入資料裡的 placeholder
   * - ``AT_for_each_row``
     - 對每一列資料執行一次動作
   * - ``AT_fake_uuid``、``AT_fake_word``、``AT_fake_email``
     - 隨機值
   * - ``AT_generate_fake_payload``
     - 符合 JSON Schema 的值

檢查
----

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 命令
     - 作用
   * - ``AT_check_json_schema``、``AT_check_jsonpath``
     - 檢查任何資料，見\ :doc:`檢查 <../assertion/assertion_doc>`
   * - ``AT_assert_snapshot``
     - 與存下的資料比較
   * - ``AT_assert_sla``
     - 限制這次執行的回應時間
   * - ``AT_diff_payloads``
     - 兩份資料的差異，見\ :doc:`比較 <../diff/diff_doc>`

執行動作
--------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - 命令
     - 作用
   * - ``AT_execute_action``、``AT_execute_files``
     - 執行一份動作清單，或多個動作檔
   * - ``AT_run_actions_parallel``
     - 同時啟動清單裡的所有動作，見\ :doc:`順序、標籤與平行執行 <../runner/runner_doc>`
   * - ``AT_filter_actions_by_tag``、``AT_order_actions``
     - 篩選或排序動作清單
   * - ``AT_add_package_to_executor``
     - 把獲准套件的函式變成命令，見\ :doc:`套件閘門 <../executor/executor_doc>`
   * - ``AT_add_package_to_callback_executor``
     - 同上，用於\ :doc:`回呼執行器 <../callback/callback_doc>`

連線
----

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - 命令
     - 作用
   * - ``AT_use_cassette``、``AT_stop_cassette``
     - 錄製與重播 HTTP 請求，見\ :doc:`連線 <../connection/connection_doc>`
   * - ``AT_cassette_lookup``、``AT_cassette_record``
     - 讀取或寫入 cassette 檔的一筆內容
   * - ``AT_set_dns_override``、``AT_clear_dns_override``
     - 讓某個主機改連到另一個位址

模擬伺服器
----------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 命令
     - 作用
   * - ``AT_start_flask_mock_server``
     - 啟動 HTTP 模擬伺服器；會等到它結束，見\ :doc:`模擬伺服器 <../mock_server/mock_server_doc>`
   * - ``AT_flask_mock_server_add_router``
     - 加入會呼叫函式的路由；只能從 Python 使用
   * - ``AT_mock_add_template_route``
     - 加入內容固定或使用模板的路由
   * - ``AT_mock_add_dynamic_route``
     - 加入由動態路由規則回應的路由
   * - ``AT_mock_add_webhook``
     - 加入會保留所收內容的路由
   * - ``AT_mock_add_proxy``
     - 加入可錄製與重播的 proxy
   * - ``AT_mock_load_openapi``
     - 加入 OpenAPI 文件的每個 operation
   * - ``AT_mock_start_websocket_server``、``AT_mock_stop_websocket_server``
     - 啟動與停止 WebSocket 模擬伺服器
   * - ``AT_mock_websocket_received``
     - 某個 WebSocket 路由收到的內容
   * - ``AT_mock_start_grpc_server``、``AT_mock_stop_grpc_server``
     - 啟動與停止 gRPC 模擬伺服器
   * - ``AT_mock_grpc_received``
     - 某個 gRPC 方法收到的內容

報告與趨勢
----------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 命令
     - 作用
   * - ``AT_generate_html_report``、``AT_generate_json_report``、``AT_generate_xml_report``
     - 寫出報告，見\ :doc:`報告 <../report/report_doc>`
   * - ``AT_generate_junit_report``、``AT_generate_allure_report``、``AT_generate_markdown_report``
     - 寫出給其他工具使用的報告
   * - ``AT_generate_html``、``AT_generate_json``、``AT_generate_xml``、``AT_render_markdown``
     - 回傳內容而不寫檔
   * - ``AT_generate_badge``
     - 寫出 shields.io 徽章
   * - ``AT_diff_runs``
     - 兩份 JSON 報告之間新增的失敗與恢復的項目
   * - ``AT_record_current_run``、``AT_list_trend_rows``
     - 儲存與列出各次執行的筆數
   * - ``AT_record_endpoint_latencies``
     - 依端點儲存這次執行的回應時間
   * - ``AT_detect_latency_anomalies``、``AT_assert_no_latency_anomalies``
     - 把最近一次執行與之前的比較
   * - ``AT_generate_trend_report``
     - 以 HTML 寫出趨勢
   * - ``AT_enable_tracing``、``AT_disable_tracing``
     - 為請求建立 OpenTelemetry span

OpenAPI 與契約
--------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - 命令
     - 作用
   * - ``AT_records_to_openapi``、``AT_export_openapi``
     - 用錄到的請求描述出 OpenAPI，見\ :doc:`OpenAPI 與測試 <../spec_loop/spec_loop_doc>`
   * - ``AT_infer_schema``
     - 從範例推斷 JSON Schema
   * - ``AT_check_spec_against_tests``
     - 比對文件與測試實際做的事
   * - ``AT_generate_tests_from_openapi``
     - 為文件的每個 operation 產生動作
   * - ``AT_diff_openapi_specs``、``AT_openapi_changelog``
     - 兩份文件的差異
   * - ``AT_write_contract``、``AT_verify_contract``、``AT_check_contract_against_openapi``
     - :doc:`消費者契約 <../contract/contract_doc>`

匯入、通知與負載
----------------

.. list-table::
   :header-rows: 1
   :widths: 42 58

   * - 命令
     - 作用
   * - ``AT_curl_to_action``、``AT_convert_har``
     - 把 cURL 指令或 HAR 檔轉成動作，見\ :doc:`匯入 <../importing/importing_doc>`
   * - ``AT_notify_via_webhook``、``AT_post_pr_comment``
     - 傳送到聊天室或 pull request，見\ :doc:`通知與負載測試 <../integrations/integrations_doc>`
   * - ``AT_write_load_test``、``AT_run_load_test``
     - 把請求當成 LoadDensity 負載測試執行
   * - ``AT_select_ai_backend``、``AT_classify_failures``
     - 選擇 :doc:`AI 後端 <../ai/ai_doc>`；依原因分類失敗

安全
----

.. list-table::
   :header-rows: 1
   :widths: 43 57

   * - 命令
     - 作用
   * - ``AT_basic_auth_header``、``AT_bearer_token_header``
     - 產生 ``Authorization`` 標頭，見\ :doc:`安全 <../security_advanced/security_advanced_doc>`
   * - ``AT_fetch_oauth2_token``
     - 向 token 端點索取 token
   * - ``AT_build_jwt``、``AT_aws_sigv4_headers``
     - 簽署 JWT 或 AWS 請求
   * - ``AT_scan_security_headers``、``AT_cors_preflight``
     - 找出缺少的標頭與過寬的 CORS 規則
   * - ``AT_probe_rate_limit``、``AT_probe_ssrf``
     - 對你有權測試的伺服器送出探測
   * - ``AT_fuzz_string_inputs``
     - 容易讓輸入處理出錯的字串
   * - ``AT_run_pip_audit``
     - 已安裝套件的已知弱點
