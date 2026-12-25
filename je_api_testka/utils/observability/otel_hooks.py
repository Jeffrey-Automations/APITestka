"""
OpenTelemetry hooks.

:func:`instrument_request` wraps one call in a span. :func:`enable_tracing` (``AT_enable_tracing``, or the
environment variable ``APITESTKA_OTEL``) does it for every request of the ``requests`` and ``httpx`` wrappers.

Where the spans go is OpenTelemetry's business: run under ``opentelemetry-instrument``, configure a tracer
provider in the host program, or name an exporter (``console`` or ``otlp``) and one is set up here.

If ``opentelemetry-api`` is not installed, :func:`instrument_request` becomes a no-op so importing this module
never adds a hard dependency.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterator, Optional

from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import scrub

OTEL_TRACER_NAME: str = "je_api_testka"
#: ``1`` traces with the provider in place; ``console`` or ``otlp`` also sets one up.
TRACING_VARIABLE: str = "APITESTKA_OTEL"
CONSOLE: str = "console"
OTLP: str = "otlp"
EXPORTERS = (CONSOLE, OTLP)
_OFF_VALUES = frozenset(("", "0", "false", "off", "no"))
_CLIENT_ERROR_STATUS: int = 400
_OTEL_NOT_INSTALLED: str = "OpenTelemetry is not installed; pip install 'je_api_testka[otel]'"


def _try_import_tracer():
    try:
        from opentelemetry import trace  # type: ignore
        return trace.get_tracer(OTEL_TRACER_NAME)
    except ImportError:
        return None


def is_otel_available() -> bool:
    return _try_import_tracer() is not None


@contextmanager
def instrument_request(
    method: str,
    url: str,
    attributes: Optional[dict] = None,
) -> Iterator[Any]:
    """Wrap a request in an OTel span if OpenTelemetry is installed; yields the span, or ``None`` without one."""
    tracer = _try_import_tracer()
    if tracer is None:
        apitestka_logger.debug("instrument_request: OpenTelemetry not installed; skipping span")
        yield None
        return
    shown_url = scrub(url)
    span_name = f"{method.upper()} {shown_url}"
    with tracer.start_as_current_span(span_name) as span:
        span.set_attribute("http.method", method.upper())
        span.set_attribute("http.url", shown_url)
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        yield span


class _Tracing:
    """Whether the wrappers trace; ``None`` until the environment variable has been read."""

    enabled: Optional[bool] = None


def _exporter(name: str) -> Any:
    try:
        if name == CONSOLE:
            from opentelemetry.sdk.trace.export import ConsoleSpanExporter
            return ConsoleSpanExporter()
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        return OTLPSpanExporter()
    except ImportError as error:
        needed = "opentelemetry-exporter-otlp-proto-http" if name == OTLP else "je_api_testka[otel]"
        raise APITesterException(f"the {name} span exporter needs pip install {needed}") from error


def _set_up_provider(exporter: str) -> None:
    """Send the spans to ``exporter``, unless a tracer provider is already in place."""
    if exporter not in EXPORTERS:
        raise APITesterException(f"the span exporter must be one of {EXPORTERS}, not {exporter!r}")
    destination = _exporter(exporter)
    from opentelemetry import trace
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    if isinstance(trace.get_tracer_provider(), TracerProvider):
        apitestka_logger.info("otel_hooks: a tracer provider is already set; its exporter stays")
        return
    provider = TracerProvider(resource=Resource.create({"service.name": OTEL_TRACER_NAME}))
    provider.add_span_processor(BatchSpanProcessor(destination))
    trace.set_tracer_provider(provider)


def enable_tracing(exporter: Optional[str] = None) -> None:
    """
    Wrap every following HTTP request in a span.

    :param exporter: ``console`` (stdout) or ``otlp`` sets up a tracer provider when there is none;
                     by default the provider in place gets the spans.
    :raises APITesterException: when OpenTelemetry or the exporter is not installed.
    """
    if not is_otel_available():
        raise APITesterException(_OTEL_NOT_INSTALLED)
    if exporter is not None:
        _set_up_provider(exporter)
    _Tracing.enabled = True


def disable_tracing() -> None:
    """Stop wrapping requests in spans."""
    _Tracing.enabled = False


def _tracing_enabled() -> bool:
    if _Tracing.enabled is None:
        value = os.environ.get(TRACING_VARIABLE, "").strip().lower()
        _Tracing.enabled = False
        if value not in _OFF_VALUES:
            enable_tracing(value if value in EXPORTERS else None)
    return _Tracing.enabled


@contextmanager
def trace_request(method: str, url: str) -> Iterator[Any]:
    """What the wrappers put around a request: :func:`instrument_request` when tracing is on."""
    if not _tracing_enabled():
        yield None
        return
    with instrument_request(method, url) as span:
        yield span


def note_status(span: Any, status_code: int) -> None:
    """Add the response status to a span from :func:`trace_request`; a 4xx or 5xx marks it as an error."""
    if span is None:
        return
    span.set_attribute("http.status_code", status_code)
    if status_code >= _CLIENT_ERROR_STATUS:
        from opentelemetry.trace import StatusCode
        span.set_status(StatusCode.ERROR)
