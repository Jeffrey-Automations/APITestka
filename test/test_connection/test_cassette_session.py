"""A cassette in use answers and records the requests of every HTTP backend."""
from __future__ import annotations

import io
import json
import re

import pytest
import requests
from flask import Flask, jsonify, make_response, redirect, request

from je_api_testka import execute_action
from je_api_testka import test_api_method_httpx as httpx_request
from je_api_testka import test_api_method_requests as requests_request
from je_api_testka import test_record_instance as record
from je_api_testka.connection import Cassette, CassetteRecord, cassette_in_use, stop_cassette
from je_api_testka.connection.cassette_session import active_cassette
from je_api_testka.data.variable_store import variable_store
from je_api_testka.httpx_wrapper.async_httpx_method import delegate_async_httpx
from je_api_testka.utils.exception.exceptions import APICassetteException

BACKENDS = pytest.mark.parametrize("send", [requests_request, httpx_request, delegate_async_httpx],
                                   ids=["requests", "httpx", "httpx_async"])
OTHER = {requests_request: httpx_request, httpx_request: requests_request, delegate_async_httpx: requests_request}


@pytest.fixture
def server(serve_app):
    """Yield the base URL of a server that counts its calls."""
    app = Flask(__name__)
    calls = []

    @app.before_request
    def _count():
        calls.append(request.path)

    @app.route("/count", methods=["GET", "POST"])
    def _counter():
        answer = make_response(jsonify({"call": len(calls), "body": request.get_data(as_text=True)}))
        answer.set_cookie("session", "private-cookie-value")
        answer.set_cookie("theme", "dark", expires=4102444800)
        return answer

    @app.route("/missing")
    def _missing():
        return jsonify({"error": "gone"}), 404

    @app.route("/old")
    def _old():
        return redirect("/count")

    @app.route("/warming-up")
    def _warming_up():
        ready = calls.count("/warming-up") > 1
        return jsonify({"ready": ready}), 200 if ready else 503

    @app.route("/image")
    def _image():
        return b"\x89PNG\xff\x00", 200, {"Content-Type": "image/png"}

    yield serve_app(app), calls
    stop_cassette()


@pytest.fixture
def tape(tmp_path):
    return str(tmp_path / "tape.json")


@BACKENDS
def test_a_recorded_response_is_replayed_to_every_backend(send, server, tape):
    base, calls = server
    with cassette_in_use(tape):
        live = send("post", f"{base}/count", json={"a": 1}, timeout=30)["response_data"]
    assert calls == ["/count"]
    with cassette_in_use(tape, "replay"):
        again = send("post", f"{base}/count", json={"a": 1}, timeout=30)["response_data"]
    assert calls == ["/count"]
    assert record.error_record_list == []
    assert (again["status_code"], again["json"], again["request_url"]) == (200, live["json"], live["request_url"])
    assert set(dict(again["cookies"])) == {"session", "theme"}


@BACKENDS
def test_one_backend_replays_what_another_recorded(send, server, tape):
    base, calls = server
    for backend in (send, OTHER[send]):
        with cassette_in_use(tape):
            backend("get", f"{base}/count", params={"page": 2}, timeout=30)
    assert len(calls) == 1
    assert record.error_record_list == []


@BACKENDS
def test_replay_never_sends(send, server, tape):
    base, calls = server
    with cassette_in_use(tape, "replay"):
        assert send("get", f"{base}/count", timeout=30) is None
    assert calls == []
    assert "holds no GET" in record.error_record_list[0][1]


@BACKENDS
def test_record_replaces_what_the_cassette_holds(send, server, tape):
    base, calls = server
    for _ in range(2):
        with cassette_in_use(tape, "record"):
            send("get", f"{base}/count", timeout=30)
    assert len(calls) == 2
    with cassette_in_use(tape, "replay"):
        assert send("get", f"{base}/count", timeout=30)["response_data"]["json"]["call"] == 2


@BACKENDS
def test_errors_redirects_and_binary_bodies(send, server, tape):
    base, calls = server
    follow = {"allow_redirects": True} if send is requests_request else {"follow_redirects": True}

    def _run():
        missing = send("get", f"{base}/missing", timeout=30, result_check_dict={"status_code": 404})
        moved = send("get", f"{base}/old", timeout=30, **follow)
        image = send("get", f"{base}/image", timeout=30)
        return [missing["response_data"]["json"], moved["response_data"]["json"]["body"], image["response"].content]

    with cassette_in_use(tape):
        live = _run()
    sent = len(calls)
    with cassette_in_use(tape, "replay"):
        assert _run() == live
    assert len(calls) == sent
    assert record.error_record_list == []


@BACKENDS
def test_a_multipart_body_is_recognised(send, server, tape):
    base, calls = server
    for _ in range(2):
        with cassette_in_use(tape):
            send("post", f"{base}/count", files={"f": ("a.txt", b"content")}, timeout=30)
    assert len(calls) == 1
    assert record.error_record_list == []


def test_the_shared_session_is_covered(server, tape):
    base, calls = server
    for method in ("session_get", "get", "session_get"):
        with cassette_in_use(tape):
            requests_request(method, f"{base}/count", timeout=30)
    assert len(calls) == 1


def test_no_request_header_or_cookie_value_is_stored(server, tape):
    base, _calls = server
    with cassette_in_use(tape):
        requests_request("get", f"{base}/count", timeout=30, headers={"Authorization": "Bearer private-token"})
    with open(tape, encoding="utf-8") as handle:
        text = handle.read()
    assert "private-token" not in text
    assert "private-cookie-value" not in text


@BACKENDS
def test_a_streamed_body_is_refused_before_anything_is_sent(send, server, tape):
    base, calls = server
    body = {"data" if send is requests_request else "content": iter([b"a"])}
    with cassette_in_use(tape):
        send("post", f"{base}/count", timeout=30, **body)
    assert "stream" in record.error_record_list[0][1]
    assert calls == []


def test_a_cassette_written_by_hand_is_read(tape):
    Cassette(tape).put(CassetteRecord(method="GET", url="https://api.invalid/x", request_body="", response_status=200,
                                      response_body='{"a": 1}', response_headers={"Content-Type": "application/json"}))
    with open(tape, encoding="utf-8") as handle:
        assert "response_body_encoding" not in json.load(handle)[0]
    with cassette_in_use(tape, "replay"):
        assert requests_request("get", "https://api.invalid/x")["response_data"]["json"] == {"a": 1}


def test_bad_settings(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{", encoding="utf-8")
    with pytest.raises(APICassetteException, match="mode must be one of"), cassette_in_use(str(broken), "loop"):
        pass
    with pytest.raises(APICassetteException, match="cannot read"), cassette_in_use(str(broken)):
        pass
    assert active_cassette() is None


def test_the_commands(server, tape):
    base, calls = server
    get = ["AT_test_api_method", {"http_method": "get", "test_url": f"{base}/count"}]
    for _ in range(2):
        execute_action([["AT_use_cassette", {"file_path": tape}], get, ["AT_stop_cassette"]])
    assert len(calls) == 1
    assert active_cassette() is None


@pytest.mark.parametrize("name", ["AT_test_api_method", "AT_test_api_method_httpx", "AT_delegate_async_httpx"])
def test_a_retry_while_recording_is_sent_again_and_the_last_answer_stays(name, server, tape):
    base, calls = server
    action = [name, {"http_method": "get", "test_url": f"{base}/warming-up", "timeout": 30,
                     "retry": {"max_attempts": 3, "initial_delay_seconds": 0}, "extract": {"ready": "json.ready"}}]
    for mode in ("auto", "auto", "replay"):
        with cassette_in_use(tape, mode):
            execute_action([action])
    assert calls == ["/warming-up"] * 2
    assert record.error_record_list == []
    assert variable_store.get("ready") is True
    variable_store.clear()


@BACKENDS
def test_a_polled_request_is_replayed_state_by_state(send, server, tape):
    base, calls = server

    def _poll(times):
        return [send("get", f"{base}/count", timeout=30)["response_data"]["json"]["call"] for _ in range(times)]

    with cassette_in_use(tape):
        assert _poll(3) == [1, 2, 3]
    with cassette_in_use(tape, "replay"):
        assert _poll(5) == [1, 2, 3, 3, 3]
    with cassette_in_use(tape, "record"):
        assert _poll(1) == [4]
    with cassette_in_use(tape):
        assert _poll(2) == [4, 4]
    assert len(calls) == 4


@BACKENDS
@pytest.mark.parametrize("named", [False, True])
def test_an_uploaded_file_is_sent_whole_after_a_miss(send, named, server, tape, tmp_path):
    base, calls = server
    source = tmp_path / "a.txt"
    source.write_bytes(b"whole content")
    for mode in ("auto", "replay"):
        with cassette_in_use(tape, mode), source.open("rb") as handle:
            files = {"f": ("b.txt", handle, "text/plain") if named else handle}
            answer = send("post", f"{base}/count", files=files, timeout=30)["response_data"]["json"]
            assert "whole content" in answer["body"]
            assert f'filename="{"b.txt" if named else "a.txt"}"' in answer["body"]
    assert len(calls) == 1


def test_uploads_without_a_file_name_look_as_without_a_cassette(server, tape):
    base, _calls = server
    uploads = [("f", io.BytesIO(b"one")), ("g", "two"), ("h", ("n.txt", "three"))]
    plain = requests.Request("POST", base, files=[(name, value) for name, value in uploads]).prepare().body
    uploads[0][1].seek(0)
    with cassette_in_use(tape):
        sent = requests_request("post", f"{base}/count", files=uploads)["response_data"]["json"]["body"]
    names = re.compile(r'(?:file)?name="[^"]*"')
    assert names.findall(sent) == names.findall(plain.decode())
