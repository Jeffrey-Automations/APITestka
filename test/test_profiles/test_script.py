"""A script is checked for one profile before anything is sent."""
import json

import pytest

from je_api_testka.profiles import declared_profiles, prepare_run
from je_api_testka.profiles.script import FunctionalOptions, SyntheticOptions
from je_api_testka.utils.exception.exceptions import APIProfileException

STEP = ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.invalid/", "id": "home"}]
REPORT = ["AT_generate_json_report", {"json_file_name": "out", "profiles": "functional"}]
LOAD = {"user_count": 2, "spawn_rate": 1, "test_time": 3, "sla": {"max_failure_rate": 0}}


@pytest.fixture
def script(tmp_path):
    def _write(actions, profiles=None):
        document = {"api_testka": actions}
        if profiles is not None:
            document["execution_profiles"] = profiles
        path = tmp_path / "script.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        return str(path)
    return _write


def _problems(path, profile):
    with pytest.raises(APIProfileException) as caught:
        prepare_run(path, profile)
    return caught.value.problems


def test_one_script_is_prepared_for_every_profile(script):
    path = script([REPORT, STEP], {"load": {**LOAD, "engine": "asyncio"}, "synthetic": {"interval_seconds": 5}})
    assert declared_profiles(path) == ["functional", "load", "synthetic"]
    functional, load, synthetic = (prepare_run(path, name) for name in declared_profiles(path))
    assert functional.actions == [REPORT, STEP]
    assert functional.options == FunctionalOptions(workers=1)
    assert synthetic.actions == load.actions == [STEP]
    assert synthetic.options == SyntheticOptions(interval_seconds=5, failure_threshold=2, recovery_threshold=1)
    start = load.load_test["load_density"][0][1]
    assert (start["engine"], start["user_count"], start["tasks"]["tasks"][0]["name"]) == ("asyncio", 2, "home")
    assert load.options.thresholds.max_failure_rate == 0


def test_plain_action_file_runs_functionally_only(tmp_path):
    path = tmp_path / "plain.json"
    path.write_text(json.dumps([STEP]), encoding="utf-8")
    assert declared_profiles(str(path)) == ["functional"]
    assert prepare_run(str(path), "functional").actions == [STEP]
    assert _problems(str(path), "load") == ["execution_profiles has no load profile"]


def test_teardown_steps_belong_to_profiles_too(tmp_path):
    clean = ["AT_test_api_method", {"http_method": "delete", "test_url": "https://api.invalid/a"}]
    path = tmp_path / "script.json"

    def write(*teardown):
        path.write_text(json.dumps({"api_testka": [STEP], "teardown": list(teardown),
                                    "execution_profiles": {"load": LOAD}}), encoding="utf-8")
        return str(path)

    assert prepare_run(write(clean), "functional").teardown == [clean]
    assert _problems(write(clean), "load") == [
        "teardown 1 (AT_test_api_method): a load test runs no teardown; name the profiles of this step without load"]
    named = [clean[0], {**clean[1], "profiles": ["functional", "synthetic"]}]
    assert prepare_run(write(named), "load").teardown == []
    assert prepare_run(write(named), "functional").teardown == [named]
    assert _problems(write(["AT_no_such_command"]), "functional") == [
        "teardown 1 (AT_no_such_command): unknown command"]
    path.write_text(json.dumps({"api_testka": [STEP], "teardown": {}}), encoding="utf-8")
    assert _problems(str(path), "functional") == ["teardown must be a list of actions"]


def test_steps_run_in_the_order_of_their_dependencies(script):
    late = ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.invalid/b", "depends_on": ["home"]}]
    prepared = prepare_run(script([late, STEP], {"load": LOAD}), "load")
    names = [task["name"] for task in prepared.load_test["load_density"][0][1]["tasks"]["tasks"]]
    assert names == ["home", "GET /b"]


def test_every_problem_is_reported_with_its_place_in_the_file(script):
    left_out = ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.invalid/", "id": "setup",
                                       "profiles": ["functional"]}]
    needs_it = ["AT_test_api_method", {"http_method": "get", "test_url": "https://api.invalid/", "id": "late",
                                       "depends_on": ["setup"], "retry": 2}]
    problems = _problems(script([left_out, ["AT_nothing"], needs_it, "text"], {"load": LOAD, "smoke": {}}), "load")
    assert problems[0] == "execution_profiles: unknown profile smoke"
    assert problems[1] == "step 2 (AT_nothing): unknown command"
    assert problems[2] == "step 4 (text): is not an action"
    assert problems[3] == "step 3 (late): depends on setup, which is not part of the load profile"
    assert problems[4].startswith("step 3 (late): retry has no counterpart")
    assert len(problems) == 5


@pytest.mark.parametrize("profile,options", [
    ("functional", {"workers": 0}), ("functional", {"users": 1}), ("functional", []),
    ("load", {"user_count": 0}), ("load", {"engine": "threads"}), ("load", {"sla": {"max_p95_ms": "200"}}),
    ("load", {"sla": {"p95": 1}}), ("synthetic", {"interval_seconds": 0}), ("synthetic", {"failure_threshold": True}),
])
def test_wrong_options_are_a_problem(script, profile, options):
    problems = _problems(script([STEP], {profile: options}), profile)
    assert problems[0].startswith(f"execution_profiles.{profile}: ")


@pytest.mark.parametrize("marker", [[], ["smoke"], 3])
def test_wrong_step_marker_is_a_problem(script, marker):
    step = [STEP[0], {**STEP[1], "profiles": marker}]
    assert "profiles must name some of" in _problems(script([step]), "functional")[0]


@pytest.mark.parametrize("step,reason", [
    (["AT_generate_html_report", {"html_name": "a"}], "unexpected keyword argument 'html_name'"),
    (["AT_test_api_method", {"http_method": "get"}], "missing a required argument: 'test_url'"),
    (["AT_test_api_method", ["get"]], "missing a required argument: 'test_url'"),
    (["AT_test_api_method", {**STEP[1], "extract": []}], "extract must be an object"),
])
def test_call_that_cannot_work_is_a_problem(script, step, reason):
    problems = _problems(script([step]), "functional")
    assert len(problems) == 1
    assert reason in problems[0]


def test_profile_without_a_step_is_a_problem(script):
    path = script([REPORT], {"synthetic": {}, "load": LOAD})
    assert _problems(path, "synthetic") == ["no step belongs to the synthetic profile"]
    assert _problems(path, "load") == ["no step belongs to the load profile"]


def test_weighted_load_cannot_extract(script):
    step = [STEP[0], {**STEP[1], "extract": {"id": "json.id"}}]
    problems = _problems(script([step], {"load": {**LOAD, "mode": "weighted", "engine": "asyncio"}}), "load")
    assert problems == ["extract needs the sequence mode, because other modes do not keep the order"]


def test_unknown_profile_name_is_refused(script):
    assert "unknown profile 'smoke'" in _problems(script([STEP]), "smoke")[0]
