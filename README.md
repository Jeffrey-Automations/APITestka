# APITestka

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](licenses/APITestka_LICENSE)
[![PyPI](https://img.shields.io/pypi/v/je_api_testka.svg)](https://pypi.org/project/je_api_testka/)
[![Documentation Status](https://readthedocs.org/projects/apitestka/badge/?version=latest)](https://apitestka.readthedocs.io/en/latest/?badge=latest)

**APITestka** is a lightweight, cross-platform Python framework for automated API testing.
It started as an HTTP/HTTPS / SOAP-XML / JSON request runner with reporting and a JSON-driven
executor, and now ships with a much wider toolkit — variable chaining, OpenAPI / Postman /
HAR / cURL importers, a record-replay proxy, security probes, parallel runners, an MCP
server for Claude, and more.

> **Translations / Other Languages:**
> [繁體中文](README/README_zh-TW.md) | [简体中文](README/README_zh-CN.md)

---

## Table of Contents

- [Highlights](#highlights)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Core Concepts](#core-concepts)
  - [Shared Request Records](#shared-request-records)
- [Feature Map](#feature-map)
  - [HTTP / Protocol Backends](#http--protocol-backends)
  - [Data Layer](#data-layer)
  - [Action files: variables, chaining, retries and data rows](#action-files-variables-chaining-retries-and-data-rows)
  - [Assertions, Diffs and SLAs](#assertions-diffs-and-slas)
  - [Connection Layer](#connection-layer)
  - [Mock Server](#mock-server)
  - [Runner](#runner)
  - [Reports and Observability](#reports-and-observability)
  - [Integrations](#integrations)
  - [CLI / Developer Experience](#cli--developer-experience)
  - [pytest Plugin](#pytest-plugin)
  - [Security Probes](#security-probes)
  - [OpenAPI Inference](#openapi-inference)
  - [Test-as-Spec Loop](#test-as-spec-loop)
  - [Contract Testing](#contract-testing)
  - [GUI](#gui)
  - [Pluggable AI Backend](#pluggable-ai-backend)
- [MCP Server for Claude](#mcp-server-for-claude)
- [Project Structure](#project-structure)
- [Optional Extras](#optional-extras)
- [Development](#development)
- [Contributing](#contributing)
- [Security](#security)
- [License](#license)
- [Links](#links)

---

## Highlights

| Area | What you get |
|---|---|
| **Backends** | `requests` (sync, sessions), `httpx` (sync + async, HTTP/2), WebSocket, SSE, GraphQL, gRPC |
| **Data layer** | Variable store, `{{var}}` templating, CSV/JSON data-driven loops, env profiles, fake data |
| **Assertions** | Field assertions, JSON Schema, JSONPath, snapshot, structural diffs, OpenAPI contract drift, response-time SLAs |
| **Connection** | mTLS, proxies, DNS override, VCR-style cassette record/replay |
| **Mock server** | Static, dynamic, stateful, fault injection, OpenAPI-driven, Jinja templating, webhook receiver, record-replay proxy, WebSocket and gRPC endpoints |
| **Runner** | Sequential & parallel execution, tag filters, dependency-aware ordering, retry policies |
| **Reports** | HTML / JSON / XML / **JUnit / Allure / Markdown** / shields.io badge / SQLite trend store / run diff / per-endpoint latency trends with anomaly detection |
| **Integrations** | Slack / Teams / Discord webhook, GitHub PR comment, cURL & HAR importers, OpenAPI / Postman importer, LoadDensity load-test bridge |
| **CLI / DX** | Subcommand CLI, REPL, terminal summary, shell completion, scaffold |
| **Security** | Auth helpers (Basic / Bearer / JWT / OAuth2 / AWS SigV4), header / CORS / rate-limit / SSRF probes, pip-audit wrapper, fuzz inputs |
| **Spec inference** | Test record → OpenAPI, JSON Schema inference, OpenAPI changelog, test-as-spec loop (drift, coverage, generated tests for gaps) |
| **Contract testing** | Pact v2 consumer contracts from test runs, provider verification, bidirectional check against OpenAPI |
| **AI** | Pluggable backend with deterministic fallback for test generation, fake data, failure classification; Anthropic reference backend |
| **MCP** | First-class Claude Code / MCP server exposing the framework as tools |
| **GUI** | Optional PySide6 GUI: sidebar pages for every feature, request builder with history and environments, light and dark themes, English / 繁中 / 简中 / 日本語, Swagger UI embed |
| **Cross-platform** | Windows, macOS, Linux. Python 3.11–3.14 |

---

## Requirements

- Python 3.11 or newer. CI tests 3.11, 3.12, 3.13 and 3.14 on Ubuntu, macOS and Windows.
- Installed with the package: `requests`, `Flask`, `httpx`, `defusedxml` and
  [ActionCore](https://github.com/Jeffrey-Automations/ActionCore) (`je_action_core`), which provides the
  action executor.
- Everything else is optional and comes with an extra (below).

---

## Installation

```bash
pip install je_api_testka
```

Optional extras (install with `pip install 'je_api_testka[<extra>]'`):

| Extra | Adds |
|---|---|
| `gui` | PySide6 GUI (pins `PySide6==6.12.1`) |
| `websocket` | `websockets` for the WebSocket wrapper and the WebSocket mock |
| `grpc` | `grpcio` and `protobuf` for the gRPC client and the gRPC stub server |
| `ai` | `anthropic` for `AnthropicAIBackend` |
| `schema` | `jsonschema` and `jsonpath-ng` for advanced assertions |
| `security` | `pyjwt` and `botocore` for JWT / AWS SigV4 helpers |
| `otel` | `opentelemetry-api` / `opentelemetry-sdk` for tracing hooks |
| `mcp` | `mcp` Python SDK for the MCP server |

---

## Quick Start

```python
from je_api_testka import test_api_method_requests, generate_html_report

test_api_method_requests(
    "get", "https://httpbin.org/get",
    result_check_dict={"status_code": 200},
)
generate_html_report("smoke")
```

JSON-driven equivalent (`smoke.json`):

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

## Core Concepts

- **Backends** — every HTTP call goes through `requests_wrapper`, `httpx_wrapper`,
  `websocket_wrapper`, `sse_wrapper`, `graphql_wrapper`, or `grpc_wrapper`. They share a record format.
- **`test_record_instance`** — a thread-safe singleton that captures every request /
  response. Reports, diffs, badges, and the trend store all read from it.
- **Executor** — a command map (`AT_*` keys) over Python callables. JSON action lists
  drive it. New features register themselves here so `apitestka run` can use them
  without writing Python.
- **Package gate** — `AT_add_package_to_executor` imports a Python package and registers its
  members as commands, so an action file or socket client that can name `os` or `subprocess` could
  run anything. The gate is closed: only packages the person running it allows can load (submodules
  included). Allow them with `executor.allow_packages("name", …)` in Python,
  `apitestka run --allow-package name`, or `APITESTKA_ALLOWED_PACKAGES=name,other` for every other
  way to start. None of these is an action command, so an action file cannot open its own gate;
  `executor.set_allow_arbitrary_packages(True)` lets every package through.
- **VariableStore** — thread-safe key/value store. `{{var}}` placeholders in the request, auth and
  assertion actions of an action file are filled from it, and `extract` fills it from a response. From
  Python, call `render_template(...)`.
- **Optional dependencies** — heavyweight features (WebSockets, JSON Schema, JWT, MCP)
  live behind extras and raise a friendly error if you call them without installing.

### Shared Request Records

Invalid methods, URLs and options remain legacy configuration failures and produce no canonical executed-request record. Response evidence is retained before metadata conversion; wrapped TLS causes retain the TLS failure kind.

Canonical end times use the start timestamp plus monotonic elapsed time, so wall clock corrections cannot reverse the interval. Runner/configuration failures are distinct from connection and other transport errors.

This needs an ActionCore release that ships `je_action_core.request_context`; without it, importing
`RunContext` raises a `RuntimeError`. With it, HTTP wrappers can also capture RequestRecord v1 in an explicit run scope. Native responses and legacy reports keep their existing formats. HTTP and assertion failures retain the actual status; transport failures use null for unknown measurements. Successful calls with `record_request_info=False` are excluded; failures remain recorded. Bodies and headers are omitted by default. `from_legacy_record(..., capture_payload=True)` enables payload import and masks sensitive headers. Each context has independent records; `clean_record()` only clears the legacy singleton.

```python
from je_api_testka import test_api_method_requests
from je_api_testka.utils.test_record.run_context import RunContext, use_run_context

run = RunContext(source="apitestka", phase="functional", engine="requests")
with use_run_context(run):
    test_api_method_requests("get", "http://localhost:8091/get")
records_json = run.to_json()
```

---

## Feature Map

### HTTP / Protocol Backends

| Backend | Function |
|---|---|
| `requests` | `test_api_method_requests` (sync, sessions) |
| `httpx` sync | `test_api_method_httpx` |
| `httpx` async | `test_api_method_httpx_async` (HTTP/2 via `http2=True`) |
| WebSocket | `test_api_method_websocket`, `test_api_method_websocket_async` (extra: `websocket`) |
| SSE | `iter_sse_events`, `test_api_method_sse` |
| GraphQL | `test_api_method_graphql`, `test_api_method_graphql_async` |
| gRPC | `test_api_method_grpc` (extra: `grpc`) |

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

With a descriptor set, messages are JSON objects converted to and from protobuf; without one they are sent as JSON or
text, as `GrpcStubServer` answers. Other options are `stream`, `tls`, `ca_file`, `client_cert` and `client_key`. Any
status but `OK` fails the call unless `status_code` names it. Unary and server-streaming methods are supported; in an
action file the command is `AT_test_api_method_grpc`.

### Data Layer

```python
from je_api_testka.data import (
    variable_store, render_template, load_env_profile,
    fake_uuid, iter_csv_rows,
)
from je_api_testka.data.variable_store import extract_and_store

load_env_profile("envs/dev.json")           # populates variable_store
extract_and_store({"data": {"id": 7}}, "data.id", "user_id")
render_template("/users/{{user_id}}")        # -> "/users/7"

for row in iter_csv_rows("data/users.csv"):
    variable_store.set("email", row["email"])
    test_api_method_requests("post", "https://x.invalid/login", json=row)
```

Executor commands: `AT_set_variable`, `AT_get_variable`, `AT_clear_variables`,
`AT_extract_and_store`, `AT_render_template`, `AT_fake_uuid`, `AT_fake_email`,
`AT_fake_word`, `AT_load_env_profile`.

A profile value written as `{"$env": "API_TOKEN"}` is read from that environment variable, so a profile can be
committed without its secrets.

### Action files: variables, chaining, retries and data rows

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

| Option on an action | Meaning |
|---|---|
| `{{name}}` | Filled from the variable store in request, auth, assertion and webhook commands. `{{user.id}}` and `{{items[0]}}` reach into a variable. A string that is only one placeholder keeps the variable's type. |
| `extract` | Variables to set from the response, by the same paths as `result_check_dict`. `result` is the whole return value of a command that is not a request. |
| `retry` | A number of attempts, or `max_attempts`, `initial_delay_seconds`, `backoff_factor`, `max_delay_seconds` and `jitter`. Only the last attempt is counted. |
| `render_variables` | `false` sends placeholders as they are; `true` fills them for a command of your own. |
| `id`, `depends_on`, `tags` | Order and selection. |
| `profiles` | The execution profiles the action belongs to, all by default (see Integrations). |

An undefined variable fails the action: nothing is sent, the failure is in the reports, and the run ends with status 1.
When a request or its `extract` fails, the variables it was to set are removed, so no later action uses an old value.
Mock and template commands keep their placeholders.

`AT_for_each_row` runs its actions once per row of a CSV, TSV or JSON file (`data_file`) or of an inline `rows` list,
with the columns as variables.

### Assertions, Diffs and SLAs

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
assert_sla(sla={"max_ms": 2000})   # the run recorded so far; JSON: ["AT_assert_sla", {"sla": {...}}]
```

**`result_check_dict`.** A key is a recorded field (`status_code`, `text`, `request_time_sec`…), a dotted path
below one (`json.data.items[0].id`, `headers.Content-Type`, `cookies.session`) or a JSONPath over the JSON body
(`$.items[*].id`, `schema` extra). A value is compared for equality, or is an object of operators that must all
hold: `$eq`, `$ne`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$not_in`, `$contains`, `$not_contains`, `$regex`,
`$length`, `$type`, `$exists` and `$schema` (JSON Schema, `schema` extra).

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

**Expected errors.** A 4xx or 5xx response is a failure unless `result_check_dict` expects its `status_code`;
`{"status_code": 404, "json.error.code": "not_found"}` tests an error response like any other.

### Connection Layer

```python
from je_api_testka.connection import (
    ConnectionOptions, apply_to_requests_kwargs,
    dns_override, Cassette, replay_or_record,
)

options = ConnectionOptions(cert=("c.crt", "c.key"),
                            proxies={"https": "http://proxy:8080"})

with dns_override({"api.example.invalid": "127.0.0.1"}):
    test_api_method_requests("get", "https://api.example.invalid/health")

cassette = Cassette("tape.json")  # offline replay-or-record
```

**For a whole run.** Both can be switched on without wrapping requests in Python:

```json
["AT_use_cassette", {"file_path": "tape.json", "mode": "auto"}],
["AT_set_dns_override", {"mapping": {"api.example.invalid": "127.0.0.1"}}]
```

```bash
apitestka run tests/ --cassette tape.json --cassette-mode replay --dns api.example.invalid=127.0.0.1
```

`auto` answers what the cassette held at the start and records the rest, `replay` never uses the network and
`record` sends everything again. Every `requests`, `httpx` and GraphQL request goes through it; WebSocket, SSE and gRPC do
not. A request is recognised by method, URL and body, so a cassette holds one response for each, the
last one: a retry or a poll that is recorded goes out every time, and a replay gets its final answer at once. Request headers are not stored and cookie values are masked, but URLs and bodies are
stored as they are, so record with test accounts. `AT_stop_cassette` and `AT_clear_dns_override` switch them off.

`cert`, `proxies` (one URL or a scheme-to-URL mapping) and `verify` work the same on the `requests` and both
`httpx` backends, from `ConnectionOptions` or as plain keyword arguments of a request.

### Mock Server

The bundled `FlaskMockServer` now supports several layered features:

| Feature | API |
|---|---|
| Static routes | `flask_mock_server_instance.add_router({...})` |
| Dynamic routes | `server.add_dynamic_route(...)` + `DynamicRouter` rules |
| Stateful store | `server.state` (`StatefulStore`) |
| Fault injection | `server.fault_injector.configure(latency_seconds=..., failure_probability=...)` |
| OpenAPI driven | `server.load_openapi(spec)` |
| Templated | `server.add_template_route("/x", {"msg": "{{name}}"})` |
| Webhook receive | `server.add_webhook("/hook")` then read `server.webhook_receiver.all()` |
| Record-replay | `server.add_proxy("https://upstream", "tape.json")` |

```bash
apitestka mock --host 0.0.0.0 --port 9000
apitestka mock --config mock.json       # HTTP routes plus WebSocket and gRPC endpoints
```

**WebSocket and gRPC endpoints.** `WebSocketMockServer` (`websocket` extra) serves scripted
routes: a greeting on connect, a reply map for known messages, and a fallback for the rest
(`{{message}}` echoes, `null` stays silent). `GrpcStubServer` (`grpc` extra) serves methods by
full path without compiled stubs: fixed unary responses, server streams, or a status-code
error. Payloads are raw bytes, so serialized protobuf works with generated clients; `str` is
sent as UTF-8 and other JSON values as compact JSON. Both keep what they received for
assertions, and an unknown WebSocket path is refused with HTTP 404.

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

A `--config` file describes all three kinds; every section is optional:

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

JSON actions reach the same mocks with `AT_mock_start_websocket_server` / `AT_mock_start_grpc_server`
(`routes` / `methods` in the config form above), `AT_mock_websocket_received` /
`AT_mock_grpc_received`, and `AT_mock_stop_websocket_server` / `AT_mock_stop_grpc_server`.

### Runner

```python
from je_api_testka.runner import (
    run_actions_parallel, filter_actions_by_tag, order_actions,
)

actions = order_actions(filter_actions_by_tag(actions, {"smoke"}))
results = run_actions_parallel(actions, max_workers=8)
```

### Reports and Observability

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
generate_allure_report("allure-results")    # `allure generate` consumable
generate_markdown_report("report.md")       # Slack / GitHub-friendly
generate_badge("badge.json")                # shields.io endpoint
record_current_run("trend.sqlite")          # historical trend
```

**Response-time trends and anomalies.** `record_endpoint_latencies` stores each run's per-endpoint
latency (count, mean, p50, p95, max) in the trend database. An endpoint is the method plus the path
template: the OpenAPI template when one is given, otherwise the path with identifiers generalized
(`/items/42` → `/items/{id}`). `detect_latency_anomalies` compares every endpoint of the latest run with
the median and MAD of its previous runs (20 by default, at least 5). It flags a slowdown of at least 20 %
and 5 ms whose robust z-score is above 3.5; all of these are settings. `generate_trend_report` writes an
HTML table with a sparkline per endpoint. JSON actions: `AT_record_endpoint_latencies`,
`AT_detect_latency_anomalies`, `AT_assert_no_latency_anomalies`, `AT_generate_trend_report`.

```python
from je_api_testka.utils.generate_report.latency_trends import (
    record_endpoint_latencies, detect_latency_anomalies, assert_no_latency_anomalies,
)
from je_api_testka.utils.generate_report.trend_report import generate_trend_report

record_endpoint_latencies("trend.sqlite", run_label="build-128")   # after each run
assert_no_latency_anomalies("trend.sqlite", {"metric": "p95_ms", "threshold": 3.5})
generate_trend_report("trends.html", "trend.sqlite")
```

```bash
apitestka trend record --report run_success.json --label build-128 --openapi openapi.json
apitestka trend check            # exit 1 on an anomaly
apitestka trend report -o trends.html
```

OpenTelemetry hook (no-op when `opentelemetry-api` is absent):

```python
from je_api_testka.utils.observability import instrument_request

with instrument_request("GET", "https://x.invalid"):
    test_api_method_requests("get", "https://x.invalid")
```

Set `APITESTKA_OTEL=1` (or run `AT_enable_tracing`) to put every HTTP request in a span with its method, URL and
status. The spans go to the tracer provider in place, for example under `opentelemetry-instrument apitestka run`;
`APITESTKA_OTEL=console` or `otlp` sets up that exporter when there is none.

### Integrations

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

Each importer returns `["AT_test_api_method", {...}]` actions that `execute_action` runs
as they are. Runner metadata (`id`, `depends_on`, `tags`, `profiles`) may stay in the kwargs; the
executor strips it before the call.

**Load testing with LoadDensity.** The same requests can run as a load test on
[LoadDensity](https://github.com/Jeffrey-Automations/LoadDensity) (Locust). `AT_test_api_method` and
`AT_test_api_method_httpx` actions, or recorded traffic from saved reports, become LoadDensity HTTP tasks:
URL, method, `params`, `headers`, `cookies`, `json`, `data`, `timeout`, `allow_redirects` and `verify` carry
over, and `result_check_dict["status_code"]` becomes a status assertion. Other actions, and relative URLs,
are left out and listed. `load run` starts LoadDensity in its own process
(`python -m je_load_density --execute_file`) and judges the run from its summary: no requests, a
failure rate above `--max-failure-rate` or a p95 above `--max-p95-ms` exits with 1.

```bash
pip install je_load_density            # in this interpreter, or point --python at another one
apitestka load convert --actions smoke.json -o load.json --users 20 --time 30
apitestka load run --actions smoke.json --users 20 --spawn-rate 5 --time 30 \
    --max-failure-rate 0.01 --max-p95-ms 500
apitestka load run --report run_success.json --time 60 --python /opt/ld/bin/python
```

JSON actions: `AT_write_load_test` writes the LoadDensity file; `AT_run_load_test` runs it and fails the
action when a threshold is broken.

```json
["AT_run_load_test", {"action_file": "smoke.json", "profile": {"user_count": 20, "test_time": 30},
                      "thresholds": {"max_failure_rate": 0.01, "max_p95_ms": 500}}]
```

**One script, three kinds of run.** An action file with `execution_profiles` runs as a functional test, as a
load test or as a monitor. The requests and their checks are written once:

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
apitestka profile check smoke.json --var base=http://localhost:8000       # sends nothing
apitestka profile functional smoke.json --var base=http://localhost:8000
apitestka profile load smoke.json --env envs/dev.json --python /opt/ld/bin/python
apitestka profile synthetic smoke.json --env envs/prod.json               # until interrupted
```

- **functional** runs the steps once. Any failed step or request fails the run. Option: `workers`.
- **load** converts the steps and runs them on LoadDensity, judged by `sla` (`max_failure_rate`, `max_p95_ms`,
  `min_requests`). The other options are those of `apitestka load run`: `engine` (`locust` or `asyncio`), `user`,
  `user_count`, `spawn_rate`, `test_time` and `mode`.
- **synthetic** repeats the functional check with WebRunner's monitor (`pip install je_web_runner`); it never puts
  load on the target. Each check prints a JSON line, and so does each change of state: red after
  `failure_threshold` failures in a row, green after `recovery_threshold` passes.

A step runs under every profile unless `profiles` names the ones it belongs to. Before anything is sent the
script is checked, and every problem is listed with its step (exit status 2). Under load, each part of a step
needs a LoadDensity counterpart; nothing is left out silently:

- Checks: a literal or `$eq` on `status_code`, `json` paths and `headers.<name>`, and `$contains` / `$not_contains` on `text`.
- `extract` reads the same places, and each virtual user has its own values. They are text under load, so one
  cannot stand alone in a `json` body or in a check, where its type matters.
- `retry`, uploads and commands other than requests, `AT_set_variable` and `AT_load_env_profile` have none.
- On the Locust engine, a step with another check or an `extract` also needs a `status_code` check.

`extract` under load needs a LoadDensity release later than 0.0.86. From Python: `je_api_testka.profiles`
(`prepare_run`, `run_functional`, `run_load`, `monitor`).

**Socket server.** `start_apitestka_socket_server()` runs the actions of anyone who can connect to it. Set
`APITESTKA_SOCKET_TOKEN` (or pass `secret=`) and every request must start with the line `AUTH <secret>`. The
connection is not encrypted, so keep the server on `localhost` or a trusted network.

### CLI / Developer Experience

```bash
apitestka run actions.json              # or directory
apitestka run tests/ --env envs/dev.json --var user=ann           # variables from a profile, then one by one
apitestka run tests/ --tag smoke --parallel 8                     # a selection, and what it depends on
apitestka run tests/ --report junit:junit.xml --report html:run   # html, json, xml, junit, markdown or allure
apitestka run tests/ --allow-package my_helpers                   # see Package gate under Core Concepts
apitestka create my_project
apitestka mock --port 9000
apitestka import openapi.json out.json --base-url '{{base}}'    # example parameters and body, expected status
apitestka repl                          # JSON action REPL
apitestka summary                       # ANSI-coloured summary
apitestka scaffold https://api/x out.json
apitestka completion bash               # source >> ~/.bashrc
apitestka mcp                           # MCP server over stdio
apitestka openapi --report run_success.json -o openapi.json   # infer a spec from a saved run
apitestka openapi --run actions.json    # run first, print the inferred spec
apitestka contract verify pacts/web-shop.json --base-url http://localhost:8000   # see Contract Testing
apitestka generate-tests openapi.json -o actions.json [--ai anthropic]         # see Pluggable AI Backend
apitestka load run --actions smoke.json --users 20 --time 30                    # see Integrations
apitestka profile synthetic smoke.json                                          # functional, load or synthetic
apitestka trend check                                                           # see Reports and Observability
apitestka spec check openapi.json --run tests/ --min-coverage 0.8               # see Test-as-Spec Loop
```

`python -m je_api_testka -e/-d/--execute_str` and `apitestka run` exit with status 1 when an action raised or a request was recorded as failed; the remaining actions still run first. `apitestka run` also lists each failure on stderr, and exits with 2 when the path, a profile or the tag leaves nothing to run. With `--parallel`, a request waits for what it `depends_on` and for the `extract` that sets a variable it uses; commands other than requests run alone, in their place. Under [TestPioneer](https://github.com/Jeffrey-Automations/TestPioneer), which sets `TEST_PIONEER_ARTIFACT_DIR`, a report asked for under a relative name (HTML, JSON, XML, JUnit, Markdown, Allure, badge) is written below that directory, so the workflow needs no `artifacts:` entry for it.

### pytest Plugin

Installing the package registers a pytest plugin (entry point `pytest11` → `je_api_testka.pytest_plugin.plugin`)
that collects action files and adds three fixtures.

**Action files as tests.** Every file whose name ends in `.apitestka.json` is one test. It fails with one line per
failed action or request, and leaves no records or variables behind for the next test:

```bash
pytest tests/ --apitestka-env envs/dev.json     # runs tests/login.apitestka.json as the test "login"
```

`--apitestka-env` can be repeated; `apitestka_env` in the pytest ini file lists profiles to load every time.

| Fixture | What it gives the test |
|---|---|
| `apitestka_record` | The global `test_record_instance`, cleared after the test |
| `apitestka_clean_record` | Clears the global record before and after the test |
| `apitestka_mock_server` | A fresh `FlaskMockServer` on `127.0.0.1` in a background thread; it takes its port from `unused_tcp_port_factory`, so it needs `pytest-asyncio` |

```python
from je_api_testka import test_api_method_requests


def test_health(apitestka_record):
    test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
    assert not apitestka_record.error_record_list
```

### Security Probes

```python
from je_api_testka.security import (
    basic_auth_header, bearer_token_header, build_jwt, aws_sigv4_headers,
    scan_security_headers, cors_preflight, probe_rate_limit, probe_ssrf,
    fuzz_string_inputs, run_pip_audit,
)

scan_security_headers(response_headers)              # HSTS, CSP, nosniff…
cors_preflight("https://api/x", origin="https://app")
probe_rate_limit("https://api/x", burst=20)
probe_ssrf("https://api/fetch", parameter="url")
run_pip_audit()                                      # delegates to pip-audit
```

`fetch_oauth2_token(token_url, client_id, client_secret)` gets an OAuth 2.0 token (`client_credentials` unless
`grant` names another one). In an action file, keep it with `extract` and use it in the next request:

```json
["AT_fetch_oauth2_token", {"token_url": "{{auth}}/token", "client_id": "app", "client_secret": "{{secret}}",
                           "extract": {"token": "result.access_token"}}],
["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/me", "headers": {"Authorization": "Bearer {{token}}"}}]
```

The token and the client secret are not logged, recorded or written to a cassette.

### OpenAPI Inference

```python
from je_api_testka.spec import (
    infer_schema, records_to_openapi, build_openapi, export_openapi, load_report_records, openapi_changelog,
)

records_to_openapi(title="Recovered", version="0.1.0")   # from the in-memory test record
build_openapi(["run_success.json"])                  # record plus saved JSON reports
export_openapi("openapi.json", ["run_success.json"]) # same, written as UTF-8 JSON
openapi_changelog(prev_spec, current_spec)           # markdown diff
```

Records with the same method and path merge into one operation: every status code seen gets
a response entry, query parameter names become `in: query` parameters, and JSON or text
bodies become response and request-body schemas. A saved report is the
`<name>_success.json` file from `generate_json_report`; the `AT_export_openapi` command and
`apitestka openapi` read it too.

### Test-as-Spec Loop

`apitestka spec check` keeps the committed OpenAPI document and the tests in step. It runs the tests (or
reads saved reports) and then does three things:

- **Drift**: every recorded request is checked against the document the way a contract interaction is
  (operation, query parameters, request body, declared status, response schema). A request to an operation
  the document does not declare is reported as undocumented.
- **Coverage**: lists the documented operations no test exercised; `--min-coverage` fails the run below a share.
- **Closing the gap**: `--missing-actions` writes actions for the untested operations (the AI backend when
  one is set, otherwise deterministic requests built from the document's examples). `--inferred-spec` writes
  the document the tests describe, with paths grouped under the committed templates (`/items/7` →
  `/items/{id}`).

The command exits with 1 on an undocumented operation, a drift problem or low coverage. JSON action:
`AT_check_spec_against_tests` (fails the action with the report).

```bash
apitestka spec check openapi.json --run tests/ --min-coverage 0.8 \
    --missing-actions tests/generated.json --inferred-spec build/openapi.inferred.json
```

```python
from je_api_testka.spec.spec_loop import check_records_against_spec, missing_test_actions, infer_spec_from_tests

report = check_records_against_spec(records, committed_spec)   # records: success records of the run
report.coverage, report.uncovered, report.undocumented, report.problems
actions = missing_test_actions(committed_spec, report)
```

### Contract Testing

Pact-style, bidirectional consumer contracts (`je_api_testka.contract`). The consumer's test run
becomes a contract in the Pact v2 file format, so it can go to a Pact Broker or Pactflow as it is. Every
response body gets a `type` matching rule by default: the provider must return the same structure
and value types, not the same values. The contract is then checked from two sides:

- **Provider verification** replays each interaction against a running provider: equal status,
  the contract's headers present (`Content-Type` by media type), and the body satisfying the
  matching rules (`type`, `regex`, `min`; objects may carry extra keys). Provider states
  (`providerState`) are set up through a Python callable or a setup URL that receives
  `{"consumer": ..., "state": ...}`.
- **Bidirectional check** compares the contract with the provider's OpenAPI document without
  running the provider: the operation exists (path templates match), query parameters are declared
  and required ones sent, the request body fits its schema, the status is declared (exact, `2XX` or
  `default`), and the response body fits its schema (`$ref`, `allOf` / `anyOf` / `oneOf`, `nullable`).
  The provider keeps its OpenAPI document honest from its own test run, e.g. with `apitestka openapi`.

```python
from je_api_testka.contract import write_contract, verify_contract, check_contract_against_openapi

# consumer: its test run (current record plus saved reports) becomes the contract
write_contract("pacts/web-shop.json", consumer="web", provider="shop", report_paths=["run_success.json"])
# provider: replay the contract against a running provider
verify_contract("pacts/web-shop.json", base_url="http://localhost:8000")
# bidirectional: check the contract against the provider's OpenAPI document, no provider needed
check_contract_against_openapi("pacts/web-shop.json", "openapi.json")
```

```bash
apitestka contract record --report run_success.json --consumer web --provider shop -o pacts/web-shop.json
apitestka contract verify pacts/web-shop.json --base-url http://localhost:8000
apitestka contract compare pacts/web-shop.json openapi.json
```

`verify` and `compare` print a report (`--json` for JSON) and exit with 1 when the contract does not
hold. JSON actions: `AT_write_contract`, `AT_verify_contract`, `AT_check_contract_against_openapi`
(the last two fail the action with the report).

Provider verification accepts only absolute URL paths below the selected base URL. Traversal segments (including percent-encoded forms), authorities, embedded queries and fragments are rejected before sending; use the separate query field.

### GUI

```bash
pip install 'je_api_testka[gui]'
python -m je_api_testka.gui.main_window
```

A sidebar leads to one page per feature, with a console underneath:

- **Request**: method, URL, backend and environment in one bar. Params, headers, body, auth and options
  sit next to the response (status, time, size, pretty-printed body, headers), with the request history
  on the left. `{{name}}` placeholders take the active environment's values, and **Copy as action**
  turns the request into executor JSON.
- **Environments**: named variable sets; activate, import and export them.
- **Executor**: run typed action JSON, a file or a folder.
- **Records & Reports**: the test record as a table with details and failures, and HTML, JSON, XML,
  JUnit, Markdown and Allure reports.
- **Mock Servers**, **Contracts**, **OpenAPI** (inference, the test-as-spec check, test generation with
  an AI backend), **Load Test** (LoadDensity), **Trends** (latency anomalies and the HTML report) and
  **Tools** (JSON, XML, project scaffolding).

The window has light and dark themes (plain Qt style sheets; **Theme** follows the system by default) and
four languages: English, 繁體中文, 简体中文 and 日本語. Switching the language keeps the request history,
the environments and a running mock server. `je_api_testka.gui.main_widget.APITestkaWidget` is
the embeddable widget, and PyBreeze embeds it. The logic behind the pages (`request_model`,
`history_panel`, `env_manager_model`) has no Qt dependency.

### Pluggable AI Backend

Three helpers can ask a language model: `generate_tests_from_openapi` (actions for every
operation), `generate_fake_payload` (a value for a JSON Schema) and `classify_failures` (labels for the
errors its rules cannot place). The default backend (`NoOpAIBackend`) never calls a network, and every
helper then uses its deterministic fallback, as it also does when a reply is empty or unusable
(generated actions must be a JSON list of `["AT_...", {...}]`).

`AnthropicAIBackend` (`ai` extra) is the reference implementation on the Anthropic API. It takes
credentials from the environment the `anthropic` SDK reads (`ANTHROPIC_API_KEY`, or an `ant auth login`
profile) and never stores a key. The default model is `claude-opus-5-5`, with effort `medium` sent
explicitly. Server-side refusal fallbacks are on (`fallbacks="default"`); pass `fallbacks=None` to
turn them off. A refusal, a truncated reply, a rate limit, a server error or a network failure gives
the deterministic fallback, and a rejected request (bad key, unknown model) raises `APIAIBackendException`.

```python
from je_api_testka.ai import AnthropicAIBackend, set_ai_backend, generate_tests_from_openapi

set_ai_backend(AnthropicAIBackend())                   # claude-opus-5-5, effort "medium"
set_ai_backend(AnthropicAIBackend(model="claude-sonnet-5-5", effort="low", timeout=60))
actions = generate_tests_from_openapi(my_openapi_spec)
```

Select a backend with `set_ai_backend(...)`, `select_ai_backend("anthropic", model=..., effort=...)`,
the `AT_select_ai_backend` action, or the environment: without a selection, the first use reads
`APITESTKA_AI_BACKEND` (`noop` or `anthropic`), `APITESTKA_AI_MODEL` and `APITESTKA_AI_EFFORT`.

```bash
pip install 'je_api_testka[ai]'
export ANTHROPIC_API_KEY=...                            # or an `ant auth login` profile
apitestka generate-tests openapi.json -o actions.json --ai anthropic --effort high
APITESTKA_AI_BACKEND=anthropic apitestka mcp            # any entry point, no code changes
```

Any other provider plugs in the same way: subclass `AIBackend` and implement `complete(prompt, *, context)`.

---

## MCP Server for Claude

APITestka ships an [MCP](https://modelcontextprotocol.io/) server so Claude (and any other
MCP-compatible client) can drive the framework. Eleven tools are exposed:

| Tool | Purpose |
|---|---|
| `apitestka_run_action` | Execute an action list |
| `apitestka_test_api` | One-shot HTTP request via `requests` backend |
| `apitestka_curl_to_action` | cURL → action JSON |
| `apitestka_har_import` | HAR file → action list |
| `apitestka_render_markdown` | Markdown report from current records |
| `apitestka_records_to_openapi` | Reconstruct an OpenAPI document from the record or saved reports (`report_paths`) |
| `apitestka_check_spec` | Check the records against an OpenAPI document: drift, undocumented requests, coverage |
| `apitestka_verify_contract` | Replay a consumer contract against a running provider |
| `apitestka_compare_contract` | Compare a consumer contract with an OpenAPI document, without running the provider |
| `apitestka_clear_records` | Wipe the test record |
| `apitestka_get_records` | Return successes / failures |

Install and run:

```bash
pip install 'je_api_testka[mcp]'
apitestka-mcp        # or: apitestka mcp / python -m je_api_testka.mcp_server
```

Claude Code project config (`.mcp.json` in the project root), or `claude mcp add apitestka -- apitestka-mcp`:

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

## Project Structure

```
je_api_testka/
├── __init__.py              # Public API exports
├── __main__.py              # Legacy CLI entry point
├── ai/                      # Pluggable AI backend + helpers
├── cli/                     # apitestka CLI subcommands + REPL + completions
├── connection/              # ConnectionOptions, DNS override, Cassette
├── contract/                # Pact-style consumer contracts, provider verification, OpenAPI check
├── data/                    # VariableStore, templates, faker, env profiles
├── diff/                    # Response diff / contract drift / SLA
├── graphql_wrapper/         # GraphQL helper
├── grpc_wrapper/            # gRPC client
├── gui/                     # Optional PySide6 GUI + headless models
├── httpx_wrapper/           # httpx sync + async wrapper
├── integrations/            # Notifications, PR comments, importers
├── mcp_server/              # Claude / MCP server
├── pytest_plugin/           # pytest fixtures, action files as tests
├── requests_wrapper/        # requests wrapper
├── runner/                  # Parallel runner, tag filter, dependency runner
├── security/                # Auth helpers, fuzz, header / CORS / SSRF / rate-limit / CVE
├── spec/                    # OpenAPI inference / changelog
├── sse_wrapper/             # Server-Sent Events helper
├── utils/                   # Executor, mock server, generators, etc.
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

## Development

```bash
git clone https://github.com/Jeffrey-Automations/APITestka.git
cd APITestka
pip install -r dev_requirements.txt
pytest                     # full suite
```

CI runs the suite against Python 3.11 – 3.14 on Ubuntu, macOS, and Windows.

The GUI widget tests run offscreen (`QT_QPA_PLATFORM=offscreen`). On Linux, Qt needs a few system
libraries (`sudo apt-get install libegl1 libgl1 libx11-6 libxkbcommon0 libfontconfig1 libfreetype6`); without them those tests are skipped locally. CI installs them and sets
`APITESTKA_REQUIRE_QT=1`, which turns a failed Qt import into an error.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Every commit must ship with unit tests
(see `CLAUDE.md` → *Testing Guidelines*).

---

## Security

The log (`~/.je_api_testka/logs/APITestka.log`, or `APITESTKA_LOG_FILE`) names commands, methods, URLs and
errors. Header values, bodies, cookies and variable values are never written to it, and passwords, tokens and
API keys inside a URL are masked. Saved reports do contain what was sent and received.

Report vulnerabilities privately. The policy, supported versions, and operator notes are in [SECURITY.md](SECURITY.md).

## License

MIT — see [licenses/APITestka_LICENSE](licenses/APITestka_LICENSE).

---

## Links

- **Homepage:** https://github.com/Jeffrey-Automations/APITestka
- **Documentation:** https://apitestka.readthedocs.io/en/latest/
- **PyPI:** https://pypi.org/project/je_api_testka/
- **MCP:** https://modelcontextprotocol.io/
