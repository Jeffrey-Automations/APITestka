"""Smoke test that the apitestka pytest plugin fixtures are importable."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from je_api_testka import test_api_method_requests as requests_request

PLUGIN = "je_api_testka.pytest_plugin.plugin"
ROOT = str(Path(__file__).parents[2])


def test_record_fixture_clears(apitestka_record):
    apitestka_record.test_record_list.append({"x": 1})
    assert apitestka_record.test_record_list


def test_record_fixture_was_cleaned_between_tests(apitestka_record):
    """Previous test left an entry; this fixture's teardown should have wiped it."""
    assert apitestka_record.test_record_list == []


def test_clean_record_fixture(apitestka_clean_record):
    """Fixture exists and yields without raising."""
    assert apitestka_clean_record is None


def test_mock_server_fixture_serves_at_once(apitestka_mock_server):
    apitestka_mock_server.add_router({"/": lambda: "mine"}, methods=["GET"])
    url = f"http://{apitestka_mock_server.host}:{apitestka_mock_server.port}/"
    result = requests_request("get", url, result_check_dict={"status_code": 200, "text": "mine"})
    assert result is not None


@pytest.fixture
def run_pytest(pytester, monkeypatch):
    """Run pytest in its own process, with this checkout's plugin."""
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(filter(None, [ROOT, os.environ.get("PYTHONPATH")])))
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")

    def _run(*arguments):
        return pytester.runpytest_subprocess("-p", PLUGIN, "-p", "no:cacheprovider", *arguments)

    return _run


def _action_file(pytester, name, actions):
    (pytester.path / f"{name}.apitestka.json").write_text(json.dumps(actions), encoding="utf-8")


def _get(url, **options):
    return ["AT_test_api_method", {"http_method": "get", "test_url": url, **options}]


def test_imported_request_functions_are_no_tests(pytester, run_pytest, mock_url):
    """pytest took ``test_api_method_requests`` for a test and failed on its ``http_method`` parameter."""
    pytester.makepyfile(f"""
        from je_api_testka import test_api_method_httpx, test_api_method_requests

        def test_health(apitestka_record):
            test_api_method_requests("get", "{mock_url}/get", result_check_dict={{"status_code": 200}})
            assert not apitestka_record.error_record_list
    """)
    run_pytest().assert_outcomes(passed=1)


def test_action_files_are_tests(pytester, run_pytest, mock_url):
    _action_file(pytester, "good", {"api_testka": [_get(f"{mock_url}/get")]})
    _action_file(pytester, "bad", [_get(f"{mock_url}/status/500?token=hush-hush"), ["AT_no_such_command"],
                                   _get(f"{mock_url}/get")])
    _action_file(pytester, "empty", {"api_testka": []})
    (pytester.path / "broken.apitestka.json").write_text("{", encoding="utf-8")
    (pytester.path / "other.json").write_text("{", encoding="utf-8")
    result = run_pytest("-v")
    result.assert_outcomes(passed=1, failed=3)
    output = result.stdout.str()
    assert "good.apitestka.json::good PASSED" in output
    result.stdout.fnmatch_lines(["*action file bad.apitestka.json*", "*GET http*/status/500*: *500*"])
    assert "AT_no_such_command" in output
    assert "hush-hush" not in output
    assert "Traceback" not in output


def test_files_do_not_see_each_other(pytester, run_pytest, mock_url):
    _action_file(pytester, "a", [["AT_set_variable", {"name": "path", "value": "get"}],
                                 _get(mock_url + "/{{path}}")])
    _action_file(pytester, "b", [_get(mock_url + "/{{path}}")])
    result = run_pytest()
    result.assert_outcomes(passed=1, failed=1)
    result.stdout.fnmatch_lines(["*path*not defined*"])


def test_profiles_come_from_the_ini_file_and_the_command_line(pytester, run_pytest, mock_url):
    (pytester.path / "envs").mkdir()
    for name, values in (("base", {"base": "http://nowhere.invalid", "path": "get"}), ("local", {"base": mock_url})):
        (pytester.path / "envs" / f"{name}.json").write_text(json.dumps(values), encoding="utf-8")
    pytester.makeini("[pytest]\napitestka_env = envs/base.json")
    _action_file(pytester, "a", [_get("{{base}}/{{path}}")])
    run_pytest("--apitestka-env", "envs/local.json").assert_outcomes(passed=1)
    result = run_pytest("--apitestka-env", "envs/missing.json")
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*missing.json*"])


def test_the_installed_entry_point_names_the_plugin():
    tomllib = pytest.importorskip("tomllib")
    project = tomllib.loads((Path(ROOT) / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["entry-points"]["pytest11"] == {"apitestka": PLUGIN}
