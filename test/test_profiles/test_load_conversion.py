"""Every part of a step becomes something LoadDensity does, or is named as a problem."""
import re

import pytest

from je_api_testka.data.variable_store import variable_store
from je_api_testka.profiles.load_conversion import LoadConversion

URL = "https://api.invalid/items"


@pytest.fixture(autouse=True)
def own_variables():
    before = variable_store.snapshot()
    yield
    variable_store.clear()
    for name, value in before.items():
        variable_store.set(name, value)


def _convert(*steps, engine="asyncio"):
    conversion = LoadConversion(engine)
    for number, step in enumerate(steps, start=1):
        conversion.add(step, f"step {number}")
    return conversion


def _get(**options):
    return ["AT_test_api_method", {"http_method": "get", "test_url": URL, **options}]


def test_request_keeps_the_defaults_of_the_command():
    task = _convert(_get(headers={"X": "1"}, tags=["smoke"], clean_record=True, soap=False)).tasks[0]
    assert task == {"method": "get", "request_url": URL, "name": "GET /items", "timeout": 5,
                    "allow_redirects": False, "headers": {"X": "1"}}


def test_httpx_redirect_option_and_disabled_verification_carry_over():
    step = ["AT_test_api_method_httpx", {"id": "home", "http_method": "GET", "test_url": URL,
                                         "follow_redirects": True, "verify": False, "timeout": 2}]
    task = _convert(step).tasks[0]
    assert (task["name"], task["allow_redirects"], task["verify"], task["timeout"]) == ("home", True, False, 2)


def test_checks_become_assertions():
    checks = {"status_code": {"$eq": 200}, "json.items[0].name": "a", "headers.X-Kind": "user",
              "text": {"$contains": "a", "$not_contains": "b"}, "json": []}
    assert _convert(_get(result_check_dict=checks)).tasks[0]["assertions"] == [
        {"type": "status_code", "value": 200}, {"type": "json_path", "value": "a", "path": "items.0.name"},
        {"type": "header", "value": "user", "name": "X-Kind"}, {"type": "contains", "value": "a"},
        {"type": "not_contains", "value": "b"}, {"type": "json_path", "value": [], "path": ""}]


def test_extracted_values_become_placeholders_of_each_user():
    conversion = _convert(
        _get(extract={"token": "json.data.token", "kind": "headers.X-Kind", "code": "status_code"}),
        ["AT_set_variable", {"name": "auth", "value": "Bearer {{token}}"}],
        ["AT_test_api_method", {"http_method": "get", "test_url": URL + "/{{kind}}",
                                "headers": {"Authorization": "{{auth}}"}}])
    assert conversion.problems == []
    login, second = conversion.tasks
    assert login["extract"] == [
        {"var": "token", "from": "json_path", "scope": "session", "required": True, "path": "data.token"},
        {"var": "kind", "from": "header", "scope": "session", "required": True, "name": "X-Kind"},
        {"var": "code", "from": "status_code", "scope": "session", "required": True}]
    assert second["request_url"] == URL + "/${session.kind}"
    assert second["name"] == "GET /items/{kind}"
    assert second["headers"] == {"Authorization": "Bearer ${session.token}"}


def test_known_variables_are_filled_in_and_the_store_is_left_alone(tmp_path):
    profile = tmp_path / "env.json"
    profile.write_text('{"base": "https://api.invalid"}', encoding="utf-8")
    variable_store.set("limit", 7)
    conversion = _convert(
        ["AT_load_env_profile", {"file_path": str(profile)}],
        ["AT_test_api_method", {"http_method": "post", "test_url": "{{base}}/a", "json": {"limit": "{{limit}}"}}])
    assert conversion.tasks[0]["request_url"] == "https://api.invalid/a"
    assert conversion.tasks[0]["json"] == {"limit": 7}
    assert variable_store.get("base") is None


def test_variable_set_after_an_extraction_is_known_again():
    conversion = _convert(_get(extract={"id": "json.id"}), ["AT_set_variable", {"name": "id", "value": 5}],
                          _get(params={"id": "{{id}}"}))
    assert conversion.tasks[1]["params"] == {"id": 5}


@pytest.mark.parametrize("step,reason", [
    (["AT_generate_html_report"], "only requests"),
    (["AT_test_api_method", ["get", URL]], "keyword arguments"),
    (_get(retry=3), "retry"),
    (_get(files={"a": "b"}), "files"),
    (["AT_test_api_method", {"http_method": "session_get", "test_url": URL}], "http_method"),
    (["AT_test_api_method", {"http_method": "get", "test_url": "/relative"}], "absolute"),
    (["AT_test_api_method", {"http_method": "get", "test_url": "{{nowhere}}/a"}], "nowhere is not defined"),
    (_get(result_check_dict={"status_code": {"$lt": 300}}), r"\$lt"),
    (_get(result_check_dict={"status_code": "200"}), "must be a number"),
    (_get(result_check_dict={"text": "exact"}), "text"),
    (_get(result_check_dict={"$.items[*]": 1}), "only status_code"),
    (_get(extract={"all": "text"}), "text"),
    (_get(data="price ${env.HOME}"), "LoadDensity would fill in"),
])
def test_what_has_no_counterpart_is_a_problem(step, reason):
    conversion = _convert(step)
    assert conversion.tasks == []
    assert len(conversion.problems) == 1
    assert conversion.problems[0].startswith("step 1: ")
    assert re.search(reason, conversion.problems[0])


@pytest.mark.parametrize("step,reason", [
    (_get(json={"id": "{{id}}"}), "keeps types"),
    (_get(result_check_dict={"json.id": "{{id}}"}), "keeps types"),
    (_get(params={"id": "{{id.part}}"}), "reaches into"),
])
def test_extracted_value_where_its_type_would_be_lost_is_a_problem(step, reason):
    conversion = _convert(_get(extract={"id": "json.id"}), step)
    assert reason in conversion.problems[0]


@pytest.mark.parametrize("options", [{"extract": {"id": "json.id"}}, {"result_check_dict": {"json.id": 1}}])
def test_locust_needs_a_status_check_beside_other_checks(options):
    assert "status_code" in _convert(_get(**options), engine="locust").problems[0]
    assert _convert(_get(**options), engine="asyncio").problems == []
    checked = {**options, "result_check_dict": {"status_code": 200, **options.get("result_check_dict", {})}}
    assert _convert(_get(**checked), engine="locust").problems == []
