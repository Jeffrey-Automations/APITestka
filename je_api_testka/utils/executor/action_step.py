"""
One step of an action file: the options that belong to the step rather than to its command.

``extract``
    Variables to set from the result, ``{"token": "json.access_token"}``. The path is the one
    ``result_check_dict`` takes; ``result`` is the whole return value of a command that is not a request.
``retry``
    A number of attempts, or the fields of :class:`RetryPolicy`. A step that raises or records a failed
    request is repeated; only the last attempt counts.
``render_variables``
    ``false`` sends ``{{name}}`` as it is written, ``true`` fills it for a command that is not in
    :data:`RENDERED_COMMANDS`.

A request step that fails before its request is sent (an undefined variable, a wrong argument) is added to
the test record like a failed request, so a report shows it.
"""
from __future__ import annotations

import inspect
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple

from je_api_testka.data.template_render import resolve_text, resolve_variables
from je_api_testka.data.variable_store import variable_store
from je_api_testka.runner.metadata import action_kwargs
from je_api_testka.utils.assert_result.response_path import MISSING, resolve_path, walk_path
from je_api_testka.utils.exception.exceptions import (
    APIExtractException,
    APITesterExecuteException,
    APIUndefinedVariableException,
)
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.retry.retry_policy import RetryPolicy
from je_api_testka.utils.test_record.test_record_class import RECORDED_ATTRIBUTE, hold_failures, test_record_instance

EXTRACT: str = "extract"
RETRY: str = "retry"
RENDER_VARIABLES: str = "render_variables"
STEP_OPTION_KEYS: Tuple[str, ...] = (EXTRACT, RETRY, RENDER_VARIABLES)

#: Commands that send one request and keep it in the test record.
REQUEST_COMMANDS = frozenset({
    "AT_test_api_method", "AT_delegate_async_httpx", "AT_test_api_method_httpx",
    "AT_test_api_method_websocket", "AT_test_api_method_sse", "AT_test_api_method_graphql", "AT_test_api_method_grpc",
})
#: Commands whose arguments get their ``{{name}}`` placeholders filled. Mock, template and nested-action
#: commands are left out: a placeholder there belongs to a later moment.
RENDERED_COMMANDS = REQUEST_COMMANDS | {
    "AT_set_variable",
    "AT_basic_auth_header", "AT_bearer_token_header", "AT_build_jwt", "AT_aws_sigv4_headers",
    "AT_fetch_oauth2_token", "AT_cors_preflight", "AT_probe_rate_limit", "AT_probe_ssrf", "AT_scan_security_headers",
    "AT_check_json_schema", "AT_check_jsonpath", "AT_assert_snapshot", "AT_diff_payloads",
    "AT_verify_contract", "AT_notify_via_webhook", "AT_post_pr_comment",
}
#: Commands that run other actions; a retry belongs on those.
NESTING_COMMANDS = frozenset({"AT_execute_action", "AT_execute_files", "AT_run_actions_parallel",
                              "AT_for_each_row"})

_TEXT_ARGUMENTS = frozenset({"test_url", "url", "target", "headers", "cookies", "data", "content", "messages"})
_RETRY_FIELDS = frozenset({"max_attempts", "initial_delay_seconds", "backoff_factor", "max_delay_seconds", "jitter"})
_RESULT_NAME: str = "result"
_RESPONSE_KEY: str = "response_data"
# Repeating these cannot help: the action itself is wrong.
_NOT_RETRIED = (APIUndefinedVariableException, APITesterExecuteException, TypeError)


@dataclass(frozen=True)
class ActionStep:
    """The step options of one action, checked."""

    name: str
    arguments: Any
    extract: Mapping[str, str] = field(default_factory=dict)
    policy: Optional[RetryPolicy] = None
    render: bool = False

    @property
    def needs_care(self) -> bool:
        """Whether running the command is not all there is to do."""
        return bool(self.extract) or self.policy is not None or self.name in REQUEST_COMMANDS


def _wrong(option: str, expected: str) -> APITesterExecuteException:
    return APITesterExecuteException(f"{option} must be {expected}")


def _read_extract(value: Any) -> Mapping[str, str]:
    if not isinstance(value, dict) or not value or not all(isinstance(path, str) and path for path in value.values()):
        raise _wrong(EXTRACT, "an object of variable names and paths")
    return value


def _read_policy(name: str, value: Any) -> RetryPolicy:
    if name in NESTING_COMMANDS:
        raise APITesterExecuteException(f"{RETRY} belongs on the actions {name} runs, not on {name}")
    fields: Dict[str, Any] = {"max_attempts": value} if isinstance(value, int) else value
    if not isinstance(fields, dict) or set(fields) - _RETRY_FIELDS:
        raise _wrong(RETRY, f"a number of attempts or an object of {sorted(_RETRY_FIELDS)}")
    policy = RetryPolicy(**fields)
    delays = (policy.initial_delay_seconds, policy.backoff_factor, policy.max_delay_seconds)
    if isinstance(policy.max_attempts, bool) or not isinstance(policy.max_attempts, int) or policy.max_attempts < 1:
        raise _wrong("retry.max_attempts", "a whole number of at least 1")
    if not all(isinstance(delay, (int, float)) and delay >= 0 for delay in delays):
        raise _wrong("the retry delays", "numbers of at least 0")
    return policy


def _parameter_names(command: Optional[Callable[..., Any]]) -> frozenset[str]:
    if command is None:
        return frozenset()
    try:
        return frozenset(inspect.signature(command).parameters)
    except (TypeError, ValueError):  # some builtins have no signature
        return frozenset()


def read_step(action: Any, command: Optional[Callable[..., Any]]) -> ActionStep:
    """
    Separate the step options of ``action`` from the arguments of its command.

    An option the command declares as a parameter of its own stays an argument.
    """
    name, payload = action[0], action_kwargs(action)
    if payload is None:
        arguments = action[1] if len(action) > 1 else None
        return ActionStep(name, arguments, render=name in RENDERED_COMMANDS)
    keys = [key for key in STEP_OPTION_KEYS if key in payload]
    if keys:
        own = _parameter_names(command)
        keys = [key for key in keys if key not in own]
    options = {key: payload[key] for key in keys}
    render = options.get(RENDER_VARIABLES, name in RENDERED_COMMANDS)
    if not isinstance(render, bool):
        raise _wrong(RENDER_VARIABLES, "true or false")
    return ActionStep(
        name, {key: value for key, value in payload.items() if key not in options},
        extract=_read_extract(options[EXTRACT]) if EXTRACT in options else {},
        policy=_read_policy(name, options[RETRY]) if RETRY in options else None,
        render=render,
    )


def rendered_arguments(step: ActionStep) -> Any:
    """Return the arguments of ``step`` with their variables filled in, when the step asks for that."""
    if not step.render or step.arguments is None:
        return step.arguments
    try:
        if not isinstance(step.arguments, dict):
            return resolve_variables(step.arguments)
        return {key: resolve_text(value) if key in _TEXT_ARGUMENTS else resolve_variables(value)
                for key, value in step.arguments.items()}
    except APIUndefinedVariableException as error:
        raise APIUndefinedVariableException(
            f'{error} (set "{RENDER_VARIABLES}": false on the action to send placeholders as they are)') from None


def _value_at(result: Any, path: str) -> Any:
    """``path`` in a recorded response, or below ``result`` in what any other command returned."""
    if isinstance(result, Mapping) and _RESPONSE_KEY in result:
        return resolve_path(result[_RESPONSE_KEY], path)
    if path == _RESULT_NAME or path.startswith((f"{_RESULT_NAME}.", f"{_RESULT_NAME}[")):
        return MISSING if result is None else walk_path({_RESULT_NAME: result}, path)
    return resolve_path(result, path) if isinstance(result, Mapping) else MISSING


def _store_extracted(extract: Mapping[str, str], result: Any) -> None:
    values = {name: _value_at(result, path) for name, path in extract.items()}
    missing = [f"{name} ({extract[name]})" for name, value in values.items() if value is MISSING]
    if missing:
        raise APIExtractException(f"{EXTRACT}: not in the result: {', '.join(missing)}")
    for name, value in values.items():
        variable_store.set(name, value)


def _attempt(step: ActionStep, call: Callable[[], Any]) -> Tuple[Any, Optional[Exception], List[list]]:
    """Run the step once: its result, what it raised, and the failed requests it recorded."""
    result, raised = None, None
    with hold_failures() as failures:
        try:
            result = call()
            if step.extract and not failures:
                _store_extracted(step.extract, result)
        except Exception as error:  # noqa: BLE001 - run_step raises it again after the last attempt
            raised = error
    return result, raised, failures


def _request_summary(step: ActionStep) -> dict:
    """What a report shows for a request that was never sent."""
    arguments = step.arguments if isinstance(step.arguments, dict) else {}
    target = arguments.get("test_url") or arguments.get("url") or arguments.get("target") or step.name
    return {"http_method": arguments.get("http_method"), "test_url": target,
            "result_check_dict": arguments.get("result_check_dict")}


def _settle_failure(step: ActionStep, raised: Optional[Exception], failures: List[list]) -> None:
    """Keep the failures of the last attempt and forget the variables the step was to set."""
    for name in step.extract:
        variable_store.delete(name)
    if raised is not None and not failures and step.name in REQUEST_COMMANDS:
        failures = [[_request_summary(step), repr(raised)]]
    for failure in failures:
        test_record_instance.add_failure(failure)
    if raised is not None:
        if failures:
            setattr(raised, RECORDED_ATTRIBUTE, True)
        raise raised


def run_step(step: ActionStep, call: Callable[[], Any]) -> Any:
    """Run ``call`` for ``step`` with its retries, then set its variables; raise what the last attempt raised."""
    attempts = step.policy.max_attempts if step.policy else 1
    for number in range(1, attempts + 1):
        result, raised, failures = _attempt(step, call)
        passed = raised is None and not failures
        if passed or number == attempts or isinstance(raised, _NOT_RETRIED):
            break
        delay = step.policy.compute_delay(number)
        apitestka_logger.info(f"{step.name} attempt {number} of {attempts} failed, next in {delay:.2f}s")
        time.sleep(delay)
    if not passed:
        _settle_failure(step, raised, failures)
    return result
