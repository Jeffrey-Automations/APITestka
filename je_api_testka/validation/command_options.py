"""Which arguments an action command takes, including those a request command passes on to its HTTP library."""
from __future__ import annotations

import inspect
import typing
from dataclasses import dataclass
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, Optional

import httpx
import requests

from je_api_testka.httpx_wrapper.client_options import CLIENT_ONLY_OPTIONS

_REQUESTS_COMMAND: str = "AT_test_api_method"
_GRAPHQL_COMMAND: str = "AT_test_api_method_graphql"
_HTTPX_COMMANDS = ("AT_test_api_method_httpx", "AT_delegate_async_httpx")
# Python objects that JSON cannot hold.
_PYTHON_ONLY = frozenset(("runner", "store", "transport"))
_OWN_WRAPPER_OPTIONS = frozenset(("record_request_info", "clean_record", "result_check_dict", "verify"))


def _keywords(function: Callable[..., Any], *without: str) -> FrozenSet[str]:
    return frozenset(inspect.signature(function).parameters) - {"self", "method", "url", *without}


_REQUESTS_OPTIONS = _keywords(requests.Session.request)
_HTTPX_OPTIONS = _keywords(httpx.Client.request) | {*CLIENT_ONLY_OPTIONS, "cert", "proxies", "verify"}
_PASSED_ON: Mapping[str, FrozenSet[str]] = {
    _REQUESTS_COMMAND: _REQUESTS_OPTIONS,
    **dict.fromkeys(_HTTPX_COMMANDS, _HTTPX_OPTIONS),
    _GRAPHQL_COMMAND: (_HTTPX_OPTIONS | _OWN_WRAPPER_OPTIONS) - {"json", "data", "content", "files"},
}


@dataclass(frozen=True)
class CommandOptions:
    """
    :param parameters: the command's own parameters, in order.
    :param annotations: their types, where they can be told.
    :param passed_on: the other names it takes.
    :param any_name: it takes names nothing is known about.
    """

    parameters: Dict[str, inspect.Parameter]
    annotations: Dict[str, Any]
    passed_on: FrozenSet[str]
    any_name: bool

    @property
    def names(self) -> List[str]:
        """Every name the command is known to take."""
        return [*self.parameters, *sorted(self.passed_on - set(self.parameters))]

    @property
    def required(self) -> List[str]:
        """The parameters without a default."""
        return [name for name, parameter in self.parameters.items() if parameter.default is parameter.empty]


def _annotations(command: Callable[..., Any]) -> Dict[str, Any]:
    try:
        return typing.get_type_hints(command)
    except (NameError, TypeError):  # a name only a type checker can see
        return {}


def command_options(name: str, command: Callable[..., Any]) -> Optional[CommandOptions]:
    """Return what ``command`` takes, or ``None`` for a builtin without a signature."""
    try:
        parameters = dict(inspect.signature(command).parameters)
    except (TypeError, ValueError):
        return None
    variadic = {key for key, parameter in parameters.items()
                if parameter.kind in (parameter.VAR_KEYWORD, parameter.VAR_POSITIONAL)}
    takes_more = any(parameters[key].kind is inspect.Parameter.VAR_KEYWORD for key in variadic)
    return CommandOptions(
        parameters={key: value for key, value in parameters.items() if key not in variadic | _PYTHON_ONLY},
        annotations=_annotations(command),
        passed_on=_PASSED_ON.get(name, frozenset()) if takes_more else frozenset(),
        any_name=takes_more and name not in _PASSED_ON)
