# APITestka

[![PyPI](https://img.shields.io/pypi/v/je_api_testka.svg)](https://pypi.org/project/je_api_testka/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Documentation](https://readthedocs.org/projects/apitestka/badge/?version=latest)](https://apitestka.readthedocs.io/en/latest/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](../licenses/APITestka_LICENSE)

[English](../README.md) | [繁體中文](README_zh-TW.md) | **简体中文**

APITestka 是自动化 API 测试的 Python 框架。你可以用 JSON 文件、Python 或窗口编写测试，再从命令行、pytest 或 CI 运行。

下面这个文件会登录、保留 token、使用它，最后清理数据：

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

## 目录

- [功能](#功能)
- [安装](#安装)
- [快速开始](#快速开始)
- [动作文件](#动作文件)
- [命令行](#命令行)
- [窗口](#窗口)
- [持续集成](#持续集成)
- [Claude 与其他 MCP 客户端](#claude-与其他-mcp-客户端)
- [安全](#安全)
- [文档](#文档)
- [开发](#开发)

## 功能

| 领域 | 内容 |
|---|---|
| **协议** | 使用 `requests` 或 `httpx`（同步、异步、HTTP/2）的 [HTTP](https://apitestka.readthedocs.io/en/latest/Zh/doc/http/http_doc.html)，以及 [GraphQL、WebSocket、Server-Sent Events 与 gRPC](https://apitestka.readthedocs.io/en/latest/Zh/doc/protocols/protocols_doc.html) |
| **检查** | 以 15 种运算符检查[状态码、标头、内容与时间](https://apitestka.readthedocs.io/en/latest/Zh/doc/assertion/assertion_doc.html)，另有 JSONPath、JSON Schema、快照与响应时间上限 |
| **测试数据** | [变量、环境、CSV 与 JSON 数据行](https://apitestka.readthedocs.io/en/latest/Zh/doc/data_layer/data_layer_doc.html)、从响应中取值、假数据 |
| **运行** | [标签、依赖、并行运行](https://apitestka.readthedocs.io/en/latest/Zh/doc/runner/runner_doc.html)、重试、清理步骤，并能在发送任何请求之前检查错误 |
| **报告** | [HTML、JSON、XML、JUnit、Allure、Markdown](https://apitestka.readthedocs.io/en/latest/Zh/doc/report/report_doc.html)、徽章、可检测变慢的趋势、OpenTelemetry |
| **不需要服务器** | HTTP、WebSocket 与 gRPC 的[模拟服务器](https://apitestka.readthedocs.io/en/latest/Zh/doc/mock_server/mock_server_doc.html)；[录制的响应](https://apitestka.readthedocs.io/en/latest/Zh/doc/connection/connection_doc.html) |
| **导入** | [OpenAPI、Postman、HAR 与 cURL](https://apitestka.readthedocs.io/en/latest/Zh/doc/importing/importing_doc.html) |
| **规格** | [把测试与 OpenAPI 比对](https://apitestka.readthedocs.io/en/latest/Zh/doc/spec_loop/spec_loop_doc.html)、[Pact 消费者契约](https://apitestka.readthedocs.io/en/latest/Zh/doc/contract/contract_doc.html) |
| **安全检查** | [标头、CORS、速率限制、SSRF、异常输入](https://apitestka.readthedocs.io/en/latest/Zh/doc/security_advanced/security_advanced_doc.html)，以及 Basic、Bearer、JWT、OAuth 2.0 与 AWS 的辅助函数 |
| **周边** | [Slack、Teams、Discord、GitHub、LoadDensity 负载测试](https://apitestka.readthedocs.io/en/latest/Zh/doc/integrations/integrations_doc.html)、可选的 [AI 后端](https://apitestka.readthedocs.io/en/latest/Zh/doc/ai/ai_doc.html) |

## 安装

APITestka 需要 Python 3.11 以上，可在 Windows、macOS 与 Linux 运行。

```bash
pip install je_api_testka
```

部分功能需要 extra，例如 `pip install "je_api_testka[gui,schema]"`：

| Extra | 加入的功能 |
|---|---|
| `gui` | 桌面窗口（`PySide6==6.12.1`） |
| `websocket` | WebSocket 请求与 WebSocket 模拟 |
| `grpc` | gRPC 请求与 gRPC 模拟 |
| `schema` | JSON Schema 与 JSONPath 检查 |
| `yaml` | 以 YAML 编写的 OpenAPI 文档 |
| `security` | JWT 与 AWS SigV4 辅助函数 |
| `otel` | OpenTelemetry 跟踪 |
| `mcp` | MCP server |
| `ai` | 生成测试与数据用的 Anthropic 后端 |

HTTP/2 需要 `pip install "httpx[http2]"`。

## 快速开始

### 从命令行

把以下内容保存为 `smoke.json`：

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
apitestka validate smoke.json                    # 不发送任何请求就找出错误
apitestka run smoke.json --report html:smoke     # 写出 smoke.html
```

通过的运行不会输出任何内容，并以 0 退出。每个失败都是 stderr 的一行，退出码是 1。

### 从 Python

```python
from je_api_testka import generate_html_report, test_api_method_requests

result = test_api_method_requests(
    "get", "https://httpbin.org/get",
    result_check_dict={"status_code": 200},
)
if result is not None:                           # None：请求或检查失败
    print(result["response_data"]["json"])
generate_html_report("smoke")
```

### 使用 pytest

名称为 `*.apitestka.json` 的文件就是一个测试，插件也为 Python 测试提供 fixture：

```python
from je_api_testka import test_api_method_requests


def test_health(apitestka_record):
    test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
    assert not apitestka_record.error_record_list
```

```bash
pytest tests/ --apitestka-env staging.json
```

[教学](https://apitestka.readthedocs.io/en/latest/Zh/doc/getting_started/getting_started_doc.html)会在你的电脑上，用模拟服务器创建一整套测试。

## 动作文件

一个动作是一个命令加上它的选项。以下选项适用于每一种请求：

| 选项 | 说明 |
|---|---|
| `result_check_dict` | 必须成立的条件：`{"status_code": 200, "json.items[0].id": {"$gt": 0}}` |
| `extract` | 从响应取出的变量：`{"token": "json.token"}` |
| `retry` | 尝试次数，或含有等待时间的设置；只计算最后一次 |
| `tags` | 供 `--tag` 使用的名称 |
| `id`、`depends_on` | 顺序：在这里指定的动作之后运行 |
| `profiles` | `functional`、`load`、`synthetic` 之中哪些要运行这个动作；省略时全部运行 |
| `render_variables` | `false` 会原样发送 `{{name}}` |

- `{{name}}` 的值来自 `--env`、`--var`、`extract` 或 `AT_set_variable`。变量未定义时该动作失败，不会发送任何请求。
- 状态码 400 以上算失败，除非有检查预期它：`{"status_code": 404}`。
- `teardown` 最后运行，失败之后也会运行。
- `AT_for_each_row` 会对 CSV 或 JSON 文件的每一行重复运行动作。

运算符有 `$eq`、`$ne`、`$gt`、`$gte`、`$lt`、`$lte`、`$in`、`$not_in`、`$contains`、`$not_contains`、`$regex`、`$length`、`$type`、
`$exists` 与 `$schema`。详情见[动作文件](https://apitestka.readthedocs.io/en/latest/Zh/doc/executor/executor_doc.html)，单个命令见
[命令参考](https://apitestka.readthedocs.io/en/latest/Zh/doc/commands/commands_doc.html)。

`apitestka validate --schema -o apitestka.schema.json` 会写出 schema，让编辑器自动补全命令与选项。

## 命令行

| 命令 | 作用 |
|---|---|
| `apitestka run PATH` | 运行文件或文件夹：`--env`、`--var`、`--tag`、`--parallel`、`--report`、`--cassette`、`--dns` |
| `apitestka validate PATH` | 不发送任何请求就找出错误 |
| `apitestka import SOURCE OUTPUT` | 把 OpenAPI、Postman、HAR 或 cURL 转成动作文件 |
| `apitestka mock --config mock.json` | 启动模拟服务器 |
| `apitestka openapi`、`apitestka spec check` | 把请求描述成 OpenAPI，或与文档比对 |
| `apitestka contract` | 录制、验证与比对消费者契约 |
| `apitestka generate-tests` | 为 OpenAPI 文档的 operation 写出动作 |
| `apitestka load`、`apitestka trend` | 负载测试，以及多次运行的响应时间 |
| `apitestka profile` | 把同一个文件当成[功能测试、负载测试或监控](https://apitestka.readthedocs.io/en/latest/Zh/doc/integrations/integrations_doc.html)运行 |
| `apitestka create`、`apitestka scaffold` | 创建项目文件夹或动作文件 |
| `apitestka repl`、`apitestka summary` | 逐一尝试动作；汇总一份报告 |
| `apitestka mcp`、`apitestka completion` | 启动 MCP server；在 shell 自动补全命令 |

所有选项都在[命令行页面](https://apitestka.readthedocs.io/en/latest/Zh/doc/cli/cli_doc.html)。

## 窗口

```bash
pip install "je_api_testka[gui]"
python -m je_api_testka.gui.main_window
```

![请求页面，三项检查中有一项失败](https://raw.githubusercontent.com/Jeffrey-Automations/APITestka/dev/docs/source/images/gui_request.png)

发送请求、加入检查，再按 **加入测试**：这个请求就成为动作，可以运行、保存，也能在命令行使用。窗口也能导入、模拟、比较与生成报告，
有浅色与深色主题，并支持 English、繁體中文、简体中文与日本語。见[使用说明](https://apitestka.readthedocs.io/en/latest/Zh/doc/gui/gui_doc.html)。

## 持续集成

```yaml
- run: pip install je_api_testka
- run: apitestka run tests/ --env envs/ci.json --parallel 4 --report junit:junit.xml
```

在配置文件里，`{"$env": "API_TOKEN"}` 会从环境变量读取值，所以代码仓库里不会有机密。
[CI 页面](https://apitestka.readthedocs.io/en/latest/Zh/doc/ci/ci_doc.html)有完整示例。

## Claude 与其他 MCP 客户端

```bash
pip install "je_api_testka[mcp]"
claude mcp add apitestka -- apitestka-mcp
```

十二个[工具](https://apitestka.readthedocs.io/en/latest/Zh/doc/mcp/mcp_doc.html)让客户端检查与运行动作文件、导入请求、读取结果，并与 OpenAPI
文档和契约比对。

## 安全

- **报告**会依名称遮盖密码、token 与 cookie。使用其他名称的机密仍会显示。`--show-secrets` 可以关闭遮盖。
- **日志**没有标头的值、内容或变量。
- **录制文件**会原样保存 URL 与内容，所以请用测试账号录制。
- **动作文件**只能加载运行它的人以 `--allow-package` 或 `APITESTKA_ALLOWED_PACKAGES` 允许的 Python 包。
- **Socket server** 会运行任何连得上的人送来的动作。请设置 `APITESTKA_SOCKET_TOKEN`，并放在 `localhost` 或可信任的网络。

请依 [SECURITY.md](../SECURITY.md) 的说明私下回报弱点。

## 文档

| 我想要 | 页面 |
|---|---|
| 一步一步学习 | [快速开始](https://apitestka.readthedocs.io/en/latest/Zh/doc/quick_start/quick_start_doc.html)、[教学](https://apitestka.readthedocs.io/en/latest/Zh/doc/getting_started/getting_started_doc.html) |
| 查找用法 | [命令](https://apitestka.readthedocs.io/en/latest/Zh/doc/commands/commands_doc.html)、[命令行](https://apitestka.readthedocs.io/en/latest/Zh/doc/cli/cli_doc.html)、[设置](https://apitestka.readthedocs.io/en/latest/Zh/doc/configuration/configuration_doc.html)、[Python API](https://apitestka.readthedocs.io/en/latest/API/API_index.html) |
| 解决问题 | [故障排除](https://apitestka.readthedocs.io/en/latest/Zh/doc/troubleshooting/troubleshooting_doc.html) |
| 了解代码 | [architecture.md](../architecture.md) |
| 查看变更 | [docs/updates](../docs/updates/README.md) |

## 开发

```bash
git clone https://github.com/Jeffrey-Automations/APITestka.git
cd APITestka
pip install -r dev_requirements.txt
pytest test/test_utils
```

CI 会在 Ubuntu、Windows 与 macOS 上以 Python 3.11 到 3.14 运行所有测试。窗口的测试在画面外运行；没有
[Qt 的系统函数库](https://apitestka.readthedocs.io/en/latest/Zh/doc/installation/installation_doc.html)时会略过，除非设置了
`APITESTKA_REQUIRE_QT=1`。每项变更都要附上测试与两种语言的文档，见 [CONTRIBUTING.md](../CONTRIBUTING.md)。

APITestka 以 [MIT 授权](../licenses/APITestka_LICENSE)提供。
