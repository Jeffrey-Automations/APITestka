"""Choosing, ordering and batching the actions of a file."""
from __future__ import annotations

import pytest

from je_api_testka.runner.suite import SuiteOptions, parallel_batches, run_suite, select_actions


def _is_request(name):
    return name == "AT_get"


def _action(identifier, command="AT_get", **options):
    return [command, {"id": identifier, **options}]


def _ids(actions):
    return [action[1]["id"] for action in actions]


LOGIN = _action("login", extract={"token": "json.token"})
USER = _action("user", tags=["smoke"], depends_on=["login"])
ADMIN = _action("admin", tags=["slow"], url="{{token}}")


def test_a_tag_brings_in_what_the_action_depends_on():
    assert _ids(select_actions([ADMIN, LOGIN, USER], ["smoke"])) == ["login", "user"]


def test_no_tag_selects_everything():
    assert len(select_actions([ADMIN, LOGIN, USER], [])) == 3


def test_untagged_actions_on_request():
    assert _ids(select_actions([ADMIN, LOGIN, USER], ["slow"], include_untagged=True)) == ["admin", "login"]


@pytest.mark.parametrize("depends_on", ["login", ["login"]])
def test_depends_on_takes_a_name_or_a_list(depends_on):
    batches = parallel_batches([LOGIN, _action("user", depends_on=depends_on)], _is_request)
    assert [_ids(batch) for batch in batches] == [["login"], ["user"]]


def test_a_request_waits_for_the_variables_it_uses():
    batches = parallel_batches([LOGIN, _action("other"), ADMIN, USER], _is_request)
    assert [_ids(batch) for batch in batches] == [["login", "other"], ["admin", "user"]]


def test_other_commands_run_alone_in_their_place():
    actions = [_action("env", "AT_load"), _action("a"), _action("b"), _action("report", "AT_report"), _action("c")]
    assert [_ids(batch) for batch in parallel_batches(actions, _is_request)] == [["env"], ["a", "b"], ["report"], ["c"]]


@pytest.mark.parametrize("workers", [1, 4])
def test_run_suite_runs_each_selected_action_once(workers):
    seen = []

    def _run(actions):
        seen.extend(action[1].get("n") for action in actions)

    actions = [["AT_get", {"n": number}] for number in range(6)]
    assert run_suite(actions, SuiteOptions(workers=workers), _run, _is_request) == 6
    assert sorted(seen) == list(range(6))


def test_run_suite_with_nothing_selected():
    assert run_suite([LOGIN], SuiteOptions(tags=("none",)), pytest.fail, _is_request) == 0
