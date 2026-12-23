# APITestka

[![PyPI](https://img.shields.io/pypi/v/je_api_testka.svg)](https://pypi.org/project/je_api_testka/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Documentation](https://readthedocs.org/projects/apitestka/badge/?version=latest)](https://apitestka.readthedocs.io/en/latest/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](licenses/APITestka_LICENSE)

**English** | [繁體中文](README/README_zh-TW.md) | [简体中文](README/README_zh-CN.md)

APITestka is a Python framework for automated API tests. Write a test as a JSON file, in Python or in a window, and run it from
the command line, pytest or CI.

This file signs in, keeps the token, uses it, and cleans up afterwards:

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

## Contents

- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Action files](#action-files)
- [Command line](#command-line)
- [The window](#the-window)
- [Continuous integration](#continuous-integration)
- [Claude and other MCP clients](#claude-and-other-mcp-clients)
- [Security](#security)
- [Documentation](#documentation)
- [Development](#development)

## Features

| Area | What you get |
|---|---|
| **Protocols** | [HTTP](https://apitestka.readthedocs.io/en/latest/Eng/doc/http/http_doc.html) with `requests` or `httpx` (sync, async, HTTP/2), [GraphQL, WebSocket, Server-Sent Events and gRPC](https://apitestka.readthedocs.io/en/latest/Eng/doc/protocols/protocols_doc.html) |
| **Checks** | [Status, headers, body and time](https://apitestka.readthedocs.io/en/latest/Eng/doc/assertion/assertion_doc.html) with 15 operators, JSONPath, JSON Schema, snapshots, response time limits |
| **Test data** | [Variables, environments, CSV and JSON rows](https://apitestka.readthedocs.io/en/latest/Eng/doc/data_layer/data_layer_doc.html), values taken from answers, fake data |
| **Runs** | [Tags, dependencies, parallel runs](https://apitestka.readthedocs.io/en/latest/Eng/doc/runner/runner_doc.html), retries, teardown, a check for mistakes before anything is sent |
| **Reports** | [HTML, JSON, XML, JUnit, Allure, Markdown](https://apitestka.readthedocs.io/en/latest/Eng/doc/report/report_doc.html), a badge, trends with slowdown detection, OpenTelemetry |
| **Without the server** | [Mock server](https://apitestka.readthedocs.io/en/latest/Eng/doc/mock_server/mock_server_doc.html) for HTTP, WebSocket and gRPC; [recorded answers](https://apitestka.readthedocs.io/en/latest/Eng/doc/connection/connection_doc.html) |
| **Import** | [OpenAPI, Postman, HAR and cURL](https://apitestka.readthedocs.io/en/latest/Eng/doc/importing/importing_doc.html) |
| **Specifications** | [Tests compared with OpenAPI](https://apitestka.readthedocs.io/en/latest/Eng/doc/spec_loop/spec_loop_doc.html), [Pact consumer contracts](https://apitestka.readthedocs.io/en/latest/Eng/doc/contract/contract_doc.html) |
| **Security checks** | [Headers, CORS, rate limits, SSRF, odd input](https://apitestka.readthedocs.io/en/latest/Eng/doc/security_advanced/security_advanced_doc.html), helpers for Basic, Bearer, JWT, OAuth 2.0 and AWS |
| **Around it** | [Slack, Teams, Discord, GitHub, LoadDensity load tests](https://apitestka.readthedocs.io/en/latest/Eng/doc/integrations/integrations_doc.html), an optional [AI backend](https://apitestka.readthedocs.io/en/latest/Eng/doc/ai/ai_doc.html) |

## Installation

APITestka needs Python 3.11 or later and runs on Windows, macOS and Linux.

```bash
pip install je_api_testka
```

Some features need an extra, for example `pip install "je_api_testka[gui,schema]"`:

| Extra | What it adds |
|---|---|
| `gui` | The desktop window (`PySide6==6.12.1`) |
| `websocket` | WebSocket requests and the WebSocket mock |
| `grpc` | gRPC requests and the gRPC mock |
| `schema` | JSON Schema and JSONPath checks |
| `yaml` | OpenAPI documents written in YAML |
| `security` | JWT and AWS SigV4 helpers |
| `otel` | OpenTelemetry tracing |
| `mcp` | The MCP server |
| `ai` | The Anthropic backend for generated tests and data |

HTTP/2 needs `pip install "httpx[http2]"`.

## Quick start

### From the command line

Save this as `smoke.json`:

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
apitestka validate smoke.json                    # find mistakes without sending anything
apitestka run smoke.json --report html:smoke     # writes smoke.html
```

A run that passes prints nothing and exits with 0. Every failure is a line on stderr, and the status is 1.

### From Python

```python
from je_api_testka import generate_html_report, test_api_method_requests

result = test_api_method_requests(
    "get", "https://httpbin.org/get",
    result_check_dict={"status_code": 200},
)
if result is not None:                           # None: the request or a check failed
    print(result["response_data"]["json"])
generate_html_report("smoke")
```

### With pytest

A file named `*.apitestka.json` is a test, and the plugin adds fixtures for tests in Python:

```python
from je_api_testka import test_api_method_requests


def test_health(apitestka_record):
    test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
    assert not apitestka_record.error_record_list
```

```bash
pytest tests/ --apitestka-env staging.json
```

The [tutorial](https://apitestka.readthedocs.io/en/latest/Eng/doc/getting_started/getting_started_doc.html) builds a whole suite against a
mock server on your machine.

## Action files

An action is a command and its options. These options work on every request:

| Option | Meaning |
|---|---|
| `result_check_dict` | What must hold: `{"status_code": 200, "json.items[0].id": {"$gt": 0}}` |
| `extract` | Variables to take from the answer: `{"token": "json.token"}` |
| `retry` | Attempts, or a table with delays; only the last attempt counts |
| `tags` | Names for `--tag` |
| `id`, `depends_on` | Order: run after the actions named here |
| `profiles` | Which of `functional`, `load` and `synthetic` run the action; all when left out |
| `render_variables` | `false` sends `{{name}}` as it is |

- `{{name}}` is filled from `--env`, `--var`, `extract` or `AT_set_variable`. An undefined variable fails the action, and nothing
  is sent.
- A status of 400 or more is a failure, unless a check expects it: `{"status_code": 404}`.
- `teardown` runs last, also after a failure.
- `AT_for_each_row` repeats actions for every row of a CSV or JSON file.

The operators are `$eq`, `$ne`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$not_in`, `$contains`, `$not_contains`, `$regex`, `$length`,
`$type`, `$exists` and `$schema`. Read more in
[Action files](https://apitestka.readthedocs.io/en/latest/Eng/doc/executor/executor_doc.html), or look up a command in the
[command reference](https://apitestka.readthedocs.io/en/latest/Eng/doc/commands/commands_doc.html).

`apitestka validate --schema -o apitestka.schema.json` writes a schema with which your editor completes commands and options.

## Command line

| Command | What it does |
|---|---|
| `apitestka run PATH` | Run a file or a folder: `--env`, `--var`, `--tag`, `--parallel`, `--report`, `--cassette`, `--dns` |
| `apitestka validate PATH` | Find mistakes without sending anything |
| `apitestka import SOURCE OUTPUT` | Turn OpenAPI, Postman, HAR or cURL into an action file |
| `apitestka mock --config mock.json` | Start a mock server |
| `apitestka openapi`, `apitestka spec check` | Describe requests as OpenAPI, or compare them with a document |
| `apitestka contract` | Record, verify and compare consumer contracts |
| `apitestka generate-tests` | Write actions for the operations of an OpenAPI document |
| `apitestka load`, `apitestka trend` | Load tests, and response times over many runs |
| `apitestka profile` | Run one file as [functional test, load test or monitor](https://apitestka.readthedocs.io/en/latest/Eng/doc/integrations/integrations_doc.html) |
| `apitestka create`, `apitestka scaffold` | Start a project folder or an action file |
| `apitestka repl`, `apitestka summary` | Try actions one by one; sum up a report |
| `apitestka mcp`, `apitestka completion` | Start the MCP server; complete commands in your shell |

Every option is on the
[command line page](https://apitestka.readthedocs.io/en/latest/Eng/doc/cli/cli_doc.html).

## The window

```bash
pip install "je_api_testka[gui]"
python -m je_api_testka.gui.main_window
```

![The request page with three checks, one of which failed](https://raw.githubusercontent.com/Jeffrey-Automations/APITestka/dev/docs/source/images/gui_request.png)

Send a request, add checks, and press **Add to test**: the request becomes an action that you can run, save and use on the command
line. The window also imports, mocks, compares and reports. It has a light and a dark theme and speaks English, 繁體中文,
简体中文 and 日本語. See the [guide](https://apitestka.readthedocs.io/en/latest/Eng/doc/gui/gui_doc.html).

## Continuous integration

```yaml
- run: pip install je_api_testka
- run: apitestka run tests/ --env envs/ci.json --parallel 4 --report junit:junit.xml
```

In a profile, `{"$env": "API_TOKEN"}` reads a value from the environment, so no secret is in the repository. The
[CI page](https://apitestka.readthedocs.io/en/latest/Eng/doc/ci/ci_doc.html) has complete examples.

## Claude and other MCP clients

```bash
pip install "je_api_testka[mcp]"
claude mcp add apitestka -- apitestka-mcp
```

Twelve [tools](https://apitestka.readthedocs.io/en/latest/Eng/doc/mcp/mcp_doc.html) let the client check and run action files, import
requests, read the results, and compare them with OpenAPI documents and contracts.

## Security

- **Reports** mask passwords, tokens and cookies by name. A secret under another name stays visible. `--show-secrets` turns
  the masking off.
- **The log** has no header values, bodies or variables.
- **Recordings** hold URLs and bodies as they are, so record with test accounts.
- **Action files** can load only Python packages that the person running them allows with `--allow-package` or
  `APITESTKA_ALLOWED_PACKAGES`.
- **The socket server** runs the actions of anyone who can connect. Set `APITESTKA_SOCKET_TOKEN`, and keep it on `localhost` or a
  trusted network.

Report a weakness in private, as described in [SECURITY.md](SECURITY.md).

## Documentation

| I want to | Page |
|---|---|
| Learn it step by step | [Quick start](https://apitestka.readthedocs.io/en/latest/Eng/doc/quick_start/quick_start_doc.html), [Tutorial](https://apitestka.readthedocs.io/en/latest/Eng/doc/getting_started/getting_started_doc.html) |
| Look something up | [Commands](https://apitestka.readthedocs.io/en/latest/Eng/doc/commands/commands_doc.html), [Command line](https://apitestka.readthedocs.io/en/latest/Eng/doc/cli/cli_doc.html), [Configuration](https://apitestka.readthedocs.io/en/latest/Eng/doc/configuration/configuration_doc.html), [Python API](https://apitestka.readthedocs.io/en/latest/API/API_index.html) |
| Solve a problem | [Troubleshooting](https://apitestka.readthedocs.io/en/latest/Eng/doc/troubleshooting/troubleshooting_doc.html) |
| Understand the code | [architecture.md](architecture.md) |
| See what changed | [docs/updates](docs/updates/README.md) |

## Development

```bash
git clone https://github.com/Jeffrey-Automations/APITestka.git
cd APITestka
pip install -r dev_requirements.txt
pytest test/test_utils
```

CI runs all tests with Python 3.11 to 3.14 on Ubuntu, Windows and macOS. Tests of the window run offscreen; without the
[system libraries of Qt](https://apitestka.readthedocs.io/en/latest/Eng/doc/installation/installation_doc.html) they are skipped, unless
`APITESTKA_REQUIRE_QT=1` is set. A change comes with tests and with the documentation in both languages, see
[CONTRIBUTING.md](CONTRIBUTING.md).

APITestka is available under the [MIT License](licenses/APITestka_LICENSE).
