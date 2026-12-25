"""
Override ``socket.getaddrinfo`` to map specific hostnames to specific IPs. Useful for testing staging
endpoints against prod IPs without editing /etc/hosts.

:func:`dns_override` does it for a ``with`` block. :func:`set_dns_override` and :func:`clear_dns_override`
switch it on and off for the whole process (``AT_set_dns_override``, ``AT_clear_dns_override`` and
``apitestka run --dns``). The certificate and the ``Host`` header still go by the original name.
"""
from __future__ import annotations

import socket
from contextlib import contextmanager
from threading import RLock
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional

from je_api_testka.utils.exception.exceptions import APITesterException


class _Resolver:
    """The mappings in force, newest last, and the function they were put in front of."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._layers: List[Dict[str, str]] = []
        self._original: Optional[Callable[..., Any]] = None

    def _lookup(self, host: Any) -> Any:
        if not isinstance(host, (str, bytes)):
            return host
        # anyio, below the async httpx client, passes the encoded name.
        name = (host.decode("ascii", "replace") if isinstance(host, bytes) else host).lower()
        return next((layer[name] for layer in reversed(self._layers) if name in layer), host)

    def _getaddrinfo(self, host: Any, port: Any, *args: Any, **kwargs: Any) -> Any:
        original = self._original or socket.getaddrinfo
        return original(self._lookup(host), port, *args, **kwargs)

    def add(self, mapping: Mapping[str, str]) -> Dict[str, str]:
        """Put ``mapping`` in force and return the layer to remove later."""
        layer = {str(host).lower(): str(address) for host, address in mapping.items()}
        with self._lock:
            if self._original is None:
                self._original = socket.getaddrinfo
                socket.getaddrinfo = self._getaddrinfo
            self._layers.append(layer)
        return layer

    def remove(self, layer: Dict[str, str]) -> None:
        """Take one layer away; the original function comes back with the last one."""
        with self._lock:
            self._layers = [kept for kept in self._layers if kept is not layer]
            if not self._layers and self._original is not None:
                socket.getaddrinfo, self._original = self._original, None


_resolver = _Resolver()
_process_layers: List[Dict[str, str]] = []


@contextmanager
def dns_override(mapping: Mapping[str, str]) -> Iterator[None]:
    """Within the ``with`` block, hosts in ``mapping`` resolve to the given IP strings."""
    layer = _resolver.add(mapping)
    try:
        yield
    finally:
        _resolver.remove(layer)


def set_dns_override(mapping: Mapping[str, str]) -> None:
    """Resolve the hosts in ``mapping`` to the given IP strings until :func:`clear_dns_override`."""
    if not isinstance(mapping, Mapping) or not mapping:
        raise APITesterException("the DNS override must be an object of host names and addresses")
    _process_layers.append(_resolver.add(mapping))


def clear_dns_override() -> None:
    """Undo every :func:`set_dns_override`."""
    while _process_layers:
        _resolver.remove(_process_layers.pop())
