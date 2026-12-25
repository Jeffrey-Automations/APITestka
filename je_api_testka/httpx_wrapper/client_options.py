"""
Split the keyword options of an httpx request between the client and the call.

TLS, proxy and protocol options belong to the httpx client, the rest to the request.
``cert`` (a path, or a ``(certificate, key)`` pair) and ``proxies`` (one URL, or a
mapping from scheme to URL as ``requests`` takes it) work here too, although httpx
itself has no such arguments: the certificate goes into the TLS context and each
proxy becomes a transport.
"""
from __future__ import annotations

import ssl
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

import httpx

from je_api_testka.connection.connection_options import with_auth_pair

#: Options an httpx client takes and a request does not.
CLIENT_ONLY_OPTIONS = ("http1", "http2", "proxy", "mounts", "limits", "trust_env", "transport", "max_redirects",
                       "event_hooks", "base_url", "default_encoding", "cookies")
_SCHEME_END: str = "://"

Verify = bool | str | ssl.SSLContext
Cert = str | Tuple[str, str] | list


def tls_context(verify: Verify, cert: Optional[Cert] = None) -> bool | ssl.SSLContext:
    """Return what httpx takes as ``verify``: a flag, or a context holding the CA bundle and client certificate."""
    if isinstance(verify, bool) and cert is None:
        return verify
    if isinstance(verify, ssl.SSLContext):
        context = verify
    elif isinstance(verify, str):
        location = "capath" if Path(verify).is_dir() else "cafile"
        context = ssl.create_default_context(**{location: verify})
    else:
        context = httpx.create_ssl_context(verify=verify)
    if cert is not None:
        chain = (cert,) if isinstance(cert, str) else tuple(cert)
        context.load_cert_chain(*chain)
    return context


def _mount_pattern(scheme: str) -> str:
    return scheme if _SCHEME_END in scheme else f"{scheme}{_SCHEME_END}"


def proxy_mounts(proxies: str | Mapping[str, Optional[str]], transport_class: type,
                 **transport_options: Any) -> Dict[str, Any]:
    """Return httpx ``mounts`` that send each scheme through its proxy (``None``: no proxy)."""
    by_scheme = {"all": proxies} if isinstance(proxies, str) else proxies
    return {_mount_pattern(scheme): transport_class(proxy=url, **transport_options)
            for scheme, url in by_scheme.items()}


def split_options(options: Mapping[str, Any], verify: Verify, transport_class: type) -> Tuple[dict, dict]:
    """
    Return ``(client options, request options)`` for ``options``.

    :param transport_class: ``httpx.HTTPTransport`` or ``httpx.AsyncHTTPTransport``, for the proxies.
    """
    remaining = with_auth_pair(options)
    context = tls_context(verify, remaining.pop("cert", None))
    client = {name: remaining.pop(name) for name in CLIENT_ONLY_OPTIONS if name in remaining}
    client["verify"] = context
    proxies = remaining.pop("proxies", None)
    if proxies:
        mounts = proxy_mounts(proxies, transport_class, verify=context, http2=bool(client.get("http2")))
        client["mounts"] = {**mounts, **(client.get("mounts") or {})}
    return client, remaining
