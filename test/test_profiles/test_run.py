"""Running a prepared script: judged by what failed, repeated by a monitor."""
import json
import sys
from types import ModuleType, SimpleNamespace

import pytest

from je_api_testka.cli.cli_main import main
from je_api_testka.data.variable_store import variable_store
from je_api_testka.integrations.load_density_runner import LoadRunResult
from je_api_testka.profiles import monitor, prepare_run, run, run_functional, run_load
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.test_record.test_record_class import test_record_instance


class StandInMonitor:
    """The part of WebRunner's ``SyntheticMonitor`` the synthetic profile uses, for a machine without it."""

    def __init__(self, alert_sink):
        self._sink, self._failures, self._status = alert_sink, 0, None

    def register(self, name, check, failure_threshold=1, recovery_threshold=1):
        self._name, self._check, self._threshold = name, check, failure_threshold

    def tick_once(self):
        error = None
        try:
            self._check()
            self._failures = 0
        except Exception as raised:  # noqa: BLE001 - WebRunner counts whatever a check raises
            error = repr(raised)
            self._failures += 1
        status = "red" if self._failures >= self._threshold else "green"
        if self._status not in (None, status):
            self._sink({"event": "synthetic.transition", "current": status, "error": error})
        self._status = status
        outcome = {"name": self._name, "status": status, "error": error}
        return [SimpleNamespace(to_dict=lambda: outcome)]


@pytest.fixture
def web_runner(monkeypatch):
    module = ModuleType("je_web_runner.utils.synthetic_monitoring")
    module.SyntheticMonitor = StandInMonitor
    for name in ("je_web_runner", "je_web_runner.utils"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, module.__name__, module)


@pytest.fixture
def script(tmp_path, mock_url):
    def _write(status=200, profiles=None):
        path = tmp_path / "script.json"
        path.write_text(json.dumps({
            "api_testka": [["AT_test_api_method", {
                "http_method": "get", "test_url": f"{mock_url}/get", "timeout": 30,
                "result_check_dict": {"status_code": status}, "extract": {"seen": "status_code"}}]],
            "execution_profiles": profiles or {}}), encoding="utf-8")
        return str(path)
    return _write


def test_functional_run_passes_and_fails_by_its_checks(script):
    passed = run_functional(prepare_run(script(200), "functional"))
    assert (passed.ok, passed.problems, passed.summary) == (True, [], {"steps": 1, "failed": 0})
    failed = run_functional(prepare_run(script(201), "functional"))
    assert not failed.ok
    assert "status_code" in failed.problems[0]


def test_functional_run_tears_down_even_after_a_failure(tmp_path, mock_url):
    path = tmp_path / "script.json"
    path.write_text(json.dumps({
        "api_testka": [["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/get",
                                               "result_check_dict": {"status_code": 201}}]],
        "teardown": [["AT_set_variable", {"name": "torn_down", "value": "yes"}],
                     ["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/get",
                                             "result_check_dict": {"status_code": 202}}]]}), encoding="utf-8")
    try:
        result = run_functional(prepare_run(str(path), "functional"))
        assert variable_store.get("torn_down") == "yes"
    finally:
        variable_store.clear()
    assert (result.ok, result.summary) == (False, {"steps": 1, "failed": 2})


def test_monitor_alerts_after_the_threshold_and_on_recovery(script, web_runner, monkeypatch):
    prepared = prepare_run(script(200, {"synthetic": {"interval_seconds": 7, "failure_threshold": 2}}), "synthetic")
    real, outcomes = run.run_functional, iter([None, "down", "down", None])

    def flaky(target):
        result = real(target)
        problem = next(outcomes)
        result.problems.extend([problem] if problem else [])
        return result

    monkeypatch.setattr(run, "run_functional", flaky)
    alerts, pauses = [], []
    results = list(monitor(prepared, alerts.append, iterations=4, sleep=pauses.append))
    assert [result["status"] for result in results] == ["green", "green", "red", "green"]
    assert [alert["current"] for alert in alerts] == ["red", "green"]
    assert "down" in alerts[0]["error"]
    assert pauses == [7, 7, 7]


def test_repeated_checks_leave_no_records_or_variables(script, web_runner):
    prepared = prepare_run(script(200, {"synthetic": {}}), "synthetic")
    assert len(list(monitor(prepared, print, iterations=3, sleep=lambda _seconds: None))) == 3
    assert test_record_instance.test_record_list == []
    assert variable_store.get("seen") is None


def test_monitor_without_web_runner_says_what_to_install(script, monkeypatch):
    monkeypatch.setitem(sys.modules, "je_web_runner", None)
    prepared = prepare_run(script(200, {"synthetic": {}}), "synthetic")
    with pytest.raises(APITesterException, match="pip install je_web_runner"):
        next(monitor(prepared, print))


def test_load_run_hands_over_the_converted_steps(script, monkeypatch):
    seen = {}

    def fake_run(load_test, thresholds, python=None, work_dir=None):
        seen.update(load_test=load_test, limit=thresholds.max_p95_ms, python=python, work_dir=work_dir)
        return LoadRunResult(0, summary={"totals": {"requests": 3}}, problems=["p95 latency is too high"])

    monkeypatch.setattr(run, "run_load_test", fake_run)
    prepared = prepare_run(script(200, {"load": {"test_time": 1, "sla": {"max_p95_ms": 9}}}), "load")
    result = run_load(prepared, python="py", work_dir="work")
    assert result.to_dict() == {"profile": "load", "ok": False, "problems": ["p95 latency is too high"],
                                "summary": {"totals": {"requests": 3}}}
    assert seen == {"load_test": prepared.load_test, "limit": 9, "python": "py", "work_dir": "work"}


def test_cli_exit_status_tells_passed_failed_and_unusable(script, web_runner, capsys):
    assert main(["profile", "functional", script(200), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    assert main(["profile", "functional", script(201)]) == 1
    assert "functional: failed" in capsys.readouterr().out
    assert main(["profile", "load", script(200)]) == 2
    assert "has no load profile" in capsys.readouterr().err
    assert main(["profile", "functional", "missing.json"]) == 2


def test_cli_monitor_prints_one_json_line_per_event(script, web_runner, capsys):
    path = script(201, {"synthetic": {"interval_seconds": 0.01, "failure_threshold": 2}})
    assert main(["profile", "synthetic", path, "--iterations", "2"]) == 1
    events = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [event["event"] for event in events] == ["synthetic.result", "synthetic.transition", "synthetic.result"]


def test_cli_check_reports_every_declared_profile(script, capsys):
    path = script(200, {"synthetic": {}, "load": {"mode": "weighted"}})
    assert main(["profile", "check", path, "--var", "unused=1"]) == 2
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "functional: ok"
    assert lines[1].startswith("load: extract needs the sequence mode")
    assert lines[2] == "synthetic: ok"
