"""The options of ``apitestka run``."""
from __future__ import annotations

import json
import socket
import xml.etree.ElementTree as ElementTree  # nosec B405 - reads a report this test wrote

import pytest

from je_api_testka import test_record_instance as record
from je_api_testka.cli.cli_main import main
from je_api_testka.data.variable_store import variable_store
from je_api_testka.utils.executor.action_executor import executor
from je_api_testka.utils.package_manager.package_manager_class import package_manager


@pytest.fixture(autouse=True)
def clean_state():
    variable_store.clear()
    allowed = set(package_manager.allowed_packages)
    commands = dict(executor.event_dict)
    yield
    variable_store.clear()
    package_manager.allowed_packages = allowed
    executor.event_dict = commands


def _write(path, content):
    path.write_text(json.dumps(content), encoding="utf-8")
    return str(path)


def _get(path, **options):
    return ["AT_test_api_method", {"http_method": "get", "test_url": f"{{{{base}}}}{path}", **options}]


@pytest.fixture
def actions(tmp_path):
    return _write(tmp_path / "actions.json", {"api_testka": [
        _get("/get", id="first", extract={"seen": "status_code"}),
        _get("/status/{{seen}}", tags=["smoke"], depends_on=["first"]),
        _get("/status/500", tags=["broken"]),
    ]})


def test_profile_variables_and_overrides(tmp_path, actions, mock_url, monkeypatch):
    monkeypatch.setenv("APITESTKA_TEST_TOKEN", "from-the-environment")
    profile = _write(tmp_path / "dev.json", {"base": "http://wrong.invalid", "token": {"$env": "APITESTKA_TEST_TOKEN"}})
    assert main(["run", actions, "--env", profile, "--var", f"base={mock_url}", "--tag", "smoke"]) == 0
    assert [entry["status_code"] for entry in record.test_record_list] == [200, 200]
    assert variable_store.get("token") == "from-the-environment"


def test_a_profile_that_needs_an_unset_variable(tmp_path, actions, capsys):
    profile = _write(tmp_path / "dev.json", {"token": {"$env": "APITESTKA_TEST_NOT_SET"}})
    assert main(["run", actions, "--env", profile]) == 2
    assert "APITESTKA_TEST_NOT_SET" in capsys.readouterr().err


def test_failures_are_listed_on_stderr(actions, mock_url, capsys):
    assert main(["run", actions, "--var", f"base={mock_url}"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert [line for line in captured.err.splitlines() if "FAILED" in line and "/status/500" in line]


def test_a_failure_is_listed_and_counted_once(actions, capsys):
    assert main(["run", actions, "--tag", "broken"]) == 1
    failed = [line for line in capsys.readouterr().err.splitlines() if line.startswith("apitestka run: FAILED")]
    assert len(failed) == 1
    assert "variable base is not defined" in failed[0]


def test_an_unknown_tag_is_a_usage_error(actions, capsys):
    assert main(["run", actions, "--tag", "nope"]) == 2
    assert "no action has a tag of nope" in capsys.readouterr().err


def test_a_missing_path(tmp_path, capsys):
    assert main(["run", str(tmp_path / "absent.json")]) == 2
    assert "path not found" in capsys.readouterr().err


def test_parallel_keeps_the_order_that_matters(actions, mock_url):
    assert main(["run", actions, "--var", f"base={mock_url}", "--parallel", "4", "--tag", "smoke"]) == 0
    assert len(record.test_record_list) == 2


def test_every_report_format(tmp_path, actions, mock_url):
    out = tmp_path / "out"
    out.mkdir()
    reports = {"html": "r.html", "json": "r.json", "xml": "r.xml", "junit": "junit.xml", "markdown": "r.md",
               "allure": "allure"}
    options = [part for kind, name in reports.items() for part in ("--report", f"{kind}:{out / name}")]
    assert main(["run", actions, "--var", f"base={mock_url}", *options]) == 1
    names = {path.name for path in out.iterdir()}
    assert {"r.html", "r_success.json", "r_failure.json", "junit.xml", "r.md", "allure"} <= names
    suite = ElementTree.parse(out / "junit.xml").getroot()  # nosec B314
    assert (suite.get("tests"), suite.get("failures")) == ("3", "1")


def test_a_request_that_was_never_sent_is_in_the_report(tmp_path, actions):
    report = tmp_path / "junit.xml"
    assert main(["run", actions, "--tag", "broken", "--report", f"junit:{report}"]) == 1
    assert ElementTree.parse(report).getroot().get("failures") == "1"  # nosec B314


def test_a_report_that_cannot_be_written_fails_the_run(tmp_path, capsys):
    path = _write(tmp_path / "a.json", [["AT_fake_word"]])
    assert main(["run", path, "--report", f"html:{tmp_path / 'r'}"]) == 1
    assert "was not written" in capsys.readouterr().err


@pytest.mark.parametrize("allow, status", [([], 1), (["--allow-package", "json"], 0)])
def test_allow_package(tmp_path, allow, status):
    path = _write(tmp_path / "a.json", [["AT_add_package_to_executor", ["json"]], ["json_dumps", [[1]]]])
    assert main(["run", path, *allow]) == status


@pytest.mark.parametrize("option", [["--var", "novalue"], ["--var", "=x"], ["--report", "pdf:x"], ["--report", "html"],
                                    ["--parallel", "0"], ["--parallel", "many"]])
def test_wrong_options_are_refused(actions, option):
    with pytest.raises(SystemExit) as stopped:
        main(["run", actions, *option])
    assert stopped.value.code == 2


def test_a_run_can_be_replayed_without_the_server(tmp_path, mock_url):
    tape = tmp_path / "tape.json"
    port = mock_url.rsplit(":", 1)[1]
    path = _write(tmp_path / "a.json", [_get("/get"), _get("/status/404", result_check_dict={"status_code": 404})])
    base = ["--var", f"base=http://recorded.invalid:{port}"]
    assert main(["run", path, *base, "--dns", "recorded.invalid=127.0.0.1", "--cassette", str(tape)]) == 0
    assert main(["run", path, *base, "--cassette", str(tape), "--cassette-mode", "replay"]) == 0
    assert main(["run", path, *base]) == 1  # neither the override nor the cassette outlives its run


def test_a_cassette_that_cannot_be_read(tmp_path, capsys):
    resolve = socket.getaddrinfo
    tape = tmp_path / "tape.json"
    tape.write_text("{", encoding="utf-8")
    path = _write(tmp_path / "a.json", [["AT_fake_word"]])
    assert main(["run", path, "--dns", "a.invalid=127.0.0.1", "--cassette", str(tape)]) == 2
    assert "cannot read the cassette" in capsys.readouterr().err
    assert socket.getaddrinfo is resolve  # --dns was applied first and must not outlive the run


@pytest.mark.parametrize("value", ["host", "host=", "=127.0.0.1"])
def test_a_wrong_dns_option(tmp_path, value):
    with pytest.raises(SystemExit):
        main(["run", str(tmp_path), "--dns", value])
