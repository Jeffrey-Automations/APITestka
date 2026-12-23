"""The checker finds what a run would stumble over, and nothing in a sound file."""
from __future__ import annotations

import json

import pytest

from je_api_testka.utils.executor.action_executor import add_command_to_executor, executor
from je_api_testka.validation import ActionChecker, check_document

REQUEST = "AT_test_api_method"
URL = "http://api.invalid/x"


def _get(url=URL, **options):
    return [REQUEST, {"http_method": "get", "test_url": url, **options}]


def _messages(actions, *variables):
    return [str(problem) for problem in check_document(actions, variables)]


@pytest.fixture
def own_command():
    commands = dict(executor.event_dict)

    def my_check(value: str, extract: dict = None):
        return value, extract

    add_command_to_executor({"my_check": my_check})
    yield
    executor.event_dict = commands


def test_a_sound_file_has_no_problems(tmp_path):
    rows = tmp_path / "rows.csv"
    rows.write_text("id,name\n1,a\n", encoding="utf-8")
    profile = tmp_path / "dev.json"
    profile.write_text(json.dumps({"host": "h", "key": {"$env": "NOT_SET_ANYWHERE"}}), encoding="utf-8")
    assert _messages({
        "api_testka": [
            ["AT_load_env_profile", [str(profile)]],
            _get("{{base}}/{{host}}", id="login", tags=["smoke"], headers={"X": "{{key}}"}, params={"a": 1}, auth=["a", "b"],
                 extract={"token": "json.token"}, retry={"max_attempts": 3, "jitter": True},
                 result_check_dict={"status_code": {"$gte": 200, "$lt": "{{limit}}"}, "json.a": {"b": 1}, "$.a[*]": 1}),
            ["AT_test_api_method_httpx", {"http_method": "POST", "test_url": URL, "http2": True, "proxies": "http://p",
                                          "content": "{{token}}", "depends_on": "login"}],
            ["AT_test_api_method_graphql", {"url": URL, "query": "{a}", "result_check_dict": {"json.data.a": 1}}],
            ["AT_test_api_method_sse", {"url": URL, "max_events": 1}],
            ["AT_test_api_method_websocket", {"url": "wss://h.invalid", "messages": ["{{token}}"]}],
            ["AT_test_api_method_grpc", {"target": "h:1", "method": "a.B/C", "options": {"stream": True}}],
            ["AT_for_each_row", {"data_file": str(rows), "actions": [_get("{{base}}/{{id}}?n={{name}}")]}],
            ["AT_set_variable", ["seen", 1]], ["AT_generate_json"],
            ["AT_mock_add_template_route", {"rule": "/x", "body_template": "{{message}}"}],
            ["AT_flask_mock_server_add_router", {"rule_and_function_dict": {}, "anything": 1}],
        ],
        "teardown": [_get("{{base}}/{{seen}}")],
    }, "base", "limit") == []


@pytest.mark.parametrize("action, expected", [
    ("text", "must be [command]"),
    ([], "must be [command]"),
    ([REQUEST, {}, {}], "must be [command]"),
    ([5], "must be [command]"),
    (["AT_set_variable", "x"], "must be an object or a list"),
    (["AT_test_api_methd", {}], "did you mean AT_test_api_method?"),
    (_get(result_check_dit={}), "no option 'result_check_dit', did you mean result_check_dict?"),
    ([REQUEST, {"http_method": "get"}], "needs test_url"),
    (["AT_set_variable", ["a", 1, 2]], "takes 2 arguments, not 3"),
    ([REQUEST, {"http_method": "fetch", "test_url": URL}], "'fetch' is not one of get"),
    (["AT_test_api_method_httpx", {"http_method": "session_get", "test_url": URL}], "is not one of"),
    (_get("api.invalid/x"), "must start with http:// or https://"),
    (["AT_test_api_method_websocket", {"url": URL}], "must start with ws:// or wss://"),
    (_get(retry=0), "max_attempts must be"),
    (_get(extract=["a"]), "extract must be"),
    (_get(result_check_dict=[1]), "result_check_dict must be an object"),
    (_get(result_check_dict={"a": {"$gtt": 1}}), "unknown operator $gtt"),
    (_get(result_check_dict={"a": {"$regex": "("}}), "not a valid pattern"),
    (_get(result_check_dict={"a": {"$type": "text"}}), "is not one of"),
    (_get(result_check_dict={"a": {"$in": 5}}), "$in"),
    (_get(depends_on=["other"]), "no action has the id 'other'"),
    (_get(id="a", depends_on=["a"]), "cycle"),
    (_get("http://h/{{nmae}}"), "the variable nmae is not set before this action, did you mean name?"),
    (["AT_load_env_profile", ["missing.json"]], "cannot read the profile"),
    (["AT_execute_files", [["missing.json"]]], "there is no file missing.json"),
    (["AT_for_each_row", {"actions": [_get()]}], "give either data_file or rows"),
    (["AT_for_each_row", {"rows": [], "actions": [_get()]}], "at least one row"),
    (["AT_for_each_row", {"data_file": "missing.csv", "actions": [_get()]}], "cannot read missing.csv"),
])
def test_one_mistake_is_one_error(action, expected):
    messages = _messages([action], "name")
    assert len(messages) == 1, messages
    assert expected in messages[0]
    assert messages[0].startswith("api_testka")
    assert "warning" not in messages[0]


@pytest.mark.parametrize("document, expected", [
    ([], "at least one action"), ({}, "at least one action"), ("x", "at least one action"),
    ({"api_testka": [_get()], "teardown": {}}, "teardown: must be a list"),
    ([_get(id="a"), _get(id="a")], "the id 'a' is used more than once"),
])
def test_the_document_itself(document, expected):
    message, = _messages(document)
    assert expected in message


@pytest.mark.parametrize("document, expected", [
    ({"api_testka": [_get()], "tear_down": []}, "did you mean teardown?"),
    ([["AT_generate_html_report", ["run-{{name}}"]]], "does not fill {{name}}"),
    ([_get(result_check_dict={"a": {"$gt": 1, "lt": 2}})], "nothing is an operator"),
    ([["AT_add_package_to_executor", ["helpers"]], ["helpers_run", {}]], "unless a package adds it"),
])
def test_what_may_be_intended_is_a_warning(document, expected):
    message, = _messages(document)
    assert "warning: " in message
    assert expected in message


def test_a_variable_must_be_set_before_it_is_used():
    set_it = _get(id="first", extract={"token": "json.token"})
    use_it = _get("http://h/{{token.value}}")
    assert _messages([set_it, use_it]) == []
    assert _messages([use_it, set_it]) == ["api_testka[0]: the variable token is not set before this action"]
    assert _messages([_get("http://h/{{token}}", depends_on=["first"]), set_it]) == []
    assert "api_testka[2]" in _messages([set_it, ["AT_clear_variables"], use_it])[0]


def test_row_variables_end_with_the_rows():
    rows = ["AT_for_each_row", {"rows": [{"id": 1, "x": 1}, {"id": 2}],
                                "actions": [_get("http://h/{{id}}"), _get("http://h/{{x}}")]}]
    assert _messages([rows, _get("http://h/{{id}}")]) == [
        "api_testka[0].actions[1]: the variable x is not set before this action",
        "api_testka[1]: the variable id is not set before this action"]


def test_a_wrong_action_does_not_make_the_next_one_wrong():
    broken = [_get(extract={"a": "json.a"}, retry=0), ["AT_test_api_methd", {"extract": {"b": "json.b"}}]]
    assert len(_messages([*broken, _get("http://h/{{a}}/{{b}}")])) == 2


def test_own_commands_are_known(own_command):
    assert _messages([["my_check", {"value": "x", "extract": {}}], _get("http://h/{{maybe}}")]) == [
        "api_testka[1]: warning: the variable maybe is not set before this action"]
    assert "no option 'valeu', did you mean value?" in _messages([["my_check", {"value": 1, "valeu": 1}]])[0]


def test_variables_carry_over_to_the_next_file():
    checker = ActionChecker()
    assert checker.check([_get(extract={"token": "json.token"})]) == []
    assert checker.check([_get("http://h/{{token}}")]) == []


def test_problems_are_in_reading_order():
    places = [problem.where for problem in check_document([["AT_nothing"]] * 11 + ["x"])]
    assert places == [f"api_testka[{index}]" for index in range(12)]


def test_a_secret_in_a_url_is_not_shown():
    assert "hush" not in _messages([_get("api.invalid/?token=hush")])[0]
