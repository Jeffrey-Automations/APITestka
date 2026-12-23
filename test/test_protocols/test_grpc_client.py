"""The gRPC client against a running gRPC server."""
from __future__ import annotations

import base64
import builtins
import logging

import pytest

from je_api_testka import execute_action, generate_html, generate_json
from je_api_testka import test_api_method_grpc as grpc_call
from je_api_testka import test_record_instance as record
from je_api_testka.contract import pact_from_records
from je_api_testka.data.variable_store import variable_store
from je_api_testka.grpc_wrapper import grpc_method
from je_api_testka.spec import records_to_openapi
from je_api_testka.utils.exception.exceptions import APIAssertException, APITesterException
from je_api_testka.utils.mock_server.grpc_stub import GRPCIO_NOT_INSTALLED, GrpcStubServer

GET = "shop.Catalog/Get"
LIST = "shop.Catalog/List"
UPLOAD = "shop.Catalog/Upload"


@pytest.fixture
def stub():
    pytest.importorskip("grpc")
    with GrpcStubServer(port=0) as server:
        yield server


def _add_field(message, name, number, kind, repeated=False):
    field = message.field.add(name=name, number=number, type=kind)
    field.label = field.LABEL_REPEATED if repeated else field.LABEL_OPTIONAL


@pytest.fixture
def descriptor_set(tmp_path):
    """The descriptor set of a small service, as protoc would write it."""
    pytest.importorskip("google.protobuf")
    from google.protobuf import descriptor_pb2

    files = descriptor_pb2.FileDescriptorSet()
    file = files.file.add(name="shop.proto", package="shop", syntax="proto3")
    request = file.message_type.add(name="Query")
    kinds = descriptor_pb2.FieldDescriptorProto
    _add_field(request, "sku", 1, kinds.TYPE_STRING)
    _add_field(request, "max_items", 2, kinds.TYPE_INT32)
    item = file.message_type.add(name="Item")
    _add_field(item, "item_name", 1, kinds.TYPE_STRING)
    _add_field(item, "stock", 2, kinds.TYPE_INT32)
    _add_field(item, "tags", 3, kinds.TYPE_STRING, repeated=True)
    service = file.service.add(name="Catalog")
    service.method.add(name="Get", input_type=".shop.Query", output_type=".shop.Item")
    service.method.add(name="List", input_type=".shop.Query", output_type=".shop.Item", server_streaming=True)
    service.method.add(name="Upload", input_type=".shop.Query", output_type=".shop.Item", client_streaming=True)
    path = tmp_path / "shop.binpb"
    path.write_bytes(files.SerializeToString())
    return str(path)


def test_a_json_call_is_checked_and_recorded(stub):
    stub.add_unary_response(f"/{GET}", {"id": 1, "tags": ["new"]})
    result = grpc_call(stub.address, f"/{GET}", {"sku": "a"}, result_check_dict={
        "status_code": "OK", "json.tags[0]": "new", "json.id": {"$gte": 1}, "request_time_sec": {"$lt": 10}})
    assert stub.received(f"/{GET}") == [b'{"sku":"a"}']
    assert (result["url"], result["request_method"]) == (f"grpc://{stub.address}/{GET}", "GRPC")
    assert (result["content"], result["text"]) == (b'{"id":1,"tags":["new"]}', '{"id":1,"tags":["new"]}')
    assert record.test_record_list == [result]


def test_no_message_is_an_empty_one_and_text_stays_text(stub):
    stub.register(f"/{GET}", lambda request: b"got " + request)
    assert grpc_call(stub.address, GET)["json"] == "got "
    assert grpc_call(stub.address, GET, "plain")["text"] == "got plain"
    assert grpc_call(stub.address, GET, b"\xff\x00")["content"] == b"got \xff\x00"


def test_a_stream_is_a_list(stub):
    stub.add_stream_responses(f"/{LIST}", [{"id": 1}, "two"])
    result = grpc_call(stub.address, LIST, options={"stream": True},
                                  result_check_dict={"json[0].id": 1, "json[1]": "two"})
    assert result["content"] == [b'{"id":1}', b"two"]


def test_an_unexpected_status_fails_and_an_expected_one_passes(stub):
    stub.add_error(f"/{GET}", "NOT_FOUND", "no such item")
    with pytest.raises(APITesterException, match="NOT_FOUND: no such item"):
        grpc_call(stub.address, GET)
    assert record.error_record_list[0][0]["test_url"] == f"grpc://{stub.address}/{GET}"
    record.clean_record()
    result = grpc_call(stub.address, GET, result_check_dict={
        "status_code": "NOT_FOUND", "status_message": {"$contains": "such"}})
    assert result["json"] is None
    assert record.error_record_list == []


@pytest.mark.parametrize("checks", [{"status_code": "NOT_FOUND"}, {"json.id": 2}])
def test_a_check_that_does_not_hold(stub, checks):
    stub.add_unary_response(f"/{GET}", {"id": 1})
    with pytest.raises(APIAssertException):
        grpc_call(stub.address, GET, result_check_dict=checks)
    assert len(record.error_record_list) == 1
    assert record.test_record_list == []


def test_metadata_goes_out_and_comes_back(stub):
    seen = {}

    def _answer(_request, context):
        seen.update(context.invocation_metadata())
        context.send_initial_metadata((("x-server", "a"),))
        context.set_trailing_metadata((("x-cost-bin", b"\x01"),))
        return b"{}"

    stub._methods[f"/{GET}"] = ("unary", _answer)
    result = grpc_call(stub.address, GET, metadata={"X-Tenant": 7, "trace-bin": b"\x02"},
                                  result_check_dict={"headers.X-Server": "a"})
    assert (seen["x-tenant"], seen["trace-bin"]) == ("7", b"\x02")
    assert result["trailers"]["x-cost-bin"] == base64.b64encode(b"\x01").decode()


@pytest.mark.parametrize("metadata", [{"authorization": "Bearer private\ntoken"}, {"bad name": "private"},
                                      {"trace-bin": "private"}])
def test_wrong_metadata_is_refused_without_showing_it(metadata, caplog):
    pytest.importorskip("grpc")
    with caplog.at_level(logging.DEBUG), pytest.raises(APITesterException, match="gRPC metadata") as caught:
        grpc_call("127.0.0.1:1", GET, metadata=metadata)
    assert "private" not in str(caught.value) + str(record.error_record_list) + caplog.text


def test_the_timeout_and_a_missing_server_are_statuses(stub):
    import threading

    release = threading.Event()
    stub.register(f"/{GET}", lambda _request: release.wait(10) and b"")
    try:
        result = grpc_call(stub.address, GET, timeout=0.3,
                                      result_check_dict={"status_code": "DEADLINE_EXCEEDED"})
        assert result["request_time_sec"] < 5
    finally:
        release.set()
    grpc_call("127.0.0.1:1", GET, timeout=5, result_check_dict={"status_code": "UNAVAILABLE"})


def test_protobuf_messages(stub, descriptor_set):
    # Item{item_name: "pen", stock: 0, tags: []} and Query{sku: "a", max_items: 3} on the wire
    stub.add_unary_response(f"/{GET}", b"\x0a\x03pen")
    result = grpc_call(stub.address, GET, {"sku": "a", "max_items": 3},
                                  options={"descriptor_set": descriptor_set})
    assert stub.received(f"/{GET}") == [b"\x0a\x01a\x10\x03"]
    assert result["json"] == {"item_name": "pen", "stock": 0, "tags": []}


def test_a_descriptor_set_knows_the_streams(stub, descriptor_set):
    stub.add_stream_responses(f"/{LIST}", [b"\x10\x01", b"\x10\x02"])
    result = grpc_call(stub.address, LIST, options={"descriptor_set": descriptor_set})
    assert [item["stock"] for item in result["json"]] == [1, 2]


@pytest.mark.parametrize("method, message, expected", [
    (GET, {"colour": "red"}, "does not fit shop.Query"), ("shop.Catalog/Nope", None, "has no method"),
    ("shop.Nope/Get", None, "has no method"), (UPLOAD, None, "stream of requests")])
def test_a_call_the_descriptor_set_does_not_allow(descriptor_set, method, message, expected):
    pytest.importorskip("grpc")
    with pytest.raises(APITesterException, match=expected):
        grpc_call("127.0.0.1:1", method, message, options={"descriptor_set": descriptor_set})


def test_a_descriptor_set_that_cannot_be_read(tmp_path):
    pytest.importorskip("google.protobuf")
    broken = tmp_path / "broken.binpb"
    broken.write_bytes(b"\xff\xff\xff")
    for path in (broken, tmp_path / "missing.binpb"):
        with pytest.raises(APITesterException, match="cannot read the descriptor set"):
            grpc_call("127.0.0.1:1", GET, options={"descriptor_set": str(path)})


@pytest.mark.parametrize("arguments, expected", [
    ({"method": "Get"}, "package.Service/Method"), ({"method": GET, "options": {"tsl": True}}, "options take"),
    ({"method": GET, "options": {"ca_file": "missing.pem"}}, "cannot read missing.pem")])
def test_wrong_arguments(arguments, expected):
    pytest.importorskip("grpc")
    with pytest.raises(APITesterException, match=expected):
        grpc_call("127.0.0.1:1", **arguments)
    assert len(record.error_record_list) == 1


@pytest.mark.parametrize("options, encrypted", [({}, False), ({"tls": True}, True), ({"ca_file": "x"}, True),
                                                ({"client_cert": "x"}, True)])
def test_what_turns_tls_on(options, encrypted):
    assert grpc_method.GrpcOptions(**options).encrypted is encrypted


def test_a_tls_channel_uses_the_given_files(tmp_path):
    ca_file, cert, key = tmp_path / "ca.pem", tmp_path / "cert.pem", tmp_path / "key.pem"
    for path in (ca_file, cert, key):
        path.write_bytes(path.name.encode())

    class _Grpc:
        @staticmethod
        def ssl_channel_credentials(**parts):
            return parts

        @staticmethod
        def secure_channel(target, credentials):
            return target, credentials

    options = grpc_method.GrpcOptions(ca_file=str(ca_file), client_cert=str(cert), client_key=str(key))
    assert grpc_method._open_channel(_Grpc, "api:443", options) == ("api:443", {
        "root_certificates": b"ca.pem", "private_key": b"key.pem", "certificate_chain": b"cert.pem"})


def test_missing_packages_say_what_to_install(monkeypatch, tmp_path):
    real = builtins.__import__

    def _without(missing):
        def _import(name, *args, **kwargs):
            if name.split(".")[0] == missing:
                raise ImportError(name)
            return real(name, *args, **kwargs)
        return _import

    monkeypatch.setattr(builtins, "__import__", _without("grpc"))
    with pytest.raises(APITesterException, match="grpcio is not installed") as caught:
        grpc_call("127.0.0.1:1", GET)
    assert str(caught.value) == GRPCIO_NOT_INSTALLED
    pytest.importorskip("grpc")
    monkeypatch.setattr(builtins, "__import__", _without("google"))
    with pytest.raises(APITesterException, match="needs protobuf"):
        grpc_call("127.0.0.1:1", GET, options={"descriptor_set": str(tmp_path / "x")})


def test_in_an_action_file(stub):
    answers = iter([b'{"ready":false}', b'{"ready":true,"id":5}', b"5"])
    stub.register(f"/{GET}", lambda _request: next(answers))
    execute_action([
        ["AT_set_variable", {"name": "shop", "value": stub.address}],
        ["AT_test_api_method_grpc", {"target": "{{shop}}", "method": GET, "message": {"sku": "a"},
                                     "result_check_dict": {"json.ready": True},
                                     "retry": {"max_attempts": 3, "initial_delay_seconds": 0},
                                     "extract": {"item": "json.id"}}],
        ["AT_test_api_method_grpc", {"target": "{{shop}}", "method": GET, "message": {"id": "{{item}}"}}]])
    assert record.error_record_list == []
    assert stub.received(f"/{GET}")[-1] == b'{"id":5}'
    variable_store.clear()


def test_an_undefined_variable_fails_the_call(stub):
    execute_action([["AT_test_api_method_grpc", {"target": "{{nowhere}}", "method": GET}]])
    assert record.error_record_list[0][0]["test_url"] == "{{nowhere}}"


def test_reports_take_the_record_and_http_documents_leave_it_out(stub):
    stub.add_unary_response(f"/{GET}", {"id": 1})
    grpc_call(stub.address, GET)
    assert "GRPC" in "".join(map(str, generate_html()))
    assert generate_json()[0]
    assert records_to_openapi()["paths"] == {}
    assert pact_from_records(record.test_record_list, "a", "b")["interactions"] == []


def test_the_shared_record_contract():
    context = pytest.importorskip("je_action_core.request_context")
    from je_api_testka.utils.test_record.contract import _fields
    assert context
    fields = _fields({"url": "grpc://h:1/a.B/C", "request_method": "GRPC", "status_code": "OK"})
    assert (fields["protocol"], fields["request_url"], fields["status_code"]) == ("grpc", "grpc://h:1/a.B/C", None)
