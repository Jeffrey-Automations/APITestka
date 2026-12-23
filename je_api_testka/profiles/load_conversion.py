"""
Convert the steps of a script for the ``load`` execution profile without losing any of them.

:mod:`je_api_testka.integrations.load_density` leaves out what it cannot convert. A script that serves as a
functional test as well must not lose a check that way, so here every part of a step has a LoadDensity
counterpart or :class:`LoadConversion` keeps the reason it has none:

* the request, with the redirect and timeout defaults of APITestka instead of LoadDensity's;
* ``result_check_dict``: a status, ``json`` paths, ``headers.<name>``, ``text`` with ``$contains``;
* ``extract``: the same places, kept per virtual user, and the request fails when a value is missing;
* variables known before the run are filled in, extracted ones become LoadDensity placeholders.
"""
from __future__ import annotations

from typing import Any, Dict, Iterator, List, Mapping, Tuple

from je_api_testka.data.env_profile import load_env_profile
from je_api_testka.data.template_render import TEMPLATE_PATTERN, variable_root
from je_api_testka.data.variable_store import VariableStore, variable_store
from je_api_testka.integrations.load_density import ASYNCIO_ENGINE, REQUEST_COMMANDS, task_name
from je_api_testka.runner.dependency_runner import action_id
from je_api_testka.runner.metadata import strip_runner_metadata
from je_api_testka.utils.assert_result.matchers import is_operator_check
from je_api_testka.utils.assert_result.response_path import path_segments
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.executor.action_step import ActionStep, read_step, rendered_arguments

SET_VARIABLE: str = "AT_set_variable"
LOAD_ENV_PROFILE: str = "AT_load_env_profile"

_METHODS = frozenset({"get", "post", "put", "patch", "delete", "head", "options"})
_PAYLOAD_KEYS = ("params", "headers", "cookies", "json", "data")
_REDIRECT_KEYS = {"AT_test_api_method": "allow_redirects", "AT_test_api_method_httpx": "follow_redirects"}
_KNOWN_KEYS = frozenset({"http_method", "test_url", "timeout", "verify", "result_check_dict",
                         "record_request_info", "clean_record", *_PAYLOAD_KEYS})
_DEFAULT_TIMEOUT: int = 5  # what the APITestka commands use
_TEXT_CHECKS = {"$contains": "contains", "$not_contains": "not_contains"}
_STATUS: str = "status_code"
_HEADERS_PREFIX: str = "headers."
_LOAD_PLACEHOLDER: str = "${"


def _strings(payload: Any) -> Iterator[str]:
    if isinstance(payload, str):
        yield payload
    elif isinstance(payload, Mapping):
        for item in payload.values():
            yield from _strings(item)
    elif isinstance(payload, (list, tuple)):
        for item in payload:
            yield from _strings(item)


def _typed_places(step: ActionStep) -> Any:
    """The arguments in which a variable standing alone keeps its type: a number stays a number there."""
    if step.name == SET_VARIABLE or not isinstance(step.arguments, dict):
        return step.arguments
    return [step.arguments.get("json"), step.arguments.get("result_check_dict")]


def _place(path: str) -> Tuple[str, dict]:
    """Return LoadDensity's name for the part of the response ``path`` starts from, and where to look in it."""
    if path == _STATUS:
        return _STATUS, {}
    if path.startswith(_HEADERS_PREFIX):
        return "header", {"name": path.removeprefix(_HEADERS_PREFIX)}
    segments = [] if path.startswith("$") else path_segments(path)
    if segments and segments[0] == "json":
        return "json_path", {"path": ".".join(segments[1:])}
    raise APITesterException(f"{path}: only status_code, json paths and headers can be read under load")


def _assertions_of(path: str, expected: Any) -> List[dict]:
    if is_operator_check(expected):
        if path == "text" and set(expected) <= set(_TEXT_CHECKS):
            return [{"type": _TEXT_CHECKS[operator], "value": operand} for operator, operand in expected.items()]
        if set(expected) != {"$eq"}:
            raise APITesterException(f"{path}: LoadDensity has no counterpart of {', '.join(sorted(expected))}")
        expected = expected["$eq"]
    kind, where = _place(path)
    if kind == _STATUS and (isinstance(expected, bool) or not isinstance(expected, int)):
        raise APITesterException(f"{path}: must be a number under load, not {expected!r}")
    return [{"type": kind, "value": expected, **where}]


def _request_arguments(step: ActionStep) -> dict:
    arguments = step.arguments
    if not isinstance(arguments, dict) or not {"http_method", "test_url"} <= set(arguments):
        raise APITesterException("needs keyword arguments with http_method and test_url")
    if step.policy is not None:
        raise APITesterException("retry has no counterpart, because every attempt counts under load")
    known = _KNOWN_KEYS | {_REDIRECT_KEYS[step.name]}
    unknown = sorted(key for key, value in arguments.items() if key not in known and value not in (None, False))
    if unknown:
        raise APITesterException(f"cannot be sent under load: {', '.join(unknown)}")
    if str(arguments["http_method"]).lower() not in _METHODS:
        raise APITesterException(f"http_method must be one of {', '.join(sorted(_METHODS))} under load")
    return arguments


class LoadConversion:
    """The LoadDensity tasks of a script's steps, and why a step has none."""

    def __init__(self, engine: str) -> None:
        self.tasks: List[dict] = []
        self.problems: List[str] = []
        self.extracts = False
        self._engine = engine
        self._variables: Dict[str, Any] = variable_store.snapshot()
        self._extracted: Dict[str, str] = {}

    def add(self, action: list, label: str) -> None:
        """Convert the next step, or note under ``label`` what is in the way."""
        try:
            self._convert(action)
        except (APITesterException, OSError, TypeError, ValueError) as error:
            self.problems.append(f"{label}: {error}")

    def _convert(self, action: list) -> None:
        step = read_step(strip_runner_metadata(action), None)
        if step.name in REQUEST_COMMANDS:
            self.tasks.append(self._task(step, action_id(action)))
        elif step.name in (SET_VARIABLE, LOAD_ENV_PROFILE):
            self._define(step)
        else:
            raise APITesterException(
                f"only requests, {SET_VARIABLE} and {LOAD_ENV_PROFILE} work under load; "
                'add "profiles": ["functional", "synthetic"] to the step to leave it out')

    def _define(self, step: ActionStep) -> None:
        arguments = self._rendered(step)
        if not isinstance(arguments, dict):
            raise APITesterException("needs keyword arguments")
        store = VariableStore()
        if step.name == SET_VARIABLE:
            store.set(**arguments)
        else:
            load_env_profile(**arguments, store=store)
        self._variables.update(store.snapshot())
        for name in store.snapshot():
            self._extracted.pop(name, None)

    def _rendered(self, step: ActionStep) -> Any:
        """Fill the variables in; extracted ones become the placeholders LoadDensity fills per user."""
        self._refuse_lost_types(step)
        with variable_store.scope({**self._variables, **self._extracted}):
            arguments = rendered_arguments(step)
        for text in _strings(arguments):
            for placeholder in self._extracted.values():
                text = text.replace(placeholder, "")
            if _LOAD_PLACEHOLDER in text:
                raise APITesterException(f"holds {_LOAD_PLACEHOLDER}...}}, which LoadDensity would fill in")
        return arguments

    def _refuse_lost_types(self, step: ActionStep) -> None:
        if not step.render or not self._extracted:
            return
        for name in (name for text in _strings(step.arguments) for name in TEMPLATE_PATTERN.findall(text)):
            if name != variable_root(name) and variable_root(name) in self._extracted:
                raise APITesterException(f"{{{{{name}}}}} reaches into an extracted value; extract that part instead")
        for text in _strings(_typed_places(step)):
            whole = TEMPLATE_PATTERN.fullmatch(text.strip())
            if whole and whole.group(1) in self._extracted:
                raise APITesterException(f"{text}: an extracted value is text under load, but this place keeps types")

    def _task(self, step: ActionStep, identifier: str) -> dict:
        _request_arguments(step)
        arguments = self._rendered(step)
        method, url = str(arguments["http_method"]).lower(), str(arguments["test_url"])
        if not url.lower().startswith(("http://", "https://")):
            raise APITesterException(f"{url}: LoadDensity needs an absolute http(s) URL")
        task = {"method": method, "request_url": url, "name": identifier or self._name(method, url),
                "timeout": arguments.get("timeout", _DEFAULT_TIMEOUT),
                "allow_redirects": bool(arguments.get(_REDIRECT_KEYS[step.name], False))}
        task.update({key: arguments[key] for key in _PAYLOAD_KEYS if arguments.get(key) is not None})
        if arguments.get("verify", True) is not True:
            task["verify"] = arguments["verify"]
        self._add_rules(task, arguments.get("result_check_dict") or {}, step.extract)
        return task

    def _name(self, method: str, url: str) -> str:
        """One name per step, whatever the extracted values are, so the statistics stay together."""
        for name, placeholder in self._extracted.items():
            url = url.replace(placeholder, f"{{{name}}}")
        return task_name(method, url)

    def _add_rules(self, task: dict, checks: Mapping[str, Any], extract: Mapping[str, str]) -> None:
        assertions = [rule for path, expected in checks.items() for rule in _assertions_of(path, expected)]
        if (assertions or extract) and _STATUS not in checks and self._engine != ASYNCIO_ENGINE:
            raise APITesterException(
                "needs a status_code check, because the Locust engine takes any status as a success "
                f'once a step has another check or extracts a value (or set "engine": "{ASYNCIO_ENGINE}")')
        if assertions:
            task["assertions"] = assertions
        if extract:
            task["extract"] = [self._extractor(name, path) for name, path in extract.items()]

    def _extractor(self, name: str, path: str) -> dict:
        kind, where = _place(path)
        self.extracts = True
        self._extracted[name] = f"${{session.{name}}}"
        return {"var": name, "from": kind, "scope": "session", "required": True, **where}
