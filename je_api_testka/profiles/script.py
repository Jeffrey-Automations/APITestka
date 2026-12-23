"""
One script for three kinds of run: its steps, and the ``execution_profiles`` that say how to run them.

The file is an action file with one more key::

    {"api_testka": [["AT_test_api_method", {...}]],
     "execution_profiles": {
         "functional": {},
         "load": {"engine": "asyncio", "user_count": 20, "spawn_rate": 5, "test_time": 30,
                  "sla": {"max_failure_rate": 0, "max_p95_ms": 200}},
         "synthetic": {"interval_seconds": 60, "failure_threshold": 2, "recovery_threshold": 1}}}

A step runs under every profile unless its ``profiles`` option names the ones it belongs to. That holds for the
``teardown`` steps of the file as well, which a load test cannot run.
:func:`prepare_run` checks a script for one profile and sends nothing; it raises
:class:`APIProfileException` with everything that is wrong.
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Union

from je_api_testka.integrations.load_density import LoadProfile, build_load_test
from je_api_testka.integrations.load_density_commands import build_options
from je_api_testka.integrations.load_density_runner import LoadThresholds
from je_api_testka.profiles.load_conversion import LoadConversion
from je_api_testka.runner.dependency_runner import action_dependencies, action_id, order_actions
from je_api_testka.runner.metadata import PROFILES_KEY, action_kwargs, strip_runner_metadata
from je_api_testka.utils.exception.exceptions import APIProfileException, APITesterException
from je_api_testka.utils.executor.action_executor import TEARDOWN_KEY, executor, teardown_actions
from je_api_testka.utils.executor.action_step import read_step
from je_api_testka.utils.json.json_file.json_file import read_action_json

FUNCTIONAL: str = "functional"
LOAD: str = "load"
SYNTHETIC: str = "synthetic"
PROFILES = (FUNCTIONAL, LOAD, SYNTHETIC)
EXECUTION_PROFILES_KEY: str = "execution_profiles"
_SLA_KEY: str = "sla"


@dataclass(frozen=True)
class FunctionalOptions:
    """``workers``: how many independent requests may be in flight at once."""

    workers: int = 1

    def __post_init__(self) -> None:
        _require_counts(workers=self.workers)


@dataclass(frozen=True)
class SyntheticOptions:
    """How often the functional check runs, and how many equal results in a row change its state."""

    interval_seconds: float = 60
    failure_threshold: int = 2
    recovery_threshold: int = 1

    def __post_init__(self) -> None:
        _require_counts(failure_threshold=self.failure_threshold, recovery_threshold=self.recovery_threshold)
        interval = self.interval_seconds
        if isinstance(interval, bool) or not isinstance(interval, (int, float)) or interval <= 0:
            raise APITesterException(f"interval_seconds must be a number above 0, not {interval!r}")


@dataclass(frozen=True)
class LoadOptions:
    """The load to put on the target and the limits the run must keep."""

    profile: LoadProfile
    thresholds: LoadThresholds


Options = Union[FunctionalOptions, LoadOptions, SyntheticOptions]


@dataclass(frozen=True)
class PreparedRun:
    """A checked script for one profile; ``load_test`` is the LoadDensity action JSON of a load run."""

    path: str
    profile: str
    actions: List[list]
    options: Options
    load_test: Optional[dict] = None
    teardown: List[list] = field(default_factory=list)


def _require_counts(**counts: Any) -> None:
    for name, value in counts.items():
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise APITesterException(f"{name} must be a whole number of at least 1, not {value!r}")


def _read_options(profile: str, values: Any) -> Options:
    if not isinstance(values, Mapping):
        raise APITesterException("must be an object")
    if profile == FUNCTIONAL:
        return build_options(FunctionalOptions, values)
    if profile == SYNTHETIC:
        return build_options(SyntheticOptions, values)
    load = {key: value for key, value in values.items() if key != _SLA_KEY}
    return LoadOptions(build_options(LoadProfile, load), build_options(LoadThresholds, values.get(_SLA_KEY)))


def _check_arguments(command: Callable[..., Any], arguments: Any) -> None:
    """Raise when ``command`` cannot be called with ``arguments``, which a run would only find at that step."""
    try:
        signature = inspect.signature(command)
    except (TypeError, ValueError):  # some builtins have no signature
        return
    try:
        if isinstance(arguments, Mapping):
            signature.bind(**arguments)
        else:
            signature.bind(*(arguments or ()))
    except TypeError as error:
        raise APITesterException(str(error)) from error


def _label(kind: str, number: int, action: Any) -> str:
    name = action[0] if isinstance(action, list) and action else action
    return f"{kind} {number} ({(action_id(action) if isinstance(action, list) else '') or name})"


def _step_profiles(action: list) -> tuple:
    """Return the profiles a step belongs to."""
    named = (action_kwargs(action) or {}).get(PROFILES_KEY, PROFILES)
    named = (named,) if isinstance(named, str) else named
    if not isinstance(named, (list, tuple)) or not named or not set(named) <= set(PROFILES):
        raise APITesterException(f"{PROFILES_KEY} must name some of {', '.join(PROFILES)}, not {named!r}")
    return tuple(named)


class _Preparation:
    """Checks one script for one profile and collects what is wrong."""

    def __init__(self, path: str, profile: str) -> None:
        self.path, self.profile = path, profile
        self.problems: List[str] = []
        self._labels: Dict[int, str] = {}  # by id(), so a step keeps its place in the file when it is reordered

    def options(self, document: Any) -> Optional[Options]:
        """Read the options of the profile; a load or a monitor never starts from defaults alone."""
        declared = document.get(EXECUTION_PROFILES_KEY, {}) if isinstance(document, Mapping) else {}
        if not isinstance(declared, Mapping):
            self.problems.append(f"{EXECUTION_PROFILES_KEY} must be an object")
            return None
        unknown = sorted(set(declared) - set(PROFILES))
        if unknown:
            self.problems.append(f"{EXECUTION_PROFILES_KEY}: unknown profile {', '.join(unknown)}")
        if self.profile not in declared and self.profile != FUNCTIONAL:
            self.problems.append(f"{EXECUTION_PROFILES_KEY} has no {self.profile} profile")
            return None
        try:
            return _read_options(self.profile, declared.get(self.profile, {}))
        except APITesterException as error:
            self.problems.append(f"{EXECUTION_PROFILES_KEY}.{self.profile}: {error}")
            return None

    def steps(self, document: Any) -> List[list]:
        """Return the steps of the profile in the order they run; there must be one."""
        chosen = self._select(executor.settings.rules.extract(document), "step")
        if not chosen and not self.problems:
            self.problems.append(f"no step belongs to the {self.profile} profile")
        return chosen

    def teardown(self, document: Any) -> List[list]:
        """Return the teardown steps of the profile in the order they run."""
        try:
            chosen = self._select(teardown_actions(document), TEARDOWN_KEY)
        except APITesterException as error:
            self.problems.append(str(error))
            return []
        if self.profile == LOAD:
            self.problems += [f"{self._labels[id(action)]}: a load test runs no {TEARDOWN_KEY}; "
                              f"name the {PROFILES_KEY} of this step without {LOAD}" for action in chosen]
        return chosen

    def _select(self, actions: List[list], kind: str) -> List[list]:
        chosen, left_out = [], set()
        for number, action in enumerate(actions, start=1):
            self._labels[id(action)] = _label(kind, number, action)
            try:
                self._check_command(action)
                if self.profile in _step_profiles(action):
                    chosen.append(action)
                elif action_id(action):
                    left_out.add(action_id(action))
            except APITesterException as error:
                self.problems.append(f"{self._labels[id(action)]}: {error}")
        for action in chosen:
            for name in left_out.intersection(action_dependencies(action)):
                self.problems.append(f"{self._labels[id(action)]}: depends on {name}, "
                                     f"which is not part of the {self.profile} profile")
        return self._ordered(chosen)

    @staticmethod
    def _check_command(action: Any) -> None:
        if not isinstance(action, list) or not action or not isinstance(action[0], str):
            raise APITesterException("is not an action")
        command = executor.registry.resolve(action[0])
        if command is None:
            raise APITesterException("unknown command")
        _check_arguments(command, read_step(strip_runner_metadata(action), command).arguments)

    def _ordered(self, actions: List[list]) -> List[list]:
        try:
            return order_actions(actions)
        except APITesterException as error:
            self.problems.append(str(error))
            return actions

    def load_test(self, actions: List[list], options: LoadOptions) -> Optional[dict]:
        """Convert the steps for LoadDensity."""
        conversion = LoadConversion(options.profile.engine)
        for action in actions:
            conversion.add(action, self._labels[id(action)])
        self.problems += conversion.problems
        if conversion.extracts and options.profile.mode != "sequence":
            self.problems.append("extract needs the sequence mode, because other modes do not keep the order")
        if not conversion.tasks and not self.problems:
            self.problems.append("no request to put under load")
        return None if self.problems else build_load_test(conversion.tasks, options.profile)


def prepare_run(path: str, profile: str) -> PreparedRun:
    """
    Check the script at ``path`` for ``profile`` without sending a request.

    :raises APIProfileException: with every problem found.
    """
    if profile not in PROFILES:
        raise APIProfileException([f"unknown profile {profile!r}; expected one of {', '.join(PROFILES)}"])
    document = read_action_json(path)
    preparation = _Preparation(path, profile)
    options = preparation.options(document)
    actions, teardown = preparation.steps(document), preparation.teardown(document)
    load_test = preparation.load_test(actions, options) if isinstance(options, LoadOptions) else None
    if options is None or preparation.problems:
        raise APIProfileException(preparation.problems)
    return PreparedRun(path, profile, actions, options, load_test, teardown)


def declared_profiles(path: str) -> List[str]:
    """Return the profiles the script at ``path`` can be asked to run: functional, and those it declares."""
    document = read_action_json(path)
    declared = document.get(EXECUTION_PROFILES_KEY) if isinstance(document, Mapping) else None
    named = set(declared) if isinstance(declared, Mapping) else set()
    return [profile for profile in PROFILES if profile == FUNCTIONAL or profile in named]
