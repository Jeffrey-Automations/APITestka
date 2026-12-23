"""Tests for the OpenTelemetry hook."""
from __future__ import annotations

import pytest

from je_api_testka import execute_action
from je_api_testka import test_api_method_httpx as httpx_request
from je_api_testka import test_api_method_requests as requests_request
from je_api_testka.httpx_wrapper.async_httpx_method import delegate_async_httpx
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.observability import otel_hooks


@pytest.fixture(autouse=True)
def tracing_state():
    otel_hooks._Tracing.enabled = None
    yield
    otel_hooks._Tracing.enabled = None


def test_instrument_request_no_op_when_otel_missing(monkeypatch):
    monkeypatch.setattr(otel_hooks, "_try_import_tracer", lambda: None)
    with otel_hooks.instrument_request("GET", "https://example.invalid"):
        executed = True
    assert executed
    assert otel_hooks.is_otel_available() is False


def test_instrument_request_uses_tracer_when_available(monkeypatch):
    captured = {}

    class _Span:
        def set_attribute(self, key, value):
            captured[key] = value

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class _Tracer:
        def start_as_current_span(self, name):
            captured["span_name"] = name
            return _Span()

    monkeypatch.setattr(otel_hooks, "_try_import_tracer", lambda: _Tracer())
    with otel_hooks.instrument_request("post", "https://example.invalid/x", attributes={"k": "v"}):
        # the span attributes are recorded inside __enter__, so the body of
        # the with block deliberately performs no further work.
        assert "span_name" in captured
    assert captured["span_name"] == "POST https://example.invalid/x"
    assert captured["http.method"] == "POST"
    assert captured["k"] == "v"


@pytest.fixture
def spans(monkeypatch):
    """Record the spans of the wrappers through a tracer provider of this test alone."""
    pytest.importorskip("opentelemetry.sdk")
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(otel_hooks, "_try_import_tracer", lambda: provider.get_tracer("test"))
    return exporter.get_finished_spans


BACKENDS = pytest.mark.parametrize("send", [requests_request, httpx_request, delegate_async_httpx],
                                   ids=["requests", "httpx", "httpx_async"])


@BACKENDS
def test_every_request_gets_a_span(send, spans, mock_url):
    otel_hooks.enable_tracing()
    send("get", f"{mock_url}/get", params={"q": 1}, timeout=30)
    send("get", f"{mock_url}/status/500?token=private", timeout=30)
    good, bad = spans()
    assert good.name == f"GET {mock_url}/get"
    assert dict(good.attributes)["http.status_code"] == 200
    assert good.status.is_unset
    assert dict(bad.attributes)["http.status_code"] == 500
    assert not bad.status.is_ok
    assert not bad.status.is_unset
    assert "private" not in bad.name + str(dict(bad.attributes))


@BACKENDS
def test_a_request_that_gets_no_answer_is_an_error_span(send, spans):
    otel_hooks.enable_tracing()
    send("get", "http://127.0.0.1:1/", timeout=5)
    [span] = spans()
    assert not span.status.is_unset
    assert span.events[0].name == "exception"


@pytest.mark.parametrize("value, count", [("", 0), ("0", 0), ("off", 0), ("1", 1), ("true", 1)])
def test_the_environment_variable(value, count, spans, mock_url, monkeypatch):
    monkeypatch.setenv(otel_hooks.TRACING_VARIABLE, value)
    requests_request("get", f"{mock_url}/get", timeout=30)
    assert len(spans()) == count


def test_the_commands(spans, mock_url):
    get = ["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/get"}]
    execute_action([["AT_enable_tracing"], get, ["AT_disable_tracing"], [get[0], {**get[1], "timeout": 9}]])
    assert len(spans()) == 1


def test_enabling_without_opentelemetry_says_what_to_install(monkeypatch):
    monkeypatch.setattr(otel_hooks, "_try_import_tracer", lambda: None)
    with pytest.raises(APITesterException, match=r"je_api_testka\[otel\]"):
        otel_hooks.enable_tracing()


def test_an_unknown_exporter_is_refused(spans):
    with pytest.raises(APITesterException, match="must be one of"):
        otel_hooks.enable_tracing("file")


def test_a_missing_exporter_says_what_to_install(spans, monkeypatch):
    import builtins
    real = builtins.__import__

    def _import(name, *args, **kwargs):
        if name.startswith("opentelemetry.exporter"):
            raise ImportError(name)
        return real(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _import)
    with pytest.raises(APITesterException, match="opentelemetry-exporter-otlp-proto-http"):
        otel_hooks.enable_tracing("otlp")


def test_an_exporter_sets_up_a_provider_only_once(monkeypatch):
    trace = pytest.importorskip("opentelemetry.trace")
    sdk = pytest.importorskip("opentelemetry.sdk.trace")
    current = [trace.ProxyTracerProvider()]
    monkeypatch.setattr(trace, "get_tracer_provider", lambda: current[-1])
    monkeypatch.setattr(trace, "set_tracer_provider", current.append)
    otel_hooks.enable_tracing("console")
    otel_hooks.enable_tracing("console")
    assert len(current) == 2
    assert isinstance(current[1], sdk.TracerProvider)
    current[1].shutdown()
