# APITestka

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](../licenses/APITestka_LICENSE)
[![PyPI](https://img.shields.io/pypi/v/je_api_testka.svg)](https://pypi.org/project/je_api_testka/)
[![Documentation Status](https://readthedocs.org/projects/apitestka/badge/?version=latest)](https://apitestka.readthedocs.io/en/latest/?badge=latest)

**APITestka** 是一個輕量級、跨平台的 Python 自動化 API 測試框架。
它最初是 HTTP/HTTPS / SOAP-XML / JSON 的請求執行器,搭配報告產生與 JSON 驅動的 executor;
現在已擴充為一整套工具:變數鏈式請求、OpenAPI / Postman / HAR / cURL 匯入器、
record-replay proxy、安全性檢測、平行執行 runner,以及給 Claude 用的 MCP server 等等。

> **其他語言:**
> [English](../README.md) | [简体中文](README_zh-CN.md)

---

## 目錄

- [亮點](#亮點)
- [需求](#需求)
- [安裝](#安裝)
- [快速開始](#快速開始)
- [核心概念](#核心概念)
- [功能總覽](#功能總覽)
  - [HTTP / 協定後端](#http--協定後端)
  - [資料層](#資料層)
  - [Action 檔:變數、串接、重試與資料列](#action-檔變數串接重試與資料列)
  - [斷言、Diff 與 SLA](#斷言diff-與-sla)
  - [連線層](#連線層)
  - [模擬伺服器](#模擬伺服器)
  - [Runner](#runner)
  - [報告與可觀測性](#報告與可觀測性)
  - [生態整合](#生態整合)
  - [CLI / 開發體驗](#cli--開發體驗)
  - [pytest 外掛](#pytest-外掛)
  - [安全檢測](#安全檢測)
  - [OpenAPI 反推](#openapi-反推)
  - [測試即規格迴路](#測試即規格迴路)
  - [契約測試](#契約測試)
  - [GUI](#gui)
  - [可插拔 AI 後端](#可插拔-ai-後端)
- [Claude 用的 MCP Server](#claude-用的-mcp-server)
- [專案結構](#專案結構)
- [Optional Extras](#optional-extras)
- [開發](#開發)
- [貢獻](#貢獻)
- [安全性](#安全性)
- [授權](#授權)
- [連結](#連結)

---

## 亮點

| 類別 | 內容 |
|---|---|
| **後端** | `requests`(同步、session)、`httpx`(同步 + 非同步、HTTP/2)、WebSocket、SSE、GraphQL、gRPC |
| **資料層** | 變數儲存區、`{{var}}` 模板、CSV/JSON 資料驅動、環境設定檔、假資料 |
| **斷言** | 欄位斷言、JSON Schema、JSONPath、Snapshot、結構化 diff、OpenAPI contract drift、回應時間 SLA |
| **連線** | mTLS、Proxy、DNS override、VCR-style cassette 錄製/回放 |
| **模擬伺服器** | 靜態、動態、stateful、故障注入、OpenAPI 驅動、Jinja 模板、Webhook 接收、record-replay proxy、WebSocket 與 gRPC 端點 |
| **Runner** | 順序與平行執行、Tag 過濾、Dependency-aware 排序、Retry 策略 |
| **報告** | HTML / JSON / XML / **JUnit / Allure / Markdown** / shields.io badge / SQLite 趨勢資料庫 / Run diff / 各端點延遲趨勢與異常偵測 |
| **生態整合** | Slack / Teams / Discord webhook、GitHub PR comment、cURL & HAR 匯入、OpenAPI / Postman 匯入、LoadDensity 負載測試橋接 |
| **CLI / DX** | 子命令式 CLI、REPL、終端摘要、Shell completion、Scaffold |
| **安全** | Auth helper(Basic / Bearer / JWT / OAuth2 / AWS SigV4)、Header / CORS / Rate limit / SSRF probe、pip-audit、Fuzz |
| **Spec 反推** | 測試紀錄 → OpenAPI、JSON Schema 推斷、OpenAPI changelog、測試即規格迴路(偏移、覆蓋率、替缺口產生測試) |
| **契約測試** | 從測試執行產生 Pact v2 消費者契約、提供端驗證、與 OpenAPI 雙向比對 |
| **AI** | 可插拔後端,LLM 不可用時自動退回確定性 fallback;附 Anthropic 參考實作 |
| **MCP** | 一級支援 Claude Code,將框架曝露為 MCP 工具 |
| **GUI** | 可選 PySide6 GUI:每個功能一頁的側邊欄、附歷史與環境的請求建構器、淺色與深色主題、英 / 繁中 / 简中 / 日、嵌入 Swagger UI |
| **跨平台** | Windows、macOS、Linux,Python 3.11–3.14 |

---

## 需求

- Python 3.11 以上。CI 在 Ubuntu、macOS 與 Windows 上測試 3.11、3.12、3.13 與 3.14。
- 相依套件會自動安裝:`requests`、`Flask`、`httpx`、`defusedxml` 與 `je_action_core`。
- 選用功能需要對應的 extras,見下方「安裝」。

---

## 安裝

```bash
pip install je_api_testka
```

Optional extras(`pip install 'je_api_testka[<extra>]'`):

| Extra | 加入的功能 |
|---|---|
| `gui` | PySide6 GUI |
| `websocket` | `websockets` 給 WebSocket wrapper 使用 |
| `grpc` | `grpcio` 與 `protobuf` 給 gRPC 用戶端與 gRPC stub server |
| `schema` | `jsonschema` / `jsonpath-ng` 進階斷言 |
| `security` | `pyjwt` / `botocore` 給 JWT / AWS SigV4 |
| `otel` | `opentelemetry-api` / `opentelemetry-sdk` tracing hook |
| `mcp` | `mcp` Python SDK 給 MCP server |

---

## 快速開始

```python
from je_api_testka import test_api_method_requests, generate_html_report

test_api_method_requests(
    "get", "https://httpbin.org/get",
    result_check_dict={"status_code": 200},
)
generate_html_report("smoke")
```

JSON 驅動版本(`smoke.json`):

```json
{
  "api_testka": [
    ["AT_test_api_method", {
      "http_method": "get",
      "test_url": "https://httpbin.org/get",
      "result_check_dict": {"status_code": 200}
    }],
    ["AT_generate_html_report", {"html_file_name": "smoke"}]
  ]
}
```

```bash
apitestka run smoke.json
```

---

## 核心概念

- **後端** — 所有 HTTP 呼叫經過 `requests_wrapper` / `httpx_wrapper` /
  `websocket_wrapper` / `sse_wrapper` / `graphql_wrapper` / `grpc_wrapper`,共用同一份紀錄格式。
- **`test_record_instance`** — thread-safe 全域單例,捕捉所有 request/response;
  報告、diff、badge、trend 全部從這裡讀取。
- **Executor** — `AT_*` 命名的命令對應到 Python 函式。JSON action list 驅動它,
  所有新功能都在這裡註冊,讓 `apitestka run` 可以無痛使用。
- **套件閘門** — `AT_add_package_to_executor` 會匯入 Python 套件,並把它的成員註冊成命令,
  所以只要 action 檔或 socket 用戶端寫得出 `os`、`subprocess`,就能執行任何東西。閘門預設關閉:
  只有執行者允許的套件(含子模組)可以載入。允許的方式是 Python 裡的
  `executor.allow_packages("name", …)`、`apitestka run --allow-package name`,其他啟動方式則用環境變數
  `APITESTKA_ALLOWED_PACKAGES=name,other`。這些都不是 action 命令,所以 action 檔不能自己打開閘門;
  `executor.set_allow_arbitrary_packages(True)` 會放行所有套件。
- **VariableStore** — thread-safe 的 key/value 儲存。Action 檔的請求、auth 與斷言 action 裡的 `{{var}}`
  會從這裡填入,`extract` 則把回應的值存進來。在 Python 裡請呼叫 `render_template(...)`。
- **Optional dependencies** — 重型功能(WebSocket、JSON Schema、JWT、MCP)走 extras,
  未安裝時呼叫會拋出友善訊息。

---

### 共用請求紀錄

無效方法、URL 與選項保留舊的設定失敗紀錄，不產生 canonical 已執行請求紀錄。回應證據在中繼資料轉換前保存；包裝後的 TLS 原因仍歸類為 TLS 失敗。

Canonical 結束時間由開始時間加單調時鐘耗時計算，系統時間校正不會使區間倒退。Runner／設定錯誤與連線及其他傳輸錯誤分開記錄。

ActionCore 支援 request context 後，HTTP 包裝器可在明確的執行作用域內同步記錄 RequestRecord v1。原生回應和舊報告格式保持相容。HTTP 與斷言失敗保留實際狀態碼，傳輸失敗的未知測量值使用 null。`record_request_info=False` 排除成功紀錄，失敗仍會記錄。預設不保存本文和標頭；`from_legacy_record(..., capture_payload=True)` 可匯入本文並遮蔽敏感標頭。各 context 獨立保存紀錄，`clean_record()` 只清除舊的全域紀錄。

```python
from je_api_testka import test_api_method_requests
from je_api_testka.utils.test_record.run_context import RunContext, use_run_context

run = RunContext(source="apitestka", phase="functional", engine="requests")
with use_run_context(run):
    test_api_method_requests("get", "http://localhost:8091/get")
records_json = run.to_json()
```

## 功能總覽

### HTTP / 協定後端

| 後端 | 函式 |
|---|---|
| `requests` | `test_api_method_requests`(同步、session) |
| `httpx` 同步 | `test_api_method_httpx` |
| `httpx` 非同步 | `test_api_method_httpx_async`(`http2=True` 啟用 HTTP/2) |
| WebSocket | `test_api_method_websocket`、`test_api_method_websocket_async`(extra:`websocket`) |
| SSE | `iter_sse_events`、`test_api_method_sse` |
| GraphQL | `test_api_method_graphql`、`test_api_method_graphql_async` |
| gRPC | `test_api_method_grpc`(extra:`grpc`) |

```python
from je_api_testka import test_api_method_graphql

test_api_method_graphql(
    "https://api.example.invalid/graphql",
    query="query Get($id: ID!) { user(id: $id) { id name } }",
    variables={"id": "42"},
)
```

```python
from je_api_testka import test_api_method_grpc

test_api_method_grpc(
    "localhost:50051", "shop.Catalog/Get", {"sku": "a"},
    result_check_dict={"status_code": "OK", "json.stock": {"$gt": 0}},
    options={"descriptor_set": "shop.binpb"},     # protoc --include_imports --descriptor_set_out=shop.binpb shop.proto
)
```

有 descriptor set 時,訊息是 JSON 物件,會與 protobuf 互相轉換;沒有時以 JSON 或文字送出,與 `GrpcStubServer` 的回應相同。
其他選項有 `stream`、`tls`、`ca_file`、`client_cert` 與 `client_key`。`OK` 以外的狀態都算失敗,除非 `status_code`
指定了它。支援 unary 與 server-streaming 方法;action 檔的命令是 `AT_test_api_method_grpc`。

### 資料層

```python
from je_api_testka.data import (
    variable_store, render_template, load_env_profile,
    fake_uuid, iter_csv_rows,
)
from je_api_testka.data.variable_store import extract_and_store

load_env_profile("envs/dev.json")
extract_and_store({"data": {"id": 7}}, "data.id", "user_id")
render_template("/users/{{user_id}}")        # -> "/users/7"

for row in iter_csv_rows("data/users.csv"):
    variable_store.set("email", row["email"])
    test_api_method_requests("post", "https://x.invalid/login", json=row)
```

Executor 命令:`AT_set_variable`、`AT_get_variable`、`AT_clear_variables`、
`AT_extract_and_store`、`AT_render_template`、`AT_fake_uuid`、`AT_fake_email`、
`AT_fake_word`、`AT_load_env_profile`。

環境設定檔的值寫成 `{"$env": "API_TOKEN"}` 時會從該環境變數讀取,所以設定檔可以提交而不含密鑰。

### Action 檔:變數、串接、重試與資料列

```json
{
  "api_testka": [
    ["AT_test_api_method", {
      "http_method": "post", "test_url": "{{base}}/login",
      "json": {"user": "{{user}}", "password": "{{password}}"},
      "extract": {"token": "json.access_token"},
      "retry": 3
    }],
    ["AT_for_each_row", {"data_file": "items.csv", "actions": [
      ["AT_test_api_method", {
        "http_method": "get", "test_url": "{{base}}/items/{{id}}",
        "headers": {"Authorization": "Bearer {{token}}"},
        "result_check_dict": {"status_code": 200, "json.name": "{{name}}"},
        "tags": ["smoke"]
      }]
    ]}]
  ]
}
```

```bash
apitestka run tests.json --env envs/dev.json --var user=ann --parallel 4 --report junit:junit.xml
```

| Action 上的選項 | 意義 |
|---|---|
| `{{name}}` | 在請求、auth、斷言與 webhook 命令裡用變數儲存區的值填入。`{{user.id}}` 與 `{{items[0]}}` 可以深入變數內部。整個字串只有一個 placeholder 時保留變數的型別。 |
| `extract` | 從回應取值存成變數,路徑寫法和 `result_check_dict` 相同。非請求命令用 `result` 代表整個回傳值。 |
| `retry` | 嘗試次數,或 `max_attempts`、`initial_delay_seconds`、`backoff_factor`、`max_delay_seconds`、`jitter`。只計入最後一次的結果。 |
| `render_variables` | `false` 會原樣送出 placeholder;`true` 讓你自己的命令也填入變數。 |
| `id`、`depends_on`、`tags` | 排序與挑選。 |
| `profiles` | 該 action 屬於哪些執行方式,預設全部(見生態整合)。 |

變數未定義時該 action 會失敗:請求不會送出,報告裡看得到這筆失敗,執行以狀態 1 結束。請求或 `extract` 失敗時,
原本要設定的變數會被移除,之後的 action 不會用到舊值。模擬伺服器與模板命令的 placeholder 保持原樣。

`AT_for_each_row` 會對 CSV、TSV、JSON 檔(`data_file`)或內嵌 `rows` 清單的每一列執行一次 actions,欄位就是變數。

### 斷言、Diff 與 SLA

```python
from je_api_testka import (
    check_json_schema, check_jsonpath, assert_snapshot,
    RetryPolicy, retry_call,
)
from je_api_testka.diff import diff_payloads, diff_openapi_specs
from je_api_testka.diff.sla_check import ResponseSLA, assert_sla

check_json_schema(payload, {"type": "object", "required": ["id"]})
check_jsonpath(payload, "$.data.id", expected=7)
assert_snapshot("user-by-id", payload, ignore_keys=["timestamp"])
diff = diff_payloads(prod_response, staging_response, ignore_paths=["server_time"])
assert_sla(records, ResponseSLA(max_ms=2000, p95_ms=1500))
assert_sla(sla={"max_ms": 2000})   # 目前錄下的執行;JSON:["AT_assert_sla", {"sla": {...}}]
```

**`result_check_dict`。** key 可以是紀錄欄位(`status_code`、`text`、`request_time_sec`…)、欄位底下的點分路徑
(`json.data.items[0].id`、`headers.Content-Type`、`cookies.session`),或對 JSON 內容的 JSONPath
(`$.items[*].id`,需要 `schema` extra)。value 預設比對相等,也可以是一組必須全部成立的運算子:`$eq`、`$ne`、
`$gt`、`$gte`、`$lt`、`$lte`、`$in`、`$not_in`、`$contains`、`$not_contains`、`$regex`、`$length`、`$type`、
`$exists` 與 `$schema`(JSON Schema,需要 `schema` extra)。

```json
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
```

**預期的錯誤回應。** 4xx 與 5xx 回應會算失敗,除非 `result_check_dict` 指明預期這個 `status_code`;
`{"status_code": 404, "json.error.code": "not_found"}` 可以像其他回應一樣測試錯誤回應。

### 連線層

```python
from je_api_testka.connection import (
    ConnectionOptions, apply_to_requests_kwargs,
    dns_override, Cassette, replay_or_record,
)

options = ConnectionOptions(cert=("c.crt", "c.key"),
                            proxies={"https": "http://proxy:8080"})

with dns_override({"api.example.invalid": "127.0.0.1"}):
    test_api_method_requests("get", "https://api.example.invalid/health")

cassette = Cassette("tape.json")  # 離線 replay-or-record
```

**整次執行都套用。** 兩者都可以直接開啟,不必在 Python 裡包住請求:

```json
["AT_use_cassette", {"file_path": "tape.json", "mode": "auto"}],
["AT_set_dns_override", {"mapping": {"api.example.invalid": "127.0.0.1"}}]
```

```bash
apitestka run tests/ --cassette tape.json --cassette-mode replay --dns api.example.invalid=127.0.0.1
```

`auto` 會用開始時 cassette 裡已有的回應,其他的才送出並錄下;`replay` 完全不使用網路;`record` 會全部重新送出。`requests`、
`httpx` 與 GraphQL 的請求都會經過它,WebSocket、SSE 與 gRPC 不會。請求以 method、URL 與內容辨識,所以每一種只保存
最後一個回應:錄製時,重試與輪詢每次都會送出;重播時則直接得到最後的答案。請求標頭不會保存,cookie 的值會遮蔽,但 URL 與內容會原樣保存,所以請用
測試帳號錄製。`AT_stop_cassette` 與 `AT_clear_dns_override` 可以關閉。

`cert`、`proxies`(單一 URL,或 scheme 對應 URL)與 `verify` 在 `requests` 和兩種 `httpx` 後端的用法相同,
可以來自 `ConnectionOptions`,也可以直接當成請求的關鍵字參數。

### 模擬伺服器

`FlaskMockServer` 現在支援以下功能:

| 功能 | API |
|---|---|
| 靜態 routes | `flask_mock_server_instance.add_router({...})` |
| 動態 routes | `server.add_dynamic_route(...)` 搭配 `DynamicRouter` |
| Stateful 儲存 | `server.state`(`StatefulStore`) |
| 故障注入 | `server.fault_injector.configure(latency_seconds=..., failure_probability=...)` |
| OpenAPI 驅動 | `server.load_openapi(spec)` |
| 模板回應 | `server.add_template_route("/x", {"msg": "{{name}}"})` |
| 接收 Webhook | `server.add_webhook("/hook")`,讀 `server.webhook_receiver.all()` |
| Record-replay | `server.add_proxy("https://upstream", "tape.json")` |

```bash
apitestka mock --host 0.0.0.0 --port 9000
apitestka mock --config mock.json       # HTTP routes 再加上 WebSocket 與 gRPC 端點
```

**WebSocket 與 gRPC 端點。** `WebSocketMockServer`(`websocket` extra)提供照腳本回應的路由:
連線時送出問候、已知訊息查回覆表、其他訊息走 fallback(`{{message}}` 會回聲,`null` 不回應)。
`GrpcStubServer`(`grpc` extra)不需要編譯 stub,直接用完整路徑提供方法:固定的 unary 回應、
server stream,或回傳某個狀態碼的錯誤。payload 是原始 bytes,所以序列化好的 protobuf 可以給
產生出來的 client 用;`str` 以 UTF-8 送出,其他 JSON 值以精簡 JSON 送出。兩者都會保留收到的內容
供斷言使用,未知的 WebSocket 路徑會以 HTTP 404 拒絕。

```python
from je_api_testka.utils.mock_server.websocket_mock import WebSocketMockServer, WebSocketRoute
from je_api_testka.utils.mock_server.grpc_stub import GrpcStubServer

with WebSocketMockServer(port=0) as ws:          # port 0 picks a free port
    ws.add_route("/chat", WebSocketRoute(replies={"ping": "pong"}))
    ...                                          # connect to f"{ws.url}/chat"
    ws.received("/chat")                         # frames the route got

with GrpcStubServer(port=0) as grpc_mock:        # needs the grpc extra
    grpc_mock.add_unary_response("/shop.Catalog/Get", {"id": 1})
    ...                                          # grpc.insecure_channel(grpc_mock.address)
```

`--config` 檔可以描述三種端點,每一段都可以省略:

```json
{
  "http": {"routes": [{"rule": "/health", "body": {"ok": true}}], "openapi": "spec.json"},
  "websocket": {"port": 8765, "routes": {"/chat": {"greeting": "hi", "replies": {"ping": "pong"}}}},
  "grpc": {"port": 50051, "methods": {
    "/shop.Catalog/Get": {"response": {"id": 1}},
    "/shop.Catalog/List": {"stream": [{"id": 1}, {"id": 2}]},
    "/shop.Catalog/Delete": {"error": {"code": "PERMISSION_DENIED", "details": "read only"}}
  }}
}
```

JSON action 也能操作同樣的 mock:`AT_mock_start_websocket_server` / `AT_mock_start_grpc_server`
(`routes` / `methods` 用上面的設定格式)、`AT_mock_websocket_received` / `AT_mock_grpc_received`,
以及 `AT_mock_stop_websocket_server` / `AT_mock_stop_grpc_server`。

### Runner

```python
from je_api_testka.runner import (
    run_actions_parallel, filter_actions_by_tag, order_actions,
)

actions = order_actions(filter_actions_by_tag(actions, {"smoke"}))
results = run_actions_parallel(actions, max_workers=8)
```

### 報告與可觀測性

```python
from je_api_testka import (
    generate_html_report, generate_json_report, generate_xml_report,
)
from je_api_testka.utils.generate_report.junit_report import generate_junit_report
from je_api_testka.utils.generate_report.allure_report import generate_allure_report
from je_api_testka.utils.generate_report.markdown_report import generate_markdown_report
from je_api_testka.utils.generate_report.badge import generate_badge
from je_api_testka.utils.generate_report.run_diff import diff_runs
from je_api_testka.utils.generate_report.trend_store import record_current_run

generate_html_report("report")
generate_junit_report("junit.xml")          # GitHub Actions / Jenkins
generate_allure_report("allure-results")    # `allure generate` 可吃
generate_markdown_report("report.md")       # Slack / GitHub 友善
generate_badge("badge.json")                # shields.io endpoint
record_current_run("trend.sqlite")          # 歷史趨勢
```

**回應時間趨勢與異常偵測。** `record_endpoint_latencies` 把每次執行各端點的延遲(次數、平均、p50、p95、
最大值)存進趨勢資料庫。端點是 method 加上路徑樣板:有 OpenAPI 時用它的樣板,否則把路徑裡的識別碼一般化
(`/items/42` → `/items/{id}`)。`detect_latency_anomalies` 拿最近一次執行的每個端點,和它先前幾次執行
(預設 20 次、至少 5 次)的中位數與 MAD 比較;變慢至少 20 % 且 5 ms、而且 robust z-score 超過 3.5 才算異常,
這些都可以調整。`generate_trend_report` 寫出每個端點附 sparkline 的 HTML 表格。JSON action:
`AT_record_endpoint_latencies`、`AT_detect_latency_anomalies`、`AT_assert_no_latency_anomalies`、
`AT_generate_trend_report`。

```python
from je_api_testka.utils.generate_report.latency_trends import (
    record_endpoint_latencies, detect_latency_anomalies, assert_no_latency_anomalies,
)
from je_api_testka.utils.generate_report.trend_report import generate_trend_report

record_endpoint_latencies("trend.sqlite", run_label="build-128")   # 每次執行後
assert_no_latency_anomalies("trend.sqlite", {"metric": "p95_ms", "threshold": 3.5})
generate_trend_report("trends.html", "trend.sqlite")
```

```bash
apitestka trend record --report run_success.json --label build-128 --openapi openapi.json
apitestka trend check            # 有異常時結束碼為 1
apitestka trend report -o trends.html
```

OpenTelemetry hook(沒裝 `opentelemetry-api` 時自動 no-op):

```python
from je_api_testka.utils.observability import instrument_request

with instrument_request("GET", "https://x.invalid"):
    test_api_method_requests("get", "https://x.invalid")
```

設定 `APITESTKA_OTEL=1`(或執行 `AT_enable_tracing`)會讓每個 HTTP 請求都有一個 span,含 method、URL 與狀態碼。
span 會送到現有的 tracer provider,例如用 `opentelemetry-instrument apitestka run` 啟動時;沒有 provider 時,
`APITESTKA_OTEL=console` 或 `otlp` 會建立對應的 exporter。

### 生態整合

```python
from je_api_testka.integrations import (
    notify_via_webhook, post_pr_comment,
    curl_to_action, convert_har,
)
from je_api_testka.cli.import_specs import convert_spec_file

notify_via_webhook("https://hooks.slack.invalid/...", summary="...", platform="slack")
post_pr_comment("acme/widget", pr_number=42, token="<gha-token>")

action = curl_to_action("curl -X POST https://api/x -d '{\"a\":1}'")
actions = convert_har("traffic.har")
actions = convert_spec_file("openapi.json", spec_format="openapi")
```

每個匯入工具都回傳 `["AT_test_api_method", {...}]` 形式的 action,`execute_action`
可以直接執行。runner 的中繼資料(`id`、`depends_on`、`tags`、`profiles`)可以留在 kwargs 裡,
executor 呼叫前會先拿掉。

**用 LoadDensity 做負載測試。** 同一批請求可以在
[LoadDensity](https://github.com/Jeffrey-Automations/LoadDensity)(Locust)上跑負載測試。
`AT_test_api_method` 與 `AT_test_api_method_httpx` action,或存下報告裡錄到的流量,會變成 LoadDensity 的
HTTP task:URL、method、`params`、`headers`、`cookies`、`json`、`data`、`timeout`、`allow_redirects` 與
`verify` 原樣帶過去,`result_check_dict["status_code"]` 變成狀態碼斷言。其他 action 與相對網址會被略過並列出。
`load run` 在獨立行程啟動 LoadDensity(`python -m je_load_density --execute_file`),並依它的摘要判斷結果:
沒有任何請求、失敗率超過 `--max-failure-rate` 或 p95 超過 `--max-p95-ms` 時結束碼為 1。

```bash
pip install je_load_density            # 裝在這個直譯器,或用 --python 指定另一個
apitestka load convert --actions smoke.json -o load.json --users 20 --time 30
apitestka load run --actions smoke.json --users 20 --spawn-rate 5 --time 30 \
    --max-failure-rate 0.01 --max-p95-ms 500
apitestka load run --report run_success.json --time 60 --python /opt/ld/bin/python
```

JSON action:`AT_write_load_test` 寫出 LoadDensity 檔案;`AT_run_load_test` 執行它,超過門檻時該 action 失敗。

```json
["AT_run_load_test", {"action_file": "smoke.json", "profile": {"user_count": 20, "test_time": 30},
                      "thresholds": {"max_failure_rate": 0.01, "max_p95_ms": 500}}]
```

**一份腳本,三種執行方式。** 帶有 `execution_profiles` 的 action 檔可以當功能測試、負載測試或監控執行,
請求與檢查只寫一次:

```json
{
  "api_testka": [
    ["AT_test_api_method", {"id": "login", "http_method": "post", "test_url": "{{base}}/login",
                            "json": {"user": "ann"}, "result_check_dict": {"status_code": 201},
                            "extract": {"token": "json.token"}}],
    ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me",
                            "headers": {"Authorization": "Bearer {{token}}"},
                            "result_check_dict": {"status_code": 200, "json.name": "ann"}}],
    ["AT_generate_html_report", {"html_file_name": "smoke", "profiles": ["functional"]}]
  ],
  "execution_profiles": {
    "functional": {},
    "load": {"engine": "asyncio", "user_count": 20, "spawn_rate": 5, "test_time": 30,
             "sla": {"max_failure_rate": 0, "max_p95_ms": 200}},
    "synthetic": {"interval_seconds": 60, "failure_threshold": 2, "recovery_threshold": 1}
  }
}
```

```bash
apitestka profile check smoke.json --var base=http://localhost:8000       # 不送出任何請求
apitestka profile functional smoke.json --var base=http://localhost:8000
apitestka profile load smoke.json --env envs/dev.json --python /opt/ld/bin/python
apitestka profile synthetic smoke.json --env envs/prod.json               # 持續執行到中斷為止
```

- **functional** 執行一次。任何步驟或請求失敗,整次執行就算失敗。選項:`workers`。
- **load** 轉換步驟後在 LoadDensity 上執行,依 `sla` 判定(`max_failure_rate`、`max_p95_ms`、`min_requests`)。
  其他選項與 `apitestka load run` 相同:`engine`(`locust` 或 `asyncio`)、`user`、`user_count`、`spawn_rate`、
  `test_time`、`mode`。
- **synthetic** 用 WebRunner 的監控器重複執行功能檢查(`pip install je_web_runner`),不會對目標施加負載。
  每次檢查印出一行 JSON,狀態改變時再多一行:連續失敗 `failure_threshold` 次轉為 red,連續通過
  `recovery_threshold` 次轉為 green。

步驟預設屬於每一種執行方式,也可以用 `profiles` 指定。送出任何請求之前會先檢查腳本,並列出每個問題與所在步驟
(結束碼 2)。負載模式下,步驟的每個部分都必須在 LoadDensity 有對應功能,不會無聲略過:

- 檢查:`status_code`、`json` 路徑、`headers.<name>` 的固定值或 `$eq`,以及 `text` 的 `$contains` / `$not_contains`。
- `extract` 可讀取同樣的位置,每個虛擬使用者各有自己的值。這些值在負載模式下是文字,因此不能單獨放在 `json`
  內容或檢查裡,因為那些地方會區分型別。
- `retry`、檔案上傳,以及請求、`AT_set_variable`、`AT_load_env_profile` 以外的指令都沒有對應。
- 使用 Locust 引擎時,步驟若有其他檢查或 `extract`,還需要 `status_code` 檢查。

負載模式下的 `extract` 需要 0.0.86 之後的 LoadDensity 版本。Python 介面在 `je_api_testka.profiles`
(`prepare_run`、`run_functional`、`run_load`、`monitor`)。

**Socket 伺服器。** `start_apitestka_socket_server()` 會執行任何連得上的人送來的 action。設定
`APITESTKA_SOCKET_TOKEN`(或傳入 `secret=`)後,每個請求的第一行都必須是 `AUTH <secret>`。連線沒有加密,
所以請讓伺服器留在 `localhost` 或可信任的網路。

### CLI / 開發體驗

```bash
apitestka run actions.json              # 也可給目錄
apitestka run tests/ --env envs/dev.json --var user=ann           # 先載入設定檔的變數,再逐一覆寫
apitestka run tests/ --tag smoke --parallel 8                     # 挑選 action,連同它們的相依項目
apitestka run tests/ --report junit:junit.xml --report html:run   # html、json、xml、junit、markdown 或 allure
apitestka run tests/ --allow-package my_helpers                   # 見核心概念的套件閘門
apitestka create my_project
apitestka mock --port 9000
apitestka import openapi.json out.json --base-url '{{base}}'    # 含範例參數、內容與預期狀態碼
apitestka repl                          # JSON action REPL
apitestka summary                       # ANSI 彩色摘要
apitestka scaffold https://api/x out.json
apitestka completion bash               # source >> ~/.bashrc
apitestka mcp                           # 走 stdio 啟動 MCP server
apitestka openapi --report run_success.json -o openapi.json   # 從存下的執行結果反推規格
apitestka openapi --run actions.json    # 先執行再印出反推的規格
apitestka contract verify pacts/web-shop.json --base-url http://localhost:8000   # 見契約測試
apitestka generate-tests openapi.json -o actions.json [--ai anthropic]         # 見可插拔 AI 後端
apitestka load run --actions smoke.json --users 20 --time 30                    # 見生態整合
apitestka profile synthetic smoke.json                                          # functional、load 或 synthetic
apitestka trend check                                                           # 見報告與可觀測性
apitestka spec check openapi.json --run tests/ --min-coverage 0.8               # 見測試即規格迴路
```

`python -m je_api_testka -e/-d/--execute_str` 與 `apitestka run` 在有動作丟出例外、或有請求被記錄為失敗時，會以狀態 1 結束；其餘動作仍會先執行完。`apitestka run` 還會把每筆失敗列在 stderr；路徑、設定檔或標籤導致沒有東西可執行時，以狀態 2 結束。使用 `--parallel` 時，請求會等待它 `depends_on` 的動作，以及用 `extract` 設定它所用變數的請求；請求以外的命令會在原本的位置單獨執行。由 [TestPioneer](https://github.com/Jeffrey-Automations/TestPioneer) 啟動時（它會設定 `TEST_PIONEER_ARTIFACT_DIR`），以相對名稱要求的報告（HTML、JSON、XML、JUnit、Markdown、Allure、badge）會寫到該目錄底下，因此流程不必再為它寫 `artifacts:`。

### pytest 外掛

安裝套件時會註冊一個 pytest 外掛(entry point `pytest11` → `je_api_testka.pytest_plugin.plugin`),
它會收集 action 檔,並提供三個 fixture。

**把 action 檔當成測試。** 檔名以 `.apitestka.json` 結尾的每個檔案都是一個測試。失敗時每個失敗的 action 或請求各列
一行,而且不會把紀錄或變數留給下一個測試:

```bash
pytest tests/ --apitestka-env envs/dev.json     # runs tests/login.apitestka.json as the test "login"
```

`--apitestka-env` 可以重複;pytest ini 檔的 `apitestka_env` 列出每次都要載入的設定檔。

| Fixture | 測試得到什麼 |
|---|---|
| `apitestka_record` | 全域的 `test_record_instance`,測試後清空 |
| `apitestka_clean_record` | 在測試前後都清空全域紀錄 |
| `apitestka_mock_server` | 在背景執行緒、`127.0.0.1` 上的全新 `FlaskMockServer`;埠號來自 `unused_tcp_port_factory`,所以需要 `pytest-asyncio` |

```python
from je_api_testka import test_api_method_requests


def test_health(apitestka_record):
    test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
    assert not apitestka_record.error_record_list
```

### 安全檢測

```python
from je_api_testka.security import (
    basic_auth_header, bearer_token_header, build_jwt, aws_sigv4_headers,
    scan_security_headers, cors_preflight, probe_rate_limit, probe_ssrf,
    fuzz_string_inputs, run_pip_audit,
)

scan_security_headers(response_headers)              # HSTS / CSP / nosniff…
cors_preflight("https://api/x", origin="https://app")
probe_rate_limit("https://api/x", burst=20)
probe_ssrf("https://api/fetch", parameter="url")
run_pip_audit()
```

`fetch_oauth2_token(token_url, client_id, client_secret)` 會取得 OAuth 2.0 token(`grant` 沒有指定時是
`client_credentials`)。在 action 檔裡用 `extract` 留下它,下一個請求就能使用:

```json
["AT_fetch_oauth2_token", {"token_url": "{{auth}}/token", "client_id": "app", "client_secret": "{{secret}}",
                           "extract": {"token": "result.access_token"}}],
["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me", "headers": {"Authorization": "Bearer {{token}}"}}]
```

token 與 client secret 不會寫進日誌、測試紀錄或 cassette。

### OpenAPI 反推

```python
from je_api_testka.spec import (
    infer_schema, records_to_openapi, build_openapi, export_openapi, load_report_records, openapi_changelog,
)

records_to_openapi(title="Recovered", version="0.1.0")   # 從記憶體中的測試紀錄
build_openapi(["run_success.json"])                  # 測試紀錄加上存下的 JSON 報告
export_openapi("openapi.json", ["run_success.json"]) # 同上,並寫成 UTF-8 JSON
openapi_changelog(prev_spec, current_spec)           # markdown changelog
```

同一個 method 與路徑的紀錄會合併成一個 operation:每個出現過的狀態碼各有一筆 response,
查詢參數名稱變成 `in: query` 參數,JSON 或文字內容變成回應與請求內容的 schema。
存下的報告是 `generate_json_report` 產生的 `<name>_success.json`;`AT_export_openapi`
指令與 `apitestka openapi` 也讀得到它。

### 測試即規格迴路

`apitestka spec check` 讓已提交的 OpenAPI 文件與測試保持一致。它先執行測試(或讀存下的報告),再做三件事:

- **偏移**:每個錄下的請求都用契約互動的方式和文件比對(operation、查詢參數、請求內容、宣告的狀態碼、回應 schema);
  打到文件沒宣告的 operation 會列為未文件化。
- **覆蓋率**:列出沒有任何測試碰到的已文件化 operation;`--min-coverage` 在低於比例時讓執行失敗。
- **補上缺口**:`--missing-actions` 為沒測到的 operation 寫出 action(有設 AI backend 時用它,否則用文件裡的範例
  產生確定性的請求)。`--inferred-spec` 寫出測試描述出來的文件,路徑會歸到已提交的樣板底下
  (`/items/7` → `/items/{id}`)。

有未文件化的 operation、偏移問題或覆蓋率不足時結束碼為 1。JSON action:`AT_check_spec_against_tests`
(失敗時該 action 會帶著報告失敗)。

```bash
apitestka spec check openapi.json --run tests/ --min-coverage 0.8 \
    --missing-actions tests/generated.json --inferred-spec build/openapi.inferred.json
```

```python
from je_api_testka.spec.spec_loop import check_records_against_spec, missing_test_actions, infer_spec_from_tests

report = check_records_against_spec(records, committed_spec)   # records:這次執行的成功紀錄
report.coverage, report.uncovered, report.undocumented, report.problems
actions = missing_test_actions(committed_spec, report)
```

### 契約測試

Pact 風格的雙向消費者契約(`je_api_testka.contract`)。消費端的測試執行會變成 Pact v2 檔案格式的
契約,可以直接送到 Pact Broker 或 Pactflow。回應內容預設帶 `type` 比對規則:提供端必須回傳相同的
結構與值的型別,而不是相同的值。契約接著從兩邊檢查:

- **提供端驗證**:把每個互動重播到執行中的提供端,檢查狀態碼相同、契約列出的 header 都在
  (`Content-Type` 只比 media type)、內容符合比對規則(`type`、`regex`、`min`;物件可以多帶欄位)。
  提供端狀態(`providerState`)透過 Python 函式或設定 URL 建立,設定 URL 會收到
  `{"consumer": ..., "state": ...}`。
- **雙向檢查**:不用啟動提供端,直接把契約和提供端的 OpenAPI 文件比對:operation 存在(路徑樣板可比對)、
  查詢參數有宣告且必填的有送、請求內容符合 schema、狀態碼有宣告(完全相同、`2XX` 或 `default`)、
  回應內容符合 schema(`$ref`、`allOf` / `anyOf` / `oneOf`、`nullable`)。提供端用自己的測試執行
  維持 OpenAPI 文件正確,例如用 `apitestka openapi`。

```python
from je_api_testka.contract import write_contract, verify_contract, check_contract_against_openapi

# 消費端:測試執行(目前紀錄加上存下的報告)變成契約
write_contract("pacts/web-shop.json", consumer="web", provider="shop", report_paths=["run_success.json"])
# 提供端:把契約重播到執行中的提供端
verify_contract("pacts/web-shop.json", base_url="http://localhost:8000")
# 雙向:不用提供端,直接和它的 OpenAPI 文件比對
check_contract_against_openapi("pacts/web-shop.json", "openapi.json")
```

```bash
apitestka contract record --report run_success.json --consumer web --provider shop -o pacts/web-shop.json
apitestka contract verify pacts/web-shop.json --base-url http://localhost:8000
apitestka contract compare pacts/web-shop.json openapi.json
```

`verify` 與 `compare` 會印出報告(`--json` 輸出 JSON),契約不成立時結束碼為 1。JSON action:
`AT_write_contract`、`AT_verify_contract`、`AT_check_contract_against_openapi`(後兩者失敗時該 action
會帶著報告失敗)。

提供者驗證只接受所選基底 URL 下的絕對 URL 路徑。送出前會拒絕路徑穿越（包含百分比編碼）、主機資訊、內嵌查詢與片段；查詢請使用獨立 query 欄位。

### GUI

```bash
pip install 'je_api_testka[gui]'
python -m je_api_testka.gui.main_window
```

側邊欄通往各功能的頁面,下方是主控台:

- **請求**:method、URL、後端與環境在同一列;參數、標頭、內容、驗證與選項放在回應(狀態、時間、大小、排版後的內容、
  標頭)旁邊,左側是請求歷史。`{{name}}` 預留位置會套用啟用中環境的值,**複製成 action** 會把請求轉成 executor JSON。
- **環境**:具名的變數組,可啟用、匯入與匯出。
- **執行器**:執行輸入的 action JSON、檔案或資料夾。
- **紀錄與報告**:以表格呈現測試紀錄與明細、失敗清單,並產生 HTML、JSON、XML、JUnit、Markdown 與 Allure 報告。
- **模擬伺服器**、**契約**、**OpenAPI**(推導、測試即規格檢查、用 AI 後端產生測試)、**負載測試**(LoadDensity)、
  **趨勢**(延遲異常與 HTML 報告)與 **工具**(JSON、XML、建立專案)。

視窗有淺色與深色主題(純 Qt style sheet;**主題** 預設跟隨系統),以及 English、繁體中文、简体中文、日本語四種語言。
切換語言會保留請求歷史、環境與正在執行的模擬伺服器。`je_api_testka.gui.main_widget.APITestkaWidget` 是可嵌入的 widget,PyBreeze 就是嵌入它。頁面背後的邏輯
(`request_model`、`history_panel`、`env_manager_model`)不依賴 Qt。

### 可插拔 AI 後端

有三個工具會詢問語言模型:`generate_tests_from_openapi`(為每個 operation 產生 action)、
`generate_fake_payload`(產生符合 JSON Schema 的值)與 `classify_failures`(替規則分不出來的錯誤貼標籤)。
預設 `NoOpAIBackend` 不會碰網路,各工具會改用確定性的 fallback;回覆是空的或無法使用時也一樣
(產生的 action 必須是 `["AT_...", {...}]` 組成的 JSON list)。

`AnthropicAIBackend`(`ai` extra)是用 Anthropic API 的參考實作。憑證取自 `anthropic` SDK 讀的環境
(`ANTHROPIC_API_KEY` 或 `ant auth login` 設定檔),不會保存金鑰。預設模型是 `claude-opus-5-5`,並明確送出
effort `medium`。伺服器端的拒答 fallback 預設開啟(`fallbacks="default"`),傳 `fallbacks=None` 可關閉。
遇到拒答、回覆被截斷、速率限制、伺服器錯誤或網路失敗時會改用確定性 fallback;請求被拒(金鑰錯誤、
未知模型)則丟出 `APIAIBackendException`。

```python
from je_api_testka.ai import AnthropicAIBackend, set_ai_backend, generate_tests_from_openapi

set_ai_backend(AnthropicAIBackend())                   # claude-opus-5-5, effort "medium"
set_ai_backend(AnthropicAIBackend(model="claude-sonnet-5-5", effort="low", timeout=60))
actions = generate_tests_from_openapi(my_openapi_spec)
```

選擇 backend 的方式:`set_ai_backend(...)`、`select_ai_backend("anthropic", model=..., effort=...)`、
`AT_select_ai_backend` action,或環境變數:沒有明確選擇時,第一次使用會讀 `APITESTKA_AI_BACKEND`
(`noop` 或 `anthropic`)、`APITESTKA_AI_MODEL` 與 `APITESTKA_AI_EFFORT`。

```bash
pip install 'je_api_testka[ai]'
export ANTHROPIC_API_KEY=...                            # or an `ant auth login` profile
apitestka generate-tests openapi.json -o actions.json --ai anthropic --effort high
APITESTKA_AI_BACKEND=anthropic apitestka mcp            # any entry point, no code changes
```

其他 provider 也用同樣方式接上:繼承 `AIBackend` 並實作 `complete(prompt, *, context)`。

---

## Claude 用的 MCP Server

APITestka 內建 [MCP](https://modelcontextprotocol.io/) server,讓 Claude 等
MCP-compatible client 可以直接驅動本框架。共曝露十一個工具:

| Tool | 用途 |
|---|---|
| `apitestka_run_action` | 執行 action list |
| `apitestka_test_api` | 一次性 HTTP 請求(走 `requests` 後端) |
| `apitestka_curl_to_action` | cURL → action JSON |
| `apitestka_har_import` | HAR 檔 → action list |
| `apitestka_render_markdown` | 從目前紀錄產 Markdown 報告 |
| `apitestka_records_to_openapi` | 從測試紀錄或存下的報告(`report_paths`)反推 OpenAPI 文件 |
| `apitestka_check_spec` | 用 OpenAPI 文件檢查紀錄:不符之處、文件沒有的請求、涵蓋率 |
| `apitestka_verify_contract` | 對執行中的 provider 重播 consumer 契約 |
| `apitestka_compare_contract` | 不執行 provider,直接比對 consumer 契約與 OpenAPI 文件 |
| `apitestka_clear_records` | 清空測試紀錄 |
| `apitestka_get_records` | 拿目前的成功 / 失敗紀錄 |

安裝與啟動:

```bash
pip install 'je_api_testka[mcp]'
apitestka-mcp        # 或: apitestka mcp / python -m je_api_testka.mcp_server
```

Claude Code 設定(`~/.claude/mcp.json`):

```json
{
  "mcpServers": {
    "apitestka": {
      "command": "apitestka-mcp"
    }
  }
}
```

---

## 專案結構

```
je_api_testka/
├── __init__.py              # 公開 API
├── __main__.py              # 舊版 CLI 進入點
├── ai/                      # 可插拔 AI 後端 + 周邊
├── cli/                     # apitestka CLI 子命令、REPL、shell completion
├── connection/              # ConnectionOptions、DNS override、Cassette
├── contract/                # Pact 風格消費者契約、提供端驗證、OpenAPI 比對
├── data/                    # VariableStore、template、faker、env profile
├── diff/                    # Response diff / contract drift / SLA
├── graphql_wrapper/         # GraphQL helper
├── grpc_wrapper/            # gRPC 用戶端
├── gui/                     # 可選 PySide6 GUI + headless model
├── httpx_wrapper/           # httpx 同步 + 非同步 wrapper
├── integrations/            # 通知、PR comment、匯入器
├── mcp_server/              # Claude / MCP server
├── pytest_plugin/           # pytest fixtures、把 action 檔當測試
├── requests_wrapper/        # requests wrapper
├── runner/                  # Parallel / tag / dependency runner
├── security/                # Auth、fuzz、header / CORS / SSRF / rate limit / CVE
├── spec/                    # OpenAPI 反推 / changelog
├── sse_wrapper/             # SSE helper
├── utils/                   # Executor、mock server、報告產生器等
└── websocket_wrapper/       # WebSocket wrapper
```

---

## Optional Extras

```bash
pip install 'je_api_testka[websocket]'
pip install 'je_api_testka[grpc]'
pip install 'je_api_testka[ai]'
pip install 'je_api_testka[schema]'
pip install 'je_api_testka[security]'
pip install 'je_api_testka[otel]'
pip install 'je_api_testka[mcp]'
pip install 'je_api_testka[gui]'
```

---

## 開發

```bash
git clone https://github.com/Jeffrey-Automations/APITestka.git
cd APITestka
pip install -r dev_requirements.txt
pytest                     # 整套測試
```

CI 矩陣:Ubuntu / macOS / Windows × Python 3.11–3.14。

GUI widget 測試以 offscreen 模式執行(`QT_QPA_PLATFORM=offscreen`)。Linux 上 Qt 需要幾個系統函式庫
(`sudo apt-get install libegl1 libgl1 libx11-6 libxkbcommon0 libfontconfig1 libfreetype6`),本機沒裝時這些測試會略過。CI 會安裝它們並設定 `APITESTKA_REQUIRE_QT=1`,
讓 Qt 載入失敗變成錯誤而不是略過。

---

## 貢獻

請見 [CONTRIBUTING.md](../CONTRIBUTING.md)。每個 commit 必須附單元測試
(細節見 `CLAUDE.md` 的 *Testing Guidelines* 段)。

---

## 安全性

日誌(`~/.je_api_testka/logs/APITestka.log`,或 `APITESTKA_LOG_FILE` 指定的檔案)只記命令、方法、URL 與錯誤。
標頭值、內容、cookie 與變數值都不會寫入,URL 裡的密碼、token 與 API key 會遮蔽。儲存的報告則會包含送出與收到的內容。

漏洞請私下回報。政策、支援版本與操作者注意事項見 [SECURITY.md](../SECURITY.md)。

## 授權

MIT — 詳見 [licenses/APITestka_LICENSE](../licenses/APITestka_LICENSE)。

---

## 連結

- **首頁:** https://github.com/Jeffrey-Automations/APITestka
- **文件:** https://apitestka.readthedocs.io/en/latest/
- **PyPI:** https://pypi.org/project/je_api_testka/
- **MCP:** https://modelcontextprotocol.io/
