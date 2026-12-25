"""
gRPC client: unary and server-streaming calls by method path, without generated code.

``grpcio`` is optional (the ``grpc`` extra) and imported lazily. Messages are JSON values:

* with a protobuf descriptor set they are converted to and from the method's message types;
* without one they go over the wire as they are: ``bytes`` unchanged, text as UTF-8, any other value as JSON,
  which is what :class:`~je_api_testka.utils.mock_server.grpc_stub.GrpcStubServer` answers with.
"""
from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass, fields
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from je_api_testka.grpc_wrapper.protobuf_method import ProtobufMethod
from je_api_testka.utils.assert_result.result_check import check_result, status_is_expected
from je_api_testka.utils.exception.exceptions import APIAssertException, APITesterException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import describe_error, scrub
from je_api_testka.utils.mock_server.grpc_stub import GRPCIO_NOT_INSTALLED, Payload, encode_payload
from je_api_testka.utils.test_record.test_record_class import test_record_instance

DEFAULT_GRPC_TIMEOUT_SECONDS: float = 10.0
STATUS_OK: str = "OK"
_METHOD_PATH = re.compile(r"/?([\w.]+)/(\w+)")
_METADATA_NAME = re.compile(r"[a-z0-9_.\-]+")
_METADATA_TEXT = re.compile(r"[\x20-\x7e]*")
_BINARY_SUFFIX: str = "-bin"


@dataclass(frozen=True)
class GrpcOptions:
    """
    :param stream: the method answers with a stream (known without this from a descriptor set).
    :param tls: use TLS with the system's certificates; ``ca_file`` and ``client_cert`` turn it on too.
    :param ca_file: PEM file of the certificate authority to trust instead.
    :param client_cert: PEM file of the client certificate, with ``client_key``.
    :param client_key: PEM file of the client certificate's key.
    :param descriptor_set: file written by ``protoc --include_imports --descriptor_set_out``.
    """

    stream: bool = False
    tls: bool = False
    ca_file: Optional[str] = None
    client_cert: Optional[str] = None
    client_key: Optional[str] = None
    descriptor_set: Optional[str] = None

    @property
    def encrypted(self) -> bool:
        """Whether the connection uses TLS."""
        return bool(self.tls or self.ca_file or self.client_cert)


@dataclass(frozen=True)
class _Call:
    """One call, ready to send."""

    target: str
    path: str
    payload: bytes
    metadata: List[Tuple[str, Any]]
    timeout: Optional[float]
    stream: bool


def _import_grpc() -> Any:
    try:
        import grpc  # type: ignore
        return grpc
    except ImportError as error:
        raise APITesterException(GRPCIO_NOT_INSTALLED) from error


def _read_options(options: Optional[Mapping[str, Any]]) -> GrpcOptions:
    try:
        return GrpcOptions(**(options or {}))
    except TypeError as error:
        names = sorted(option.name for option in fields(GrpcOptions))
        raise APITesterException(f"gRPC options take {names}") from error


def _read_metadata(metadata: Optional[Mapping[str, Any]]) -> List[Tuple[str, Any]]:
    """Check the metadata here: grpcio quotes all of it, credentials included, when it refuses it."""
    pairs: List[Tuple[str, Any]] = []
    for name, value in (metadata or {}).items():
        key = str(name).lower()
        if key.endswith(_BINARY_SUFFIX):
            sent, fits = value, isinstance(value, bytes)
        else:
            sent = str(value)
            fits = _METADATA_TEXT.fullmatch(sent) is not None
        if not fits or not _METADATA_NAME.fullmatch(key):
            raise APITesterException(f"the gRPC metadata {key!r} must be printable ASCII text "
                                     f"(bytes for a name that ends in {_BINARY_SUFFIX})")
        pairs.append((key, sent))
    return pairs


def _pem(path: Optional[str]) -> Optional[bytes]:
    if path is None:
        return None
    try:
        return Path(path).read_bytes()
    except OSError as error:
        raise APITesterException(f"cannot read {path}: {error.strerror}") from error


def _open_channel(grpc: Any, target: str, options: GrpcOptions) -> Any:
    if not options.encrypted:
        return grpc.insecure_channel(target)
    return grpc.secure_channel(target, grpc.ssl_channel_credentials(
        root_certificates=_pem(options.ca_file), private_key=_pem(options.client_key),
        certificate_chain=_pem(options.client_cert)))


def _send(grpc: Any, call: _Call, options: GrpcOptions) -> Tuple[List[bytes], Any]:
    """Return the messages received and the finished call, whatever status it ended with."""
    messages: List[bytes] = []
    with _open_channel(grpc, call.target, options) as channel:
        arguments = {"timeout": call.timeout, "metadata": call.metadata}
        try:
            if call.stream:
                sent = channel.unary_stream(call.path)(call.payload, **arguments)
                messages.extend(sent)
            else:
                sent = channel.unary_unary(call.path).future(call.payload, **arguments)
                messages.append(sent.result())
        except grpc.RpcError:
            apitestka_logger.debug("grpc_method: the call ended with an error status")
        sent.code()  # waits until the status and the trailers are there
        return messages, sent


def _wire_bytes(message: Payload) -> bytes:
    return b"" if message is None else encode_payload(message)


def _json_or_text(content: bytes) -> Any:
    text = content.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except ValueError:
        return text


def _metadata_dict(metadata: Optional[Iterable[Tuple[str, Any]]]) -> Dict[str, str]:
    return {key: base64.b64encode(value).decode("ascii") if isinstance(value, bytes) else value
            for key, value in metadata or ()}


def _body_fields(messages: List[bytes], stream: bool, codec: Optional[ProtobufMethod]) -> Dict[str, Any]:
    """``json`` holds the message, or the list of them for a stream; ``content`` holds the same as bytes."""
    values = [codec.decode(content) if codec else _json_or_text(content) for content in messages]
    if stream:
        return {"json": values, "text": json.dumps(values, ensure_ascii=False), "content": messages}
    if not messages:
        return {"json": None, "text": "", "content": b""}
    text = json.dumps(values[0], ensure_ascii=False) if codec else messages[0].decode("utf-8", errors="replace")
    return {"json": values[0], "text": text, "content": messages[0]}


def _prepare(target: str, method: str, message: Payload, call_settings: Mapping[str, Any],
             options: GrpcOptions) -> Tuple[_Call, Optional[ProtobufMethod]]:
    """Check the call and encode its message."""
    path = _METHOD_PATH.fullmatch(method)
    if path is None:
        raise APITesterException(f"a gRPC method is written package.Service/Method, not {method!r}")
    service, name = path.groups()
    codec = ProtobufMethod(options.descriptor_set, service, name) if options.descriptor_set else None
    return _Call(
        target=target, path=f"/{service}/{name}",
        payload=codec.encode(message) if codec is not None else _wire_bytes(message),
        metadata=_read_metadata(call_settings["metadata"]), timeout=call_settings["timeout"],
        stream=options.stream or (codec is not None and codec.server_streaming)), codec


def _exchange(target: str, method: str, message: Payload, call_settings: Mapping[str, Any],
              options: GrpcOptions) -> dict:
    """Make the call and return its record, whatever status it ended with."""
    grpc = _import_grpc()
    call, codec = _prepare(target, method, message, call_settings, options)
    start_time, started = datetime.now(), perf_counter()
    messages, sent = _send(grpc, call, options)
    elapsed = perf_counter() - started
    return {
        "url": _url(target, method, options), "request_method": "GRPC",
        "status_code": sent.code().name, "status_message": sent.details() or "",
        **_body_fields(messages, call.stream, codec),
        "headers": _metadata_dict(sent.initial_metadata()), "trailers": _metadata_dict(sent.trailing_metadata()),
        "request_body": message if isinstance(message, str) or message is None else repr(message),
        "request_time_sec": elapsed, "start_time": str(start_time), "end_time": str(datetime.now()),
    }


def _url(target: str, method: str, options: GrpcOptions) -> str:
    return f"{'grpcs' if options.encrypted else 'grpc'}://{target}/{method.removeprefix('/')}"


def _judge(record: dict, checks: Optional[dict]) -> None:
    status = record["status_code"]
    if status != STATUS_OK and not status_is_expected(status, checks):
        raise APITesterException(f"gRPC status {status}: {record['status_message']}")
    if checks is not None:
        check_result(record, checks)


def test_api_method_grpc(
    target: str,
    method: str,
    message: Payload = None,
    metadata: Optional[Mapping[str, Any]] = None,
    timeout: Optional[float] = DEFAULT_GRPC_TIMEOUT_SECONDS,
    result_check_dict: Optional[dict] = None,
    options: Optional[Mapping[str, Any]] = None,
) -> dict:
    """
    Call one gRPC method and return its record; it is also kept in ``test_record_instance``.

    The record has ``status_code`` (``"OK"``, ``"NOT_FOUND"``...), ``status_message``, ``json`` (a list for a
    stream), ``text``, ``content``, ``headers``, ``trailers`` and ``request_time_sec``.

    :param target: ``host:port``.
    :param method: ``package.Service/Method``.
    :param message: the request; nothing means an empty message.
    :param metadata: names and values to send along; ``bytes`` for a name that ends in ``-bin``.
    :param timeout: seconds for the whole call, streams included.
    :param result_check_dict: checks as for an HTTP response. Any status but ``OK`` fails the call unless
                              ``status_code`` names it.
    :param options: the fields of :class:`GrpcOptions`.
    :raises APITesterException: when the call cannot be made or ends with a status that was not expected.
    :raises APIAssertException: when a check does not hold.
    """
    apitestka_logger.info(f"grpc_method test_api_method_grpc target: {scrub(target)} method: {method} "
                          f"metadata: {sorted(metadata or {})} timeout: {timeout}")
    settings = GrpcOptions()
    try:
        settings = _read_options(options)
        record = _exchange(target, method, message, {"metadata": metadata, "timeout": timeout}, settings)
        _judge(record, result_check_dict)
    except Exception as error:
        shown = type(error).__name__ if isinstance(error, APIAssertException) else describe_error(error)
        apitestka_logger.error(f"grpc_method failed: {shown}")
        test_record_instance.add_failure([
            {"http_method": "GRPC", "test_url": _url(target, method, settings), "message": message,
             "result_check_dict": result_check_dict}, repr(error)])
        raise
    test_record_instance.test_record_list.append(record)
    return record
