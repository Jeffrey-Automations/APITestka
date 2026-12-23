"""Offscreen tests of the pages other than the request page."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from .qt import QtWidgets  # isort: skip

from je_api_testka.gui.pages import environment_page, load_page, records_page  # noqa: E402
from je_api_testka.gui.pages.executor_page import outcome_rows  # noqa: E402
from je_api_testka.gui.pages.openapi_page import generated_tests, spec_check  # noqa: E402
from je_api_testka.gui.pages.trends_page import verdict_rows  # noqa: E402
from je_api_testka.gui.run_model import RunOutcome  # noqa: E402
from je_api_testka.utils.generate_report.latency_trends import EndpointVerdict  # noqa: E402
from je_api_testka.utils.test_record.test_record_class import test_record_instance  # noqa: E402

YES = QtWidgets.QMessageBox.StandardButton.Yes


def _get(url, **options):
    return ["AT_test_api_method", {"http_method": "get", "test_url": url, **options}]


def _column(table, column):
    return [table.item(row, column).text() for row in range(table.rowCount())]


# ---- run tests ----
def test_run_shows_requests_and_failures(widget, settle, mock_url):
    page = widget.pages["page_executor"]
    page.set_actions([_get(f"{mock_url}/get"), _get(f"{mock_url}/status/500")])
    page.run()
    settle(page)
    assert _column(page.results_table, 0) == ["Failed", "Passed"]
    assert page.summary_label.text() == "2 action(s) ran: 1 request(s) passed, 1 failure(s)"
    assert page.summary_label.property("status") == "server-error"


def test_check_lists_mistakes_without_sending(widget, mock_url):
    page = widget.pages["page_executor"]
    page.set_actions([_get(f"{mock_url}/get", result_check_dit={})])
    page.check()
    assert _column(page.results_table, 0) == ["Error"]
    assert "result_check_dict" in page.results_table.item(0, 1).text()
    assert test_record_instance.test_record_list == []


def test_run_options_and_source(widget, tmp_path):
    page = widget.pages["page_executor"]
    page.tags_input.setText("smoke, login,")
    page.workers_spin.setValue(4)
    page.untagged_check.setChecked(True)
    options = page.options()
    assert (options.suite.tags, options.suite.include_untagged, options.suite.workers) == (("smoke", "login"), True, 4)
    assert (options.cassette, options.cassette_mode) == ("", "auto")
    page.file_field.set_path(str(tmp_path / "missing.json"))
    assert "missing.json" in page.source_label.text()
    page.run()
    assert "path not found" in page.notice.label.text()


def test_requests_are_added_to_what_is_in_the_editor(widget):
    page = widget.pages["page_executor"]
    page.add_action(["AT_a"])
    page.add_action(["AT_b"])
    assert json.loads(page.actions_editor.toPlainText()) == [["AT_a"], ["AT_b"]]
    page.set_actions({"api_testka": [["AT_a"]], "teardown": [["AT_c"]]})
    page.add_action(["AT_b"])
    assert json.loads(page.actions_editor.toPlainText()) == {"api_testka": [["AT_a"], ["AT_b"]],
                                                             "teardown": [["AT_c"]]}
    page.actions_editor.setPlainText("{half")
    page.add_action(["AT_b"])
    assert page.actions_editor.toPlainText() == "{half"
    assert page.notice.property("level") == "error"


def test_outcome_rows():
    outcome = RunOutcome(2, [{"request_method": "GET", "request_url": "u", "status_code": 200,
                              "request_time_sec": 0.0126}], ["GET v: Boom"])
    assert outcome_rows(outcome) == [["Failed", "GET v: Boom", "", ""], ["Passed", "GET u", "200", "13"]]


# ---- import ----
def test_import_page_hands_the_result_on(widget, settle, tmp_path):
    page = widget.pages["page_import"]
    collection = {"variable": [{"key": "base", "value": "https://api.invalid"}],
                  "item": [{"name": "r", "request": {"method": "GET", "url": "{{base}}/{{id}}"}}]}
    (tmp_path / "p.json").write_text(json.dumps(collection), encoding="utf-8")
    page.file_field.set_path(str(tmp_path / "p.json"))
    page.convert()
    settle(page)
    assert page.request_list.count() == 1
    assert "id" in page.notice.label.text()
    page._open_request()
    assert widget.current_page() == "page_request"
    assert widget.pages["page_request"].url_input.text() == "{{base}}/{{id}}"
    page.run_button.click()
    assert widget.current_page() == "page_executor"
    assert "{{base}}/{{id}}" in widget.pages["page_executor"].actions_editor.toPlainText()
    page.notice.action_button.click()
    page.notice.action_button.click()
    assert widget.current_page() == "page_environments"
    assert [env.name for env in widget.environments.list_envs()] == ["Imported", "Imported 2"]
    assert widget.environments.values("Imported") == {"base": "https://api.invalid", "id": ""}


def test_import_page_converts_curl_and_says_what_is_wrong(widget):
    page = widget.pages["page_import"]
    assert not page.run_button.isEnabled()
    page.convert()
    assert page.notice.property("level") == "error"
    page.source_tabs.setCurrentWidget(page.curl_input)
    page.curl_input.setPlainText("wget x")
    page.convert()
    assert page.notice.property("level") == "error"
    page.curl_input.setPlainText("curl https://api.invalid/a")
    page.convert()
    assert page.run_button.isEnabled()
    assert "https://api.invalid/a" in page.preview.toPlainText()


# ---- records ----
@pytest.fixture
def records(widget):
    for number, body in enumerate(('{"id": 1}', '{"id": 2}')):
        test_record_instance.test_record_list.append(
            {"request_method": "GET", "request_url": f"https://api.invalid/{number}", "status_code": 200,
             "request_time_sec": 0.0123, "text": body, "headers": {"Authorization": "Bearer hunter2"}})
    test_record_instance.add_failure([{"http_method": "post", "test_url": "https://api.invalid/b"}, "Boom('x')"])
    widget.show_page("page_records")
    return widget.pages["page_records"]


def test_records_are_filtered_searched_and_compared(records):
    assert records.count_label.text() == "2 succeeded · 1 failed"
    assert _column(records.table, 0) == ["Failed", "Passed", "Passed"]
    records.filter_combo.setCurrentIndex(records.filter_combo.findData("failed"))
    assert _column(records.table, 2) == ["https://api.invalid/b"]
    records.filter_combo.setCurrentIndex(0)
    records.search_input.setText("invalid/1")
    assert records.table.rowCount() == 1
    records.search_input.clear()
    records.table.selectRow(1)
    assert '"id": 1' in records.detail_view.toPlainText()
    assert not records.compare_button.isEnabled()
    records.table.setRangeSelected(QtWidgets.QTableWidgetSelectionRange(1, 0, 2, 4), True)
    assert records.compare_button.isEnabled()
    records.compare()
    assert "body.id" in records.detail_view.toPlainText()


def test_secrets_are_shown_only_when_asked_for(records):
    records.table.selectRow(1)
    assert "hunter2" not in records.detail_view.toPlainText()
    records.secrets_check.setChecked(True)
    records.table.selectRow(1)
    assert "hunter2" in records.detail_view.toPlainText()
    records.secrets_check.setChecked(False)
    records.table.selectRow(1)
    assert "hunter2" not in records.detail_view.toPlainText()


@pytest.mark.parametrize("kind", records_page.REPORTS)
def test_every_report_can_be_written_and_opened(records, settle, tmp_path, kind):
    records.report_combo.setCurrentIndex(records.report_combo.findData(kind))
    assert records.report_field.path() == records_page.REPORT_FILES[kind]
    target = tmp_path / records_page.REPORT_FILES[kind]
    records.report_field.set_path(str(target))
    records.write_report()
    settle(records)
    assert records.notice.property("level") == "success", records.notice.label.text()
    shown = records_page.written_report(kind, str(target))
    assert shown.exists()
    assert shown != Path(target.anchor)
    assert not records.notice.action_button.isHidden()


def test_clearing_asks_first(records, monkeypatch):
    answers = [QtWidgets.QMessageBox.StandardButton.No, YES]
    monkeypatch.setattr(QtWidgets.QMessageBox, "question", lambda *_args: answers.pop(0))
    records.ask_to_clear()
    assert records.table.rowCount() == 3
    records.ask_to_clear()
    assert records.table.rowCount() == 0
    assert test_record_instance.test_record_list == []


# ---- environments ----
def test_environments_are_edited_and_used(widget, variables):
    page = widget.pages["page_environments"]
    widget.environments.upsert("staging", {"base": "https://staging.invalid"})
    page.reload("staging")
    assert widget.environment_combo.findData("staging") > 0
    page.toggle_active()
    assert variables.get("base") == "https://staging.invalid"
    assert widget.environment_combo.currentData() == "staging"
    page.values_table.set_pairs({"base": "https://other.invalid"})
    assert variables.get("base") == "https://other.invalid"
    page.toggle_active()
    assert variables.snapshot() == {}
    assert widget.environment_combo.currentData() == ""


def test_the_sidebar_picks_the_environment(widget, variables):
    widget.environments.upsert("a", {"x": "1"})
    widget.environments.upsert("broken", {"y": {"$env": "APITESTKA_TEST_NOT_SET"}})
    widget.pages["page_environments"].reload()
    combo = widget.environment_combo
    combo.setCurrentIndex(combo.findData("a"))
    combo.activated.emit(combo.currentIndex())
    assert variables.get("x") == "1"
    combo.setCurrentIndex(combo.findData("broken"))
    combo.activated.emit(combo.currentIndex())
    assert "APITESTKA_TEST_NOT_SET" in widget.pages["page_request"].notice.label.text()
    assert combo.currentData() == "a"
    combo.setCurrentIndex(0)
    combo.activated.emit(0)
    assert variables.snapshot() == {}


def test_new_rename_delete_import_export(widget, monkeypatch, tmp_path):
    page = widget.pages["page_environments"]
    names = [("dev", True), ("dev", True), ("local", True), ("", False)]
    monkeypatch.setattr(environment_page.QInputDialog, "getText", lambda *_args, **_options: names.pop(0))
    page._new()
    page._new()
    assert "dev" in page.notice.label.text()
    assert page.env_list.count() == 1
    page._rename()
    page._new()
    assert [env.name for env in widget.environments.list_envs()] == ["local"]
    target = tmp_path / "local.json"
    monkeypatch.setattr(environment_page.QFileDialog, "getSaveFileName", lambda *_args: (str(target), ""))
    page._export()
    assert json.loads(target.read_text(encoding="utf-8")) == {}
    monkeypatch.setattr(environment_page.QMessageBox, "question", lambda *_args: YES)
    page._delete()
    assert page.env_list.count() == 0
    assert not page.activate_button.isEnabled()
    page.import_file(str(target))
    assert page.env_list.count() == 1
    page.import_file(str(tmp_path / "missing.json"))
    assert page.notice.property("level") == "error"


# ---- the others ----
def test_openapi_page_offers_the_missing_tests(widget, settle, tmp_path):
    spec = tmp_path / "openapi.json"
    spec.write_text(json.dumps({"openapi": "3.0.0", "servers": [{"url": "https://api.invalid"}],
                                "paths": {"/a": {"get": {"responses": {"200": {}}}}}}), encoding="utf-8")
    text, actions = spec_check(str(spec), 0.0)
    assert "[UNTESTED] GET /a" in text
    assert actions[0][1]["test_url"] == "https://api.invalid/a"
    text, actions = generated_tests(str(spec), "noop")
    assert json.loads(text) == actions
    assert actions[0][0] == "AT_test_api_method"
    page = widget.pages["page_openapi"]
    page.spec_field.set_path(str(spec))
    page.check()
    settle(page)
    page.notice.action_button.click()
    assert widget.current_page() == "page_executor"
    assert "https://api.invalid/a" in widget.pages["page_executor"].actions_editor.toPlainText()


def test_openapi_export_and_contracts_say_what_is_missing(widget, settle, records, tmp_path):
    page = widget.pages["page_openapi"]
    page.export_field.set_path(str(tmp_path / "out.json"))
    page.export()
    settle(page)
    assert (tmp_path / "out.json").exists()
    contracts = widget.pages["page_contracts"]
    contracts.verify()
    assert "Contract file, Provider base URL" in contracts.notice.label.text()
    contracts.output_field.set_path(str(tmp_path / "pact.json"))
    contracts.record()
    settle(contracts)
    assert contracts.contract_field.path().endswith("pact.json")


def test_load_result_is_summed_up(widget):
    result = {"ok": False, "problems": ["too slow"], "summary": {"totals": {"requests": 40, "failure_rate": 0.025},
                                                                 "latency_overall": {"p95_ms": 12.4}}}
    assert load_page.load_headline(result) == "40 requests · 2.5 % failed · p95 12 ms · too slow"
    assert load_page.load_headline({"problems": [], "summary": {}}).startswith("0 requests")
    page = widget.pages["page_load"]
    page._show(result)
    assert page.notice.property("level") == "error"
    assert '"requests": 40' in page.result_view.toPlainText()


def test_trends_page(widget, settle, records, tmp_path):
    page = widget.pages["page_trends"]
    page.db_field.set_path(str(tmp_path / "trends.sqlite"))
    page.record()
    settle(page)
    page.check()
    settle(page)
    assert set(_column(page.table, 0)) == {"Too few runs"}
    verdict = EndpointVerdict("GET /a", "p95_ms", 12.0, None, None, 2, "insufficient_history")
    assert verdict_rows([verdict]) == [["Too few runs", "GET /a", "12.0", "", ""]]


def test_tools_page(widget, tmp_path):
    page = widget.pages["page_tools"]
    page.json_input.setPlainText("{nope")
    page.format_json()
    assert page.notice.property("level") == "error"
    assert page.json_input.toPlainText() == "{nope"
    page.json_input.setPlainText('{"a":1}')
    page.format_json()
    assert page.json_input.toPlainText() == '{\n  "a": 1\n}'
    assert page.notice.isHidden()
    page.left_input.setPlainText('{"a": 1}')
    page.right_input.setPlainText('{"a": 2}')
    page.compare()
    assert "~ a" in page.diff_view.toPlainText()
    (tmp_path / "a.xml").write_text("<a><b/></a>", encoding="utf-8")
    page.xml_field.set_path(str(tmp_path / "a.xml"))
    page.reformat_xml()
    assert "\n" in (tmp_path / "a.xml").read_text(encoding="utf-8")
    page.project_field.set_path(str(tmp_path))
    page.create_project()
    assert (tmp_path / "APITestka").is_dir()
