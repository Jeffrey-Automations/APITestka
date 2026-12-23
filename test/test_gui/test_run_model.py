"""Tests for the Qt-free model behind the run page."""
from __future__ import annotations

import json

import pytest

from je_api_testka.gui.run_model import RunOptions, check_documents, read_path, read_text, run_documents
from je_api_testka.runner.suite import SuiteOptions
from je_api_testka.utils.exception.exceptions import APITesterException


def _get(url, **options):
    return ["AT_test_api_method", {"http_method": "get", "test_url": url, **options}]


def test_read_text_says_where_the_json_breaks():
    assert read_text('[["AT_fake_uuid"]]') == [("", [["AT_fake_uuid"]])]
    with pytest.raises(APITesterException, match="line 2, column 3"):
        read_text('[\n  nope]')


def test_read_path_takes_a_file_or_a_folder(tmp_path):
    for name in ("a.json", "b.json"):
        (tmp_path / name).write_text('[["AT_fake_uuid"]]', encoding="utf-8")
    assert [name for name, _document in read_path(str(tmp_path / "a.json"))] == ["a.json"]
    assert sorted(name for name, _document in read_path(str(tmp_path))) == ["a.json", "b.json"]


def test_nothing_to_read(tmp_path):
    with pytest.raises(APITesterException, match="path not found"):
        read_path(str(tmp_path / "missing.json"))
    with pytest.raises(APITesterException, match="no JSON files"):
        read_path(str(tmp_path))


def test_check_counts_the_active_variables_as_set(variables):
    documents = [("a.json", [_get("{{base}}/get", result_check_dit={})])]
    assert len(check_documents(documents)) == 2
    variables.set("base", "https://api.invalid")
    ((name, problem),) = check_documents(documents)
    assert name == "a.json"
    assert "result_check_dict" in problem.message


def test_run_collects_what_passed_and_failed(mock_url):
    outcome = run_documents([("", [_get(f"{mock_url}/get")]), ("", [_get(f"{mock_url}/status/500")])])
    assert outcome.actions == 2
    assert [record["request_url"] for record in outcome.passed] == [f"{mock_url}/get"]
    assert len(outcome.failures) == 1
    assert "500" in outcome.failures[0]


def test_only_this_runs_requests_are_listed(mock_url):
    run_documents([("", [_get(f"{mock_url}/get")])])
    outcome = run_documents([("", [_get(f"{mock_url}/get?second=1")])])
    assert [record["request_url"] for record in outcome.passed] == [f"{mock_url}/get?second=1"]


def test_a_run_that_clears_the_record_still_lists_its_requests(mock_url):
    run_documents([("", [_get(f"{mock_url}/get")] * 3)])
    outcome = run_documents([("", [_get(f"{mock_url}/get", clean_record=True)])])
    assert outcome.failures == []


def test_credentials_are_masked_in_the_outcome(mock_url):
    outcome = run_documents([("", [_get(f"{mock_url}/get", headers={"Authorization": "Bearer hunter2"})])])
    assert "hunter2" not in json.dumps(outcome.passed, default=str)


def test_tags_select_and_none_left_is_an_error(mock_url):
    tagged = _get(f"{mock_url}/get", tags=["smoke"])
    options = RunOptions(SuiteOptions(("smoke",)))
    assert run_documents([("", [tagged, _get(f"{mock_url}/get")])], options).actions == 1
    untagged = [("", [_get(f"{mock_url}/get")])]
    with pytest.raises(APITesterException, match="tags"):
        run_documents(untagged, options)


def test_a_recording_answers_without_the_network(mock_url, tmp_path):
    cassette = str(tmp_path / "tape.json")
    run_documents([("", [_get(f"{mock_url}/get")])], RunOptions(cassette=cassette, cassette_mode="record"))
    replayed = run_documents([("", [_get(f"{mock_url}/get")])], RunOptions(cassette=cassette, cassette_mode="replay"))
    assert len(replayed.passed) == 1
    missing = run_documents([("", [_get(f"{mock_url}/post")])], RunOptions(cassette=cassette, cassette_mode="replay"))
    assert len(missing.failures) == 1
