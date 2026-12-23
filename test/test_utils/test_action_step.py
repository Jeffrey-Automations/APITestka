"""Variables, ``extract`` and ``retry`` on the actions of an action file."""
from __future__ import annotations

import pytest

from je_api_testka import execute_action
from je_api_testka import test_record_instance as record
from je_api_testka.data.variable_store import variable_store
from je_api_testka.runner.failure_count import FailureCount
from je_api_testka.utils.executor.action_executor import Executor, executor
from je_api_testka.utils.executor.action_step import NESTING_COMMANDS, RENDERED_COMMANDS, REQUEST_COMMANDS
from je_api_testka.utils.retry import retry_policy

REQUEST = "AT_test_api_method"


@pytest.fixture(autouse=True)
def clean_variables():
    variable_store.clear()
    yield
    variable_store.clear()


@pytest.fixture
def command():
    """Register a function under ``AT_probe`` in an executor of its own and return a runner for one action."""
    own = Executor()

    def _run(function, options, name="AT_probe"):
        own.event_dict[name] = function
        return own.run_one([name, options])

    return _run


def _run(*actions):
    return list(execute_action(list(actions)).values())


def _echo(result):
    return result["response_data"]["json"]


class TestVariables:
    @pytest.mark.parametrize("name", ["AT_test_api_method", "AT_test_api_method_httpx", "AT_delegate_async_httpx"])
    def test_every_part_of_a_request_is_filled(self, name, mock_url):
        variable_store.set("base", mock_url)
        variable_store.set("user", {"id": 7, "roles": ["admin"]})
        variable_store.set("token", "abc")
        [result] = _run([name, {
            "http_method": "post", "test_url": "{{base}}/post", "timeout": 30, "params": {"page": "{{user.id}}"},
            "headers": {"Authorization": "Bearer {{token}}", "X-Id": "{{ user.id }}"},
            "json": {"id": "{{user.id}}", "role": "{{user.roles[0]}}", "label": "user-{{user.id}}"},
            "result_check_dict": {"json.json.id": "{{user.id}}"}}])
        sent = _echo(result)
        headers = {key.lower(): value for key, value in sent["headers"].items()}
        assert sent["json"] == {"id": 7, "role": "admin", "label": "user-7"}
        assert (headers["authorization"], headers["x-id"]) == ("Bearer abc", "7")
        assert sent["args"] == {"page": "7"}

    def test_positional_arguments_are_filled(self, mock_url):
        variable_store.set("base", mock_url)
        [result] = _run([REQUEST, ["get", "{{base}}/get"]])
        assert result["response_data"]["status_code"] == 200

    @pytest.mark.parametrize("value, message", [(None, "has no value"), ("unset", "is not defined")])
    def test_a_missing_variable_fails_the_action(self, value, message, mock_url):
        if value is None:
            variable_store.set("token", None)
        with FailureCount() as failures:
            [result] = _run([REQUEST, {"http_method": "get", "test_url": f"{mock_url}/get",
                                       "headers": {"Authorization": "Bearer {{token}}"}}])
        assert "APIUndefinedVariableException" in result
        assert message in result
        assert "render_variables" in result
        assert failures.failed == 1
        assert record.test_record_list == []
        assert record.error_record_list[0][0]["test_url"] == f"{mock_url}/get"

    def test_the_next_action_still_runs(self, mock_url):
        results = _run([REQUEST, {"http_method": "get", "test_url": "{{nope}}"}],
                       [REQUEST, {"http_method": "get", "test_url": f"{mock_url}/get"}])
        assert results[1]["response_data"]["status_code"] == 200

    def test_placeholders_can_be_sent_as_they_are(self, mock_url):
        [result] = _run([REQUEST, {"http_method": "post", "test_url": f"{mock_url}/post",
                                   "json": {"template": "{{name}}"}, "render_variables": False}])
        assert _echo(result)["json"] == {"template": "{{name}}"}

    def test_a_custom_command_asks_for_variables(self, command):
        variable_store.set("n", 3)
        assert command(lambda value: value, {"value": "{{n}}"}) == "{{n}}"
        assert command(lambda value: value, {"value": "{{n}}", "render_variables": True}) == 3

    def test_mock_and_nested_commands_keep_their_placeholders(self):
        untouched = {name for name in executor.event_dict if "mock" in name.lower()} | NESTING_COMMANDS
        assert untouched.isdisjoint(RENDERED_COMMANDS)

    def test_the_lists_name_real_commands(self):
        assert RENDERED_COMMANDS | NESTING_COMMANDS <= set(executor.event_dict)

    def test_the_record_key_keeps_the_placeholder(self, mock_url):
        variable_store.set("token", "very-private")
        action = [REQUEST, {"http_method": "get", "test_url": f"{mock_url}/get", "headers": {"X": "{{token}}"}}]
        assert "very-private" not in next(iter(execute_action([action])))

    def test_render_template_command_is_strict_unless_told_otherwise(self):
        strict, lenient = _run(["AT_render_template", {"payload": "a{{x}}"}],
                               ["AT_render_template", {"payload": "a{{x}}", "strict": False}])
        assert "APIUndefinedVariableException" in strict
        assert lenient == "a"

    def test_render_variables_must_be_a_boolean(self):
        [result] = _run(["AT_fake_word", {"render_variables": "no"}])
        assert "render_variables must be true or false" in result


class TestExtract:
    def test_a_value_reaches_the_next_request(self, mock_url):
        results = _run(
            [REQUEST, {"http_method": "post", "test_url": f"{mock_url}/post", "json": {"token": "t-1", "n": 4},
                       "extract": {"token": "json.json.token", "n": "json.json.n", "code": "status_code"}}],
            [REQUEST, {"http_method": "post", "test_url": f"{mock_url}/post", "json": {"n": "{{n}}"},
                       "headers": {"X-Token": "{{token}}"}}])
        assert _echo(results[1])["json"] == {"n": 4}
        assert variable_store.snapshot() == {"token": "t-1", "n": 4, "code": 200}

    def test_the_result_of_any_command(self, mock_url):
        results = _run(["AT_bearer_token_header", {"token": "abc", "extract": {"auth": "result"}}],
                       [REQUEST, {"http_method": "get", "test_url": f"{mock_url}/get", "headers": "{{auth}}"}])
        sent = {key.lower(): value for key, value in _echo(results[1])["headers"].items()}
        assert sent["authorization"] == "Bearer abc"

    def test_a_missing_path_fails_and_leaves_no_old_value(self, mock_url):
        variable_store.set("token", "from-an-earlier-run")
        with FailureCount() as failures:
            [result] = _run([REQUEST, {"http_method": "get", "test_url": f"{mock_url}/get",
                                       "extract": {"token": "json.token"}}])
        assert "APIExtractException" in result
        assert "token (json.token)" in result
        assert failures.failed == 1
        assert variable_store.snapshot() == {}

    def test_a_failed_request_leaves_no_old_value(self, mock_url):
        variable_store.set("token", "from-an-earlier-run")
        with FailureCount() as failures:
            _run([REQUEST, {"http_method": "get", "test_url": f"{mock_url}/status/500",
                            "extract": {"token": "json.error"}}])
        assert failures.failed == 1
        assert variable_store.snapshot() == {}

    @pytest.mark.parametrize("extract", [{}, "token", {"token": 3}, {"token": ""}])
    def test_a_wrong_extract_is_refused(self, extract):
        [result] = _run(["AT_fake_word", {"extract": extract}])
        assert "extract must be" in result


class TestRetry:
    @pytest.fixture(autouse=True)
    def no_waiting(self, monkeypatch):
        self.delays = []
        monkeypatch.setattr("je_api_testka.utils.executor.action_step.time.sleep", self.delays.append)

    @staticmethod
    def _flaky(failures, error=OSError):
        calls = []

        def _call():
            calls.append(1)
            if len(calls) <= failures:
                raise error("not yet")
            return "done"

        return calls, _call

    def test_it_repeats_until_the_command_works(self, command):
        calls, flaky = self._flaky(2)
        assert command(flaky, {"retry": 3}) == "done"
        assert len(calls) == 3
        assert len(self.delays) == 2

    def test_the_policy_fields(self, command):
        _calls, flaky = self._flaky(2)
        command(flaky, {"retry": {"max_attempts": 3, "initial_delay_seconds": 1, "backoff_factor": 3,
                                  "jitter": False}})
        assert self.delays == [1, 3]

    def test_the_last_error_is_the_result(self, command):
        calls, flaky = self._flaky(9)
        assert "OSError" in command(flaky, {"retry": 2})
        assert len(calls) == 2

    def test_only_the_last_attempt_of_a_request_counts(self, mock_url):
        with FailureCount() as failures:
            _run([REQUEST, {"http_method": "get", "test_url": f"{mock_url}/status/503", "retry": 3}])
        assert failures.failed == 1
        assert len(record.error_record_list) == 1
        assert len(self.delays) == 2

    def test_a_request_that_recovers_leaves_no_failure(self, command):
        calls, flaky = self._flaky(1)

        def _request():
            try:
                return {"response_data": {"status_code": 200, "text": flaky()}}
            except OSError as error:
                record.add_failure([{}, repr(error)])

        result = command(_request, {"retry": 2, "extract": {"text": "text"}}, name=REQUEST)
        assert result["response_data"]["status_code"] == 200
        assert record.error_record_list == []
        assert variable_store.get("text") == "done"
        assert len(calls) == 2

    def test_waiting_for_a_field_to_appear(self, command):
        bodies = iter([{"response_data": {"json": {}}}, {"response_data": {"json": {"id": 1}}}])
        command(lambda: next(bodies), {"retry": 2, "extract": {"id": "json.id"}})
        assert variable_store.get("id") == 1

    def test_a_wrong_action_is_not_repeated(self, command):
        _run([REQUEST, {"http_method": "get", "test_url": "{{nope}}", "retry": 5}])
        assert "TypeError" in command(lambda: None, {"unknown": 1, "retry": 5})
        assert self.delays == []

    @pytest.mark.parametrize("retry", [0, -1, "3", True, {"times": 3}, {"max_attempts": 1.5},
                                       {"initial_delay_seconds": -1}, {"initial_delay_seconds": "1"}])
    def test_a_wrong_retry_is_refused(self, retry, command):
        assert "retry" in command(lambda: "ran", {"retry": retry})

    @pytest.mark.parametrize("name", sorted(NESTING_COMMANDS))
    def test_a_retry_belongs_on_the_inner_actions(self, name):
        [result] = _run([name, {"retry": 2}])
        assert "belongs on the actions" in result

    def test_an_option_the_command_declares_stays_its_argument(self, command):
        assert command(lambda retry, extract: (retry, extract), {"retry": "x", "extract": "y"}) == ("x", "y")

    def test_defaults_come_from_the_retry_policy(self):
        assert retry_policy.RetryPolicy(max_attempts=2).initial_delay_seconds > 0


def test_request_commands_are_rendered():
    assert REQUEST_COMMANDS <= RENDERED_COMMANDS
