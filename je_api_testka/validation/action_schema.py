"""
Describe action files as a JSON Schema (draft 7), so an editor completes commands and options as you type.

The schema is built from the commands that are registered when it is asked for, custom ones included.
"""
from __future__ import annotations

import inspect
import types
import typing
from collections.abc import Iterable, Mapping
from typing import Any, Callable, Dict, List, Set

from je_api_testka.profiles.script import EXECUTION_PROFILES_KEY, PROFILES
from je_api_testka.runner.metadata import PROFILES_KEY
from je_api_testka.utils.assert_result.matchers import OPERATORS
from je_api_testka.utils.executor.action_executor import ACTION_LIST_KEY, TEARDOWN_KEY, executor
from je_api_testka.validation.command_options import CommandOptions, command_options
from je_api_testka.validation.value_checks import HTTP_METHODS

_ACTIONS = {"$ref": "#/definitions/actions"}
_CHECKS = {"$ref": "#/definitions/checks"}
_SCALARS = {str: "string", bool: "boolean", int: "integer", float: "number", type(None): "null"}
_OBJECT = {"type": "object"}
_STEP_OPTIONS: Dict[str, dict] = {
    "id": {"type": "string", "description": "A name other actions can depend on."},
    "depends_on": {"type": ["string", "array"], "items": {"type": "string"},
                   "description": "The ids of the actions that run before this one."},
    "tags": {"type": ["string", "array"], "items": {"type": "string"},
             "description": "For apitestka run --tag."},
    PROFILES_KEY: {"anyOf": [{"enum": list(PROFILES)},
                             {"type": "array", "minItems": 1, "items": {"enum": list(PROFILES)}}],
                   "description": "The execution profiles this action belongs to; all when left out."},
    "extract": {"type": "object", "minProperties": 1, "additionalProperties": {"type": "string"},
                "description": "Variables to set from the result: {\"token\": \"json.access_token\"}."},
    "retry": {"description": "A number of attempts, or the attempts and the delays between them.",
              "anyOf": [{"type": "integer", "minimum": 1},
                        {"type": "object", "additionalProperties": False, "properties": {
                            "max_attempts": {"type": "integer", "minimum": 1},
                            "initial_delay_seconds": {"type": "number", "minimum": 0},
                            "backoff_factor": {"type": "number", "minimum": 0},
                            "max_delay_seconds": {"type": "number", "minimum": 0},
                            "jitter": {"type": "boolean"}}}]},
    "render_variables": {"type": "boolean", "description": "false sends {{name}} as it is written."},
}
_KNOWN_OPTIONS: Dict[str, dict] = {
    "actions": _ACTIONS, "action_list": _ACTIONS, "result_check_dict": _CHECKS,
    "headers": _OBJECT, "cookies": _OBJECT, "params": {"type": ["object", "array", "string"]},
    "json": {"description": "The body, sent as JSON."}, "files": _OBJECT,
}


def _json_types(annotation: Any) -> Set[str]:
    """The JSON types an annotation allows; empty when that cannot be told."""
    if annotation in _SCALARS:
        return {_SCALARS[annotation]}
    origin = typing.get_origin(annotation) or annotation
    if origin in (typing.Union, types.UnionType):
        members = [_json_types(member) for member in typing.get_args(annotation)]
        return set().union(*members) if all(members) else set()
    if isinstance(origin, type) and origin is not str:
        if issubclass(origin, Mapping):
            return {"object"}
        if issubclass(origin, Iterable):
            return {"array"}
    return set()


def _option_schema(name: str, options: CommandOptions) -> dict:
    if name in _KNOWN_OPTIONS:
        return _KNOWN_OPTIONS[name]
    allowed = _json_types(options.annotations.get(name, Any))
    if not allowed:
        return {}
    parameter = options.parameters[name]
    if parameter.default is None:
        allowed.add("null")
    # Any option can be a {{placeholder}}.
    schema: Dict[str, Any] = {"type": sorted(allowed | {"string"})}
    if isinstance(parameter.default, (str, int, float)):
        schema["default"] = parameter.default
    return schema


def _summary(command: Callable[..., Any]) -> str:
    """The first English line of the docstring."""
    lines = [line.strip() for line in (inspect.getdoc(command) or "").splitlines() if line.strip()]
    return next((line for line in lines if line.isascii()), "").replace("``", "")


def _arguments_schema(name: str, options: CommandOptions) -> dict:
    properties = {key: _option_schema(key, options) for key in options.names}
    if name in HTTP_METHODS:
        properties["http_method"] = {"anyOf": [{"enum": list(HTTP_METHODS[name])}, {"type": "string"}]}
    return {"type": "object", "required": options.required, "additionalProperties": options.any_name,
            "properties": {**_STEP_OPTIONS, **properties}}


def _command_rule(name: str, command: Callable[..., Any]) -> dict:
    """``if`` the action names this command, ``then`` its second item holds these arguments."""
    options = command_options(name, command)
    arguments: dict = {}
    if options is not None:
        arguments = {"if": {"type": "object"}, "then": _arguments_schema(name, options), "else": {"type": "array"}}
    return {"if": {"items": [{"const": name}]}, "then": {"items": [{}, arguments]}}


def action_file_schema() -> dict:
    """Return the JSON Schema of an action file."""
    commands = dict(sorted(executor.event_dict.items()))
    names: List[dict] = [{"const": name, "description": _summary(command)} for name, command in commands.items()]
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "APITestka action file",
        "anyOf": [_ACTIONS, {"type": "object", "required": [ACTION_LIST_KEY], "properties": {
            ACTION_LIST_KEY: _ACTIONS,
            TEARDOWN_KEY: {"$ref": "#/definitions/teardown"},
            EXECUTION_PROFILES_KEY: {
                "type": "object", "additionalProperties": False, "properties": dict.fromkeys(PROFILES, _OBJECT),
                "description": "How apitestka profile runs this file."}}}],
        "definitions": {
            "action": {"type": "array", "minItems": 1, "maxItems": 2, "items": [{"oneOf": names}, {}],
                       "allOf": [_command_rule(name, command) for name, command in commands.items()]},
            "actions": {"type": "array", "minItems": 1, "items": {"$ref": "#/definitions/action"}},
            "teardown": {"type": "array", "items": {"$ref": "#/definitions/action"},
                         "description": "Runs last, whatever happened to the actions before."},
            "checks": {"type": ["object", "null", "string"],
                       "description": "Paths into the response and what is expected there.",
                       "additionalProperties": {"anyOf": [
                           {"type": "object", "minProperties": 1, "additionalProperties": False,
                            "properties": {operator: {} for operator in OPERATORS}}, {}]}},
        },
    }
