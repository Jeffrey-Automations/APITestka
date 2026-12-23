"""
Find the mistakes in an action file that a run would only meet one by one, without sending anything.

Checked are the form of every action, its command and argument names, the step options, HTTP methods, URLs,
checks, ``id`` / ``depends_on``, and that every ``{{variable}}`` is set by something that runs before it.

What depends on Python code the checker cannot see (commands from a package, variables set by a command of your
own) is a warning instead of an error.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from difflib import get_close_matches
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Set

from je_api_testka.data.template_render import placeholder_roots
from je_api_testka.profiles.script import EXECUTION_PROFILES_KEY
from je_api_testka.runner.data_driven import read_rows
from je_api_testka.runner.dependency_runner import action_dependencies, action_id, order_actions
from je_api_testka.runner.metadata import action_kwargs, strip_runner_metadata
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.executor.action_executor import ACTION_LIST_KEY, TEARDOWN_KEY, executor
from je_api_testka.utils.executor.action_step import (
    EXTRACT,
    NESTING_COMMANDS,
    RENDER_VARIABLES,
    RENDERED_COMMANDS,
    REQUEST_COMMANDS,
    ActionStep,
    read_step,
)
from je_api_testka.validation.command_options import CommandOptions, command_options
from je_api_testka.validation.value_checks import ERROR, WARNING, request_problems

_KNOWN_KEYS = (ACTION_LIST_KEY, TEARDOWN_KEY, EXECUTION_PROFILES_KEY)
_ACTION_PARTS = (1, 2)
_NESTED_ARGUMENTS = ("actions", "action_list")
# A placeholder in these belongs to a later moment, so it is no mistake that it stays.
_KEEP_PLACEHOLDERS = ("AT_mock", "AT_flask", "AT_render_template", "AT_curl", "AT_load_env_profile")


@dataclass(frozen=True)
class ActionProblem:
    """``where`` is the place in the document, for example ``api_testka[2]``."""

    where: str
    message: str
    level: str = ERROR

    def __str__(self) -> str:
        return f"{self.where}: {self.message}" if self.level == ERROR else f"{self.where}: {self.level}: {self.message}"


def _reading_order(where: str) -> List[Any]:
    """``actions[10]`` comes after ``actions[9]``."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", where)]


def _did_you_mean(name: str, known: Iterable[str]) -> str:
    match = get_close_matches(name, list(known), n=1)
    return f", did you mean {match[0]}?" if match else ""


def profile_variables(file_path: str) -> List[str]:
    """
    Return the names an environment profile sets, without reading the secrets it refers to.

    :raises APITesterException: when it is not a JSON object.
    """
    try:
        content = json.loads(Path(file_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise APITesterException(f"cannot read the profile {file_path}: {error}") from error
    if not isinstance(content, dict):
        raise APITesterException(f"the profile {file_path} is not a JSON object")
    return list(content)


class ActionChecker:
    """
    Checks the documents of one run in the order they run; variables carry over from one to the next.

    :param variables: names that are set before the run starts.
    """

    def __init__(self, variables: Iterable[str] = ()) -> None:
        self._known: Set[str] = set(variables)
        self._problems: List[ActionProblem] = []
        self._foreign_commands = False
        self._foreign_variables = False
        self._learners: Mapping[str, Callable[[Dict[str, Any], str], None]] = {
            "AT_set_variable": self._learn_name, "AT_extract_and_store": self._learn_name,
            "AT_load_env_profile": self._learn_profile, "AT_clear_variables": self._forget,
            "AT_execute_files": self._leave_files, "AT_add_package_to_executor": self._leave_package,
        }

    def check(self, document: Any) -> List[ActionProblem]:
        """Return the problems of one action document, from its start to its end."""
        self._problems = []
        actions = document
        if isinstance(document, Mapping):
            self._check_keys(document)
            actions = document.get(ACTION_LIST_KEY)
        self._check_list(actions, ACTION_LIST_KEY)
        if isinstance(document, Mapping) and TEARDOWN_KEY in document:
            self._check_list(document[TEARDOWN_KEY], TEARDOWN_KEY, may_be_empty=True)
        return sorted(self._problems, key=lambda problem: _reading_order(problem.where))

    def _add(self, where: str, message: str, level: str = ERROR) -> None:
        self._problems.append(ActionProblem(where, message, level))

    def _check_keys(self, document: Mapping[str, Any]) -> None:
        for key in document:
            hint = _did_you_mean(key, _KNOWN_KEYS)
            if hint and key not in _KNOWN_KEYS:
                self._add(key, f"this key is ignored{hint}", WARNING)

    def _check_list(self, actions: Any, where: str, may_be_empty: bool = False) -> None:
        if not isinstance(actions, list) or not (actions or may_be_empty):
            self._add(where, "must be a list of actions" if may_be_empty else "must be a list with at least one action")
            return
        # Places go by identity, and Python code can put one list in several places.
        actions = [list(action) if isinstance(action, list) else action for action in actions]
        places = {id(action): f"{where}[{index}]" for index, action in enumerate(actions)}
        sound = [action for action in actions if self._has_the_form_of_an_action(action, places[id(action)])]
        for action in self._in_running_order(sound, where, places):
            self._check_action(action, places[id(action)])

    def _has_the_form_of_an_action(self, action: Any, where: str) -> bool:
        if not isinstance(action, list) or len(action) not in _ACTION_PARTS or not isinstance(action[0], str):
            self._add(where, "must be [command], [command, {arguments}] or [command, [arguments]]")
            return False
        if not isinstance(action[-1], (str, dict, list)) or (len(action) > 1 and isinstance(action[1], str)):
            self._add(where, f"the arguments of {action[0]} must be an object or a list")
            return False
        return True

    def _in_running_order(self, actions: List[list], where: str, places: Mapping[int, str]) -> List[list]:
        ids = Counter(filter(None, map(action_id, actions)))
        for name in (name for name, count in ids.items() if count > 1):
            self._add(where, f"the id {name!r} is used more than once")
        for action in actions:
            for name in action_dependencies(action):
                if name not in ids:
                    hint = _did_you_mean(name, ids)
                    self._add(places[id(action)], f"depends_on: no action has the id {name!r}{hint}")
        try:
            return order_actions(actions)
        except APITesterException as error:
            self._add(where, str(error))
            return actions

    def _check_action(self, action: list, where: str) -> None:
        name = action[0]
        command = executor.registry.resolve(name)
        if command is None:
            hint = _did_you_mean(name, executor.event_dict)
            if self._foreign_commands:
                self._add(where, f"{name} is not a command, unless a package adds it{hint}", WARNING)
            else:
                self._add(where, f"{name} is not a command{hint}")
            self._foreign_variables |= self._foreign_commands
            self._learn_intended(action)
            return
        try:
            step = read_step(strip_runner_metadata(action), command)
        except (APITesterException, TypeError) as error:
            self._add(where, f"{name}: {error}")
            self._learn_intended(action)
            return
        options = command_options(name, command)
        arguments = self._named_arguments(step, options, where)
        if name in REQUEST_COMMANDS:
            for level, message in request_problems(name, arguments):
                self._add(where, f"{name}: {message}", level)
        self._check_variables(step, action, where)
        self._check_nested(name, arguments, where)
        self._learn(step, arguments, where)

    def _named_arguments(self, step: ActionStep, options: Optional[CommandOptions], where: str) -> Dict[str, Any]:
        """Return the arguments by name, after reporting those that do not fit the command."""
        given = step.arguments if step.arguments is not None else {}
        if options is None:
            return given if isinstance(given, dict) else {}
        if isinstance(given, list):
            if len(given) > len(options.parameters):
                self._add(where, f"{step.name} takes {len(options.parameters)} arguments, not {len(given)}")
            given = dict(zip(options.parameters, given, strict=False))
        for key in given:
            if key not in options.names and not options.any_name:
                self._add(where, f"{step.name} has no option {key!r}{_did_you_mean(key, options.names)}")
        missing = [key for key in options.required if key not in given]
        if missing:
            self._add(where, f"{step.name} needs {', '.join(missing)}")
        return given

    def _check_variables(self, step: ActionStep, action: list, where: str) -> None:
        used = placeholder_roots(step.arguments)
        if step.render:
            for name in sorted(used - self._known):
                hint = _did_you_mean(name, self._known)
                self._add(where, f"the variable {name} is not set before this action{hint}",
                          WARNING if self._foreign_variables else ERROR)
        elif used and not self._keeps_placeholders(step.name, action):
            self._add(where, f'{step.name} does not fill {{{{{min(used)}}}}}; add "{RENDER_VARIABLES}": true', WARNING)

    @staticmethod
    def _keeps_placeholders(name: str, action: list) -> bool:
        explicit = isinstance(action[-1], dict) and RENDER_VARIABLES in action[-1]
        nested = isinstance(action[-1], dict) and any(key in action[-1] for key in _NESTED_ARGUMENTS)
        return (explicit or nested or name in RENDERED_COMMANDS or name in NESTING_COMMANDS
                or name.startswith(_KEEP_PLACEHOLDERS))

    def _check_nested(self, name: str, arguments: Mapping[str, Any], where: str) -> None:
        if name not in NESTING_COMMANDS:
            return
        actions = next((arguments[key] for key in _NESTED_ARGUMENTS if key in arguments), None)
        if actions is None:
            return
        columns = self._row_columns(arguments, where) if name == "AT_for_each_row" else set()
        outer = set(self._known)
        self._known |= columns
        self._check_list(actions.get(ACTION_LIST_KEY) if isinstance(actions, dict) else actions, f"{where}.actions")
        self._known -= columns - outer

    def _row_columns(self, arguments: Mapping[str, Any], where: str) -> Set[str]:
        """The variables a row sets: the columns every row has."""
        rows, data_file = arguments.get("rows"), arguments.get("data_file")
        if (rows is None) == (data_file is None):
            self._add(where, "AT_for_each_row: give either data_file or rows")
            return set()
        if data_file is not None:
            try:
                rows = read_rows(str(data_file), arguments.get("delimiter"))
            except (APITesterException, OSError, TypeError, ValueError) as error:
                self._add(where, f"AT_for_each_row: cannot read {data_file}: {error}")
                self._foreign_variables = True
                return set()
        if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
            self._add(where, "AT_for_each_row: there must be at least one row, and every row an object")
            return set()
        return set.intersection(*(set(row) for row in rows)) - {None}

    def _learn_intended(self, action: list) -> None:
        """One mistake is one problem: the variables a wrong action was to set are not missed afterwards."""
        extract = (action_kwargs(action) or {}).get(EXTRACT)
        self._known |= set(extract) if isinstance(extract, Mapping) else set()

    def _learn(self, step: ActionStep, arguments: Dict[str, Any], where: str) -> None:
        """Note what the action changes for the ones after it."""
        self._known |= set(step.extract)
        if step.name in self._learners:
            self._learners[step.name](arguments, where)
        elif not step.name.startswith("AT_"):
            self._foreign_variables = True

    def _learn_name(self, arguments: Dict[str, Any], _where: str) -> None:
        self._known.add(str(arguments.get("name")))

    def _learn_profile(self, arguments: Dict[str, Any], where: str) -> None:
        try:
            self._known |= set(profile_variables(str(arguments.get("file_path"))))
        except APITesterException as error:
            self._add(where, str(error))
            self._foreign_variables = True

    def _forget(self, _arguments: Dict[str, Any], _where: str) -> None:
        self._known.clear()

    def _leave_files(self, arguments: Dict[str, Any], where: str) -> None:
        self._foreign_variables = True
        for file in arguments.get("execute_files_list") or []:
            if not Path(str(file)).is_file():
                self._add(where, f"there is no file {file}")

    def _leave_package(self, _arguments: Dict[str, Any], _where: str) -> None:
        self._foreign_commands = True


def check_document(document: Any, variables: Iterable[str] = ()) -> List[ActionProblem]:
    """
    Return the problems of one action document; an empty list when there are none.

    Commands added with ``add_command_to_executor`` are known, so a Python host can check files that use them.

    :param variables: names that are set before the run starts.
    """
    return ActionChecker(variables).check(document)
