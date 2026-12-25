# APITestka

[![PyPI](https://img.shields.io/pypi/v/je_api_testka.svg)](https://pypi.org/project/je_api_testka/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Documentation](https://readthedocs.org/projects/apitestka/badge/?version=latest)](https://apitestka.readthedocs.io/en/latest/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](../licenses/APITestka_LICENSE)

[English](../README.md) | **繁體中文** | [简体中文](README_zh-CN.md)

APITestka 是自動化 API 測試的 Python 框架。你可以用 JSON 檔、Python 或視窗撰寫測試，再從命令列、pytest 或 CI 執行。

下面這個檔案會登入、保留 token、使用它，最後清理資料：

```json
{
  "api_testka": [
    ["AT_test_api_method", {
      "http_method": "post", "test_url": "{{base}}/login",
      "json": {"user": "ann", "password": "{{password}}"},
      "extract": {"token": "json.token"}
    }],
    ["AT_test_api_method", {
      "http_method": "post", "test_url": "{{base}}/orders",
      "headers": {"Authorization": "Bearer {{token}}"}, "json": {"item": 7},
      "result_check_dict": {"status_code": 201, "json.total": {"$gt": 0}},
      "extract": {"order": "json.id"}
    }]
  ],
  "teardown": [
    ["AT_test_api_method", {
      "http_method": "delete", "test_url": "{{base}}/orders/{{order}}",
      "headers": {"Authorization": "Bearer {{token}}"}
    }]
  ]
}
```

```bash
apitestka run orders.json --env staging.json --report html:orders
```

## 目錄

- [功能](#功能)
- [安裝](#安裝)
- [快速開始](#快速開始)
- [動作檔](#動作檔)
- [命令列](#命令列)
- [視窗](#視窗)
- [持續整合](#持續整合)
- [Claude 與其他 MCP 用戶端](#claude-與其他-mcp-用戶端)
- [安全](#安全)
- [文件](#文件)
- [開發](#開發)

## 功能

| 領域 | 內容 |
|---|---|
| **協定** | 使用 `requests` 或 `httpx`（同步、非同步、HTTP/2）的 [HTTP](https://apitestka.readthedocs.io/en/latest/Zh/doc/http/http_doc.html)，以及 [GraphQL、WebSocket、Server-Sent Events 與 gRPC](https://apitestka.readthedocs.io/en/latest/Zh/doc/protocols/protocols_doc.html) |
| **檢查** | 以 15 種運算子檢查[狀態碼、標頭、內容與時間](https://apitestka.readthedocs.io/en/latest/Zh/doc/assertion/assertion_doc.html)，另有 JSONPath、JSON Schema、快照與回應時間上限 |
| **測試資料** | [變數、環境、CSV 與 JSON 資料列](https://apitestka.readthedocs.io/en/latest/Zh/doc/data_layer/data_layer_doc.html)、從回應取值、假資料 |
| **執行** | [標籤、相依、平行執行](https://apitestka.readthedocs.io/en/latest/Zh/doc/runner/runner_doc.html)、重試、清理步驟，並能在送出任何請求之前檢查錯誤 |
| **報告** | [HTML、JSON、XML、JUnit、Allure、Markdown](https://apitestka.readthedocs.io/en/latest/Zh/doc/report/report_doc.html)、徽章、可偵測變慢的趨勢、OpenTelemetry |
| **不需要伺服器** | HTTP、WebSocket 與 gRPC 的[模擬伺服器](https://apitestka.readthedocs.io/en/latest/Zh/doc/mock_server/mock_server_doc.html)；[錄製的回應](https://apitestka.readthedocs.io/en/latest/Zh/doc/connection/connection_doc.html) |
| **匯入** | [OpenAPI、Postman、HAR 與 cURL](https://apitestka.readthedocs.io/en/latest/Zh/doc/importing/importing_doc.html) |
| **規格** | [把測試與 OpenAPI 比對](https://apitestka.readthedocs.io/en/latest/Zh/doc/spec_loop/spec_loop_doc.html)、[Pact 消費者契約](https://apitestka.readthedocs.io/en/latest/Zh/doc/contract/contract_doc.html) |
| **安全檢查** | [標頭、CORS、速率限制、SSRF、異常輸入](https://apitestka.readthedocs.io/en/latest/Zh/doc/security_advanced/security_advanced_doc.html)，以及 Basic、Bearer、JWT、OAuth 2.0 與 AWS 的輔助函式 |
| **周邊** | [Slack、Teams、Discord、GitHub、LoadDensity 負載測試](https://apitestka.readthedocs.io/en/latest/Zh/doc/integrations/integrations_doc.html)、選用的 [AI 後端](https://apitestka.readthedocs.io/en/latest/Zh/doc/ai/ai_doc.html) |

## 安裝

APITestka 需要 Python 3.11 以上，可在 Windows、macOS 與 Linux 執行。

```bash
pip install je_api_testka
```

部分功能需要 extra，例如 `pip install "je_api_testka[gui,schema]"`：

| Extra | 加入的功能 |
|---|---|
| `gui` | 桌面視窗（`PySide6==6.12.1`） |
| `websocket` | WebSocket 請求與 WebSocket 模擬 |
| `grpc` | gRPC 請求與 gRPC 模擬 |
| `schema` | JSON Schema 與 JSONPath 檢查 |
| `yaml` | 以 YAML 撰寫的 OpenAPI 文件 |
| `security` | JWT 與 AWS SigV4 輔助函式 |
| `otel` | OpenTelemetry 追蹤 |
| `mcp` | MCP server |
| `ai` | 產生測試與資料用的 Anthropic 後端 |

HTTP/2 需要 `pip install "httpx[http2]"`。

## 快速開始

### 從命令列

把以下內容存成 `smoke.json`：

```json
{
  "api_testka": [
    ["AT_test_api_method", {
      "http_method": "get",
      "test_url": "https://httpbin.org/get",
      "result_check_dict": {"status_code": 200, "json.url": {"$contains": "httpbin"}}
    }]
  ]
}
```

```bash
apitestka validate smoke.json                    # 不送出任何請求就找出錯誤
apitestka run smoke.json --report html:smoke     # 寫出 smoke.html
```

通過的執行不會印出任何內容，並以 0 結束。每個失敗都是 stderr 的一行，結束碼是 1。

### 從 Python

```python
from je_api_testka import generate_html_report, test_api_method_requests

result = test_api_method_requests(
    "get", "https://httpbin.org/get",
    result_check_dict={"status_code": 200},
)
if result is not None:                           # None：請求或檢查失敗
    print(result["response_data"]["json"])
generate_html_report("smoke")
```

### 使用 pytest

名稱為 `*.apitestka.json` 的檔案就是一個測試，外掛也為 Python 測試提供 fixture：

```python
from je_api_testka import test_api_method_requests


def test_health(apitestka_record):
    test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
    assert not apitestka_record.error_record_list
```

```bash
pytest tests/ --apitestka-env staging.json
```

[教學](https://apitestka.readthedocs.io/en/latest/Zh/doc/getting_started/getting_started_doc.html)會在你的電腦上，用模擬伺服器建立一整套測試。

## 動作檔

一個動作是一個命令加上它的選項。以下選項適用於每一種請求：

| 選項 | 說明 |
|---|---|
| `result_check_dict` | 必須成立的條件：`{"status_code": 200, "json.items[0].id": {"$gt": 0}}` |
| `extract` | 從回應取出的變數：`{"token": "json.token"}` |
| `retry` | 嘗試次數，或含有等待時間的設定；只計算最後一次 |
| `tags` | 供 `--tag` 使用的名稱 |
| `id`、`depends_on` | 順序：在這裡指定的動作之後執行 |
| `profiles` | `functional`、`load`、`synthetic` 之中哪些要執行這個動作；省略時全部執行 |
| `render_variables` | `false` 會原樣送出 `{{name}}` |

- `{{name}}` 的值來自 `--env`、`--var`、`extract` 或 `AT_set_variable`。變數未定義時該動作失敗，不會送出任何請求。
- 狀態碼 400 以上算失敗，除非有檢查預期它：`{"status_code": 404}`。
- `teardown` 最後執行，失敗之後也會執行。
- `AT_for_each_row` 會對 CSV 或 JSON 檔的每一列重複執行動作。

運算子有 `$eq`、`$ne`、`$gt`、`$gte`、`$lt`、`$lte`、`$in`、`$not_in`、`$contains`、`$not_contains`、`$regex`、`$length`、`$type`、
`$exists` 與 `$schema`。詳情見[動作檔](https://apitestka.readthedocs.io/en/latest/Zh/doc/executor/executor_doc.html)，個別命令見
[命令參考](https://apitestka.readthedocs.io/en/latest/Zh/doc/commands/commands_doc.html)。

`apitestka validate --schema -o apitestka.schema.json` 會寫出 schema，讓編輯器自動完成命令與選項。

## 命令列

| 指令 | 作用 |
|---|---|
| `apitestka run PATH` | 執行檔案或資料夾：`--env`、`--var`、`--tag`、`--parallel`、`--report`、`--cassette`、`--dns` |
| `apitestka validate PATH` | 不送出任何請求就找出錯誤 |
| `apitestka import SOURCE OUTPUT` | 把 OpenAPI、Postman、HAR 或 cURL 轉成動作檔 |
| `apitestka mock --config mock.json` | 啟動模擬伺服器 |
| `apitestka openapi`、`apitestka spec check` | 把請求描述成 OpenAPI，或與文件比對 |
| `apitestka contract` | 錄製、驗證與比對消費者契約 |
| `apitestka generate-tests` | 為 OpenAPI 文件的 operation 寫出動作 |
| `apitestka load`、`apitestka trend` | 負載測試，以及多次執行的回應時間 |
| `apitestka profile` | 把同一個檔案當成[功能測試、負載測試或監控](https://apitestka.readthedocs.io/en/latest/Zh/doc/integrations/integrations_doc.html)執行 |
| `apitestka create`、`apitestka scaffold` | 建立專案資料夾或動作檔 |
| `apitestka repl`、`apitestka summary` | 逐一嘗試動作；摘要一份報告 |
| `apitestka mcp`、`apitestka completion` | 啟動 MCP server；在 shell 自動完成指令 |

所有選項都在[命令列頁面](https://apitestka.readthedocs.io/en/latest/Zh/doc/cli/cli_doc.html)。

## 視窗

```bash
pip install "je_api_testka[gui]"
python -m je_api_testka.gui.main_window
```

![請求頁面，三項檢查中有一項失敗](https://raw.githubusercontent.com/Jeffrey-Automations/APITestka/dev/docs/source/images/gui_request.png)

送出請求、加入檢查，再按 **加入測試**：這個請求就成為動作，可以執行、儲存，也能在命令列使用。視窗也能匯入、模擬、比較與產生報告，
有淺色與深色主題，並支援 English、繁體中文、简体中文與日本語。見[使用說明](https://apitestka.readthedocs.io/en/latest/Zh/doc/gui/gui_doc.html)。

## 持續整合

```yaml
- run: pip install je_api_testka
- run: apitestka run tests/ --env envs/ci.json --parallel 4 --report junit:junit.xml
```

在設定檔裡，`{"$env": "API_TOKEN"}` 會從環境變數讀取值，所以版本庫裡不會有機密。
[CI 頁面](https://apitestka.readthedocs.io/en/latest/Zh/doc/ci/ci_doc.html)有完整範例。

## Claude 與其他 MCP 用戶端

```bash
pip install "je_api_testka[mcp]"
claude mcp add apitestka -- apitestka-mcp
```

十二個[工具](https://apitestka.readthedocs.io/en/latest/Zh/doc/mcp/mcp_doc.html)讓用戶端檢查與執行動作檔、匯入請求、讀取結果，並與 OpenAPI
文件和契約比對。

## 安全

- **報告**會依名稱遮罩密碼、token 與 cookie。使用其他名稱的機密仍會顯示。`--show-secrets` 可以關閉遮罩。
- **日誌**沒有標頭的值、內容或變數。
- **錄製檔**會原樣保存 URL 與內容，所以請用測試帳號錄製。
- **動作檔**只能載入執行者以 `--allow-package` 或 `APITESTKA_ALLOWED_PACKAGES` 允許的 Python 套件。
- **Socket server** 會執行任何連得上的人送來的動作。請設定 `APITESTKA_SOCKET_TOKEN`，並放在 `localhost` 或可信任的網路。

請依 [SECURITY.md](../SECURITY.md) 的說明私下回報弱點。

## 文件

| 我想要 | 頁面 |
|---|---|
| 一步一步學習 | [快速開始](https://apitestka.readthedocs.io/en/latest/Zh/doc/quick_start/quick_start_doc.html)、[教學](https://apitestka.readthedocs.io/en/latest/Zh/doc/getting_started/getting_started_doc.html) |
| 查詢用法 | [命令](https://apitestka.readthedocs.io/en/latest/Zh/doc/commands/commands_doc.html)、[命令列](https://apitestka.readthedocs.io/en/latest/Zh/doc/cli/cli_doc.html)、[設定](https://apitestka.readthedocs.io/en/latest/Zh/doc/configuration/configuration_doc.html)、[Python API](https://apitestka.readthedocs.io/en/latest/API/API_index.html) |
| 解決問題 | [疑難排解](https://apitestka.readthedocs.io/en/latest/Zh/doc/troubleshooting/troubleshooting_doc.html) |
| 了解程式碼 | [architecture.md](../architecture.md) |
| 查看變更 | [docs/updates](../docs/updates/README.md) |

## 開發

```bash
git clone https://github.com/Jeffrey-Automations/APITestka.git
cd APITestka
pip install -r dev_requirements.txt
pytest test/test_utils
```

CI 會在 Ubuntu、Windows 與 macOS 上以 Python 3.11 到 3.14 執行所有測試。視窗的測試在畫面外執行；沒有
[Qt 的系統函式庫](https://apitestka.readthedocs.io/en/latest/Zh/doc/installation/installation_doc.html)時會略過，除非設定了
`APITESTKA_REQUIRE_QT=1`。每項變更都要附上測試與兩種語言的文件，見 [CONTRIBUTING.md](../CONTRIBUTING.md)。

APITestka 以 [MIT 授權](../licenses/APITestka_LICENSE)提供。
