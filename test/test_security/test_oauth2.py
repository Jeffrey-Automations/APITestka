"""Fetching an OAuth 2.0 token, and keeping it out of the log, the record and cassettes."""
from __future__ import annotations

import base64
import json
import logging
import threading

import pytest
from flask import Flask, jsonify, redirect, request
from werkzeug.serving import make_server

from je_api_testka import execute_action
from je_api_testka import test_record_instance as record
from je_api_testka.connection import cassette_in_use
from je_api_testka.data.variable_store import variable_store
from je_api_testka.security import fetch_oauth2_token
from je_api_testka.utils.exception.exceptions import APITesterException

TOKEN = "issued-private-token"  # nosec B105 - test value
CLIENT_SECRET = "client+private/secret"  # nosec B105 - test value


@pytest.fixture
def endpoint():
    """Yield the base URL of a token endpoint and the requests it got."""
    app = Flask(__name__)
    seen = []

    @app.route("/token", methods=["POST"])
    def _token():
        seen.append({"form": request.form.to_dict(), "authorization": request.headers.get("Authorization")})
        return jsonify({"access_token": TOKEN, "expires_in": 60})

    @app.route("/refuse", methods=["POST"])
    def _refuse():
        return jsonify({"error": "invalid_client", "error_description": "unknown", "hint": "do not show"}), 401

    @app.route("/empty", methods=["POST"])
    def _empty():
        return "<html>", 200

    @app.route("/moved", methods=["POST"])
    def _moved():
        return redirect("/token", 307)

    @app.route("/me")
    def _me():
        good = request.headers.get("Authorization") == f"Bearer {TOKEN}"
        return jsonify({"good": good}), 200 if good else 401

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}", seen  # NOSONAR S5332 - loopback test server
    server.shutdown()
    thread.join(5)


def test_client_credentials_in_the_header(endpoint):
    base, seen = endpoint
    assert fetch_oauth2_token(f"{base}/token", "app", CLIENT_SECRET)["access_token"] == TOKEN
    scheme, value = seen[0]["authorization"].split()
    assert (scheme, base64.b64decode(value)) == ("Basic", b"app:client%2Bprivate%2Fsecret")
    assert seen[0]["form"] == {"grant_type": "client_credentials"}


def test_client_credentials_in_the_form(endpoint):
    base, seen = endpoint
    fetch_oauth2_token(f"{base}/token", "app", CLIENT_SECRET, {"scope": "read"}, auth_style="body")
    assert seen == [{"authorization": None, "form": {
        "grant_type": "client_credentials", "scope": "read", "client_id": "app", "client_secret": CLIENT_SECRET}}]


def test_a_public_client_with_another_grant(endpoint):
    base, seen = endpoint
    fetch_oauth2_token(f"{base}/token", "app", grant={"grant_type": "refresh_token", "refresh_token": "r"})
    assert seen == [{"authorization": None, "form": {
        "grant_type": "refresh_token", "refresh_token": "r", "client_id": "app"}}]


@pytest.mark.parametrize("path, message", [
    ("refuse", "401 without a token: invalid_client: unknown"), ("empty", "200 without a token"),
    ("moved", "307 without a token")])
def test_an_answer_without_a_token(endpoint, path, message):
    base, seen = endpoint
    with pytest.raises(APITesterException, match=message) as caught:
        fetch_oauth2_token(f"{base}/{path}", "app", CLIENT_SECRET)
    assert "do not show" not in str(caught.value)
    assert seen == []


@pytest.mark.parametrize("arguments, message", [
    ({"token_url": "ftp://x.invalid"}, "must start with"),
    ({"token_url": "https://x.invalid", "auth_style": "digest"}, "auth_style"),
    ({"token_url": "http://127.0.0.1:1/", "timeout": 5}, "cannot be reached")])
def test_a_request_that_cannot_be_made(arguments, message):
    with pytest.raises(APITesterException, match=message):
        fetch_oauth2_token(client_id="app", **arguments)


def _login_and_call(base):
    return [
        ["AT_set_variable", {"name": "secret", "value": CLIENT_SECRET}],
        ["AT_fetch_oauth2_token", {"token_url": f"{base}/token", "client_id": "app", "client_secret": "{{secret}}",
                                   "extract": {"token": "result.access_token"}}],
        ["AT_test_api_method", {"http_method": "get", "test_url": f"{base}/me",
                                "headers": {"Authorization": "Bearer {{token}}"},
                                "result_check_dict": {"json.good": True}}],
    ]


def test_an_action_file_logs_in_and_nothing_is_logged(endpoint, caplog, capsys):
    base, _seen = endpoint
    with caplog.at_level(logging.DEBUG):
        execute_action(_login_and_call(base))
    assert record.error_record_list == []
    assert variable_store.get("token") == TOKEN
    shown = caplog.text + "".join(capsys.readouterr())
    assert TOKEN not in shown
    assert CLIENT_SECRET not in shown
    variable_store.clear()


def test_a_cassette_never_holds_the_token_and_replays_without_one(endpoint, tmp_path):
    base, seen = endpoint
    tape = tmp_path / "tape.json"
    with cassette_in_use(str(tape)):
        execute_action(_login_and_call(base))
    text = tape.read_text(encoding="utf-8")
    assert len(json.loads(text)) == 1
    assert TOKEN not in text
    assert CLIENT_SECRET not in text
    with cassette_in_use(str(tape), "replay"):
        execute_action(_login_and_call(base))
    assert len(seen) == 1
    assert record.error_record_list == []
    variable_store.clear()
