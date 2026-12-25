"""Reports mask what goes by a credential's name, and hold a record of every protocol."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from je_api_testka import execute_action, set_report_masking
from je_api_testka.cli.cli_main import main
from je_api_testka.utils.generate_report.allure_report import generate_allure_report
from je_api_testka.utils.generate_report.html_report_generate import generate_html_report
from je_api_testka.utils.generate_report.json_report import generate_json, generate_json_report
from je_api_testka.utils.generate_report.junit_report import generate_junit_report
from je_api_testka.utils.generate_report.markdown_report import generate_markdown_report, render_markdown
from je_api_testka.utils.generate_report.report_records import failure_records
from je_api_testka.utils.generate_report.xml_report import generate_xml_report
from je_api_testka.utils.logging.redaction import REDACTED, mask_secrets
from je_api_testka.utils.test_record.test_record_class import test_record_instance

HIDDEN = "hush-hush"  # NOSONAR S2068 - test data


@pytest.fixture(autouse=True)
def clean(clean_test_records):
    yield
    set_report_masking(True)


@pytest.mark.parametrize("value, kept", [
    ({"user": "ann", "password": HIDDEN}, "ann"),
    ({"credentials": {"key": HIDDEN, "ids": [HIDDEN]}}, "credentials"),
    ({"Authorization": f"Basic {HIDDEN}", "Accept": "text/html"}, "text/html"),
    (json.dumps({"access_token": HIDDEN, "expires_in": 60}), "60"),
    (json.dumps({"log": json.dumps({"password": HIDDEN, "user": "ann"})}), "ann"),
    (f'{{"user": "ann", "password": "{HIDDEN}', "ann"),  # cut off, so not JSON
    (f"{{'user': 'ann', 'client_secret': '{HIDDEN}'}}", "ann"),
    (f"user=ann&password={HIDDEN}&page=2", "page=2"),
    (f'<Login><Password Type="text">{HIDDEN}</Password><User>ann</User></Login>', "<User>ann</User>"),
    (f"<ns:apiKey><![CDATA[{HIDDEN}]]></ns:apiKey>", "</ns:apiKey>"),
    (f"json.access_token: value should be other but value was {HIDDEN}", "json.access_token"),
    (f"Bearer {HIDDEN}-{HIDDEN}-{HIDDEN}", "Bearer"),
    (f"https://ann:{HIDDEN}@api.invalid/x", "ann"),
])
def test_a_secret_is_masked_wherever_it_has_a_name(value, kept):
    masked = str(mask_secrets(value))
    assert HIDDEN not in masked
    assert REDACTED in masked
    assert kept in masked
    if isinstance(value, str):
        assert mask_secrets(value.encode()) == mask_secrets(value).encode()


@pytest.mark.parametrize("value", [
    '{ "plan":  "Basic subscription", "total_tokens": 12 }', "Basic information about bearer bonds",
    {"password": None, "token": "", "has_token": True, "total_tokens": 12}, b"\xff\xfe", 5, None,
    "<p>Your password is safe</p>",
])
def test_what_is_not_a_secret_is_kept_as_it_is(value):
    assert mask_secrets(value) == value


@pytest.mark.parametrize("credential", ["Bearer tok-123456", "bearer 0f3a", "Basic YW5uOnNlY3JldA==",
                                        "Bearer " + "abcDEF" * 4])
def test_a_credential_is_known_by_its_scheme_under_any_name(credential):
    scheme, value = credential.split(" ")
    for text in (credential, json.dumps({"auth": credential, "id": 1}), f"sent {credential}, got 401"):
        masked = mask_secrets(text)
        assert value not in masked
        assert f"{scheme} {REDACTED}" in masked


@pytest.mark.parametrize("text", ["Basic plan", "basic auth", "Basic 2.0", "bearer bonds", "Bearer token",
                                  "a basic Pythonic way"])
def test_prose_after_a_scheme_name_is_kept(text):
    assert mask_secrets({"note": text}) == {"note": text}


def test_a_number_is_masked_under_a_password():
    assert mask_secrets({"password": 123456}) == {"password": REDACTED}


@pytest.mark.parametrize("text", ["a" * 2_000_000, "token" * 200_000, "<" * 500_000, '"token' * 100_000,
                                  "Basic " + "YW5u" * 500_000, "bearer " * 300_000])
def test_a_large_body_is_masked_quickly(text):
    started = time.perf_counter()
    mask_secrets(text)
    assert time.perf_counter() - started < 15


def test_json_nested_too_deeply_is_not_shown():
    assert mask_secrets("[" * 100_000 + "]" * 100_000) in (REDACTED, "[" * 100_000 + "]" * 100_000)


def _login(mock_url, checks):
    return ["AT_test_api_method", {
        "http_method": "post", "test_url": f"{mock_url}/post?token={HIDDEN}", "headers": {"X-Api-Key": HIDDEN},
        "json": {"user": "ann", "password": HIDDEN}, "result_check_dict": checks}]


def _write_all(folder: Path) -> str:
    """Write every kind of report and return all they hold."""
    generate_html_report(str(folder / "r"))
    generate_json_report(str(folder / "r"))
    generate_xml_report(str(folder / "r"))
    generate_junit_report(str(folder / "junit.xml"))
    generate_markdown_report(str(folder / "r.md"))
    generate_allure_report(str(folder / "allure"))
    return "\n".join(path.read_text(encoding="utf-8") for path in folder.rglob("*") if path.is_file())


def test_no_report_holds_a_secret(mock_url, tmp_path):
    execute_action([_login(mock_url, {"status_code": 200}), _login(mock_url, {"json.json.password": "other"})])
    assert (len(test_record_instance.test_record_list), len(test_record_instance.error_record_list)) == (1, 1)
    written = _write_all(tmp_path)
    assert HIDDEN not in written
    assert "ann" in written
    assert HIDDEN in str(test_record_instance.test_record_list), "the record itself is not changed"


def test_masking_can_be_switched_off(mock_url, tmp_path):
    execute_action([_login(mock_url, {"status_code": 200})])
    set_report_masking(False)
    assert HIDDEN in _write_all(tmp_path)


@pytest.mark.parametrize("option, shown", [([], False), (["--show-secrets"], True)])
def test_show_secrets_option(mock_url, tmp_path, option, shown):
    actions = tmp_path / "a.json"
    actions.write_text(json.dumps([_login(mock_url, {"status_code": 200})]), encoding="utf-8")
    assert main(["run", str(actions), "--report", f"html:{tmp_path / 'r.html'}", *option]) == 0
    assert (HIDDEN in (tmp_path / "r.html").read_text(encoding="utf-8")) is shown
    generate_html_report(str(tmp_path / "later"))
    assert HIDDEN not in (tmp_path / "later.html").read_text(encoding="utf-8")


def test_a_failed_check_does_not_print_the_secret(mock_url, tmp_path, capsys):
    actions = tmp_path / "a.json"
    actions.write_text(json.dumps([_login(mock_url, {"json.json.password": "other"})]), encoding="utf-8")
    assert main(["run", str(actions)]) == 1
    output = "".join(capsys.readouterr())
    assert "json.json.password" in output
    assert HIDDEN not in output


OTHER_PROTOCOLS = [
    {"url": "http://h.invalid/events", "events": [{"data": "one"}]},
    {"url": "grpc://h.invalid:1/a.B/C", "request_method": "GRPC", "status_code": "OK", "content": [b"1", b"2"]},
    {"request_url": "http://h.invalid/png", "request_method": "GET", "status_code": 200, "content": b"\xff\xfe"},
]


def test_every_report_takes_every_protocol(tmp_path):
    test_record_instance.test_record_list.extend(OTHER_PROTOCOLS)
    test_record_instance.error_record_list.append([{"url": "ws://h.invalid/chat"}, "ConnectionError()"])
    written = _write_all(tmp_path)
    assert "success_1" not in written
    assert "failure_1" not in written
    junit = (tmp_path / "junit.xml").read_text(encoding="utf-8")
    for record in OTHER_PROTOCOLS:
        assert (record.get("request_url") or record["url"]) in junit
    assert "ws://h.invalid/chat" in junit
    assert generate_json()[0]["Success_Test2"]["content"] == "1\n2"
    assert "| GRPC | grpc://h.invalid:1/a.B/C | OK |" in render_markdown()


def test_a_markdown_cell_stays_in_its_row():
    test_record_instance.error_record_list.append([{"http_method": "get", "test_url": "http://h/?a|b"}, "one\ntwo | 3"])
    assert "| get | http://h/?a\\|b | one two \\| 3 |" in render_markdown()


def test_a_record_without_a_request_is_reported():
    test_record_instance.error_record_list.append(["not a request"])
    assert failure_records() == [({"test_url": "?", "http_method": "?"}, "")]


@pytest.mark.parametrize("kind", ["html", "json", "xml", "junit", "markdown"])
def test_a_report_that_cannot_be_written_fails_the_run(mock_url, tmp_path, capsys, kind):
    actions = tmp_path / "a.json"
    actions.write_text(json.dumps([["AT_test_api_method", {"http_method": "get", "test_url": f"{mock_url}/get"}]]),
                       encoding="utf-8")
    assert main(["run", str(actions), "--report", f"{kind}:{tmp_path / 'missing' / 'r'}"]) == 1
    assert "was not written" in capsys.readouterr().err
