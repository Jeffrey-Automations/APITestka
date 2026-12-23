"""
Protobuf messages from a descriptor set, without generated code.

The file comes from ``protoc --include_imports --descriptor_set_out=api.binpb api.proto``. ``protobuf`` is
optional (the ``grpc`` extra) and imported lazily.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from je_api_testka.utils.exception.exceptions import APITesterException

PROTOBUF_NOT_INSTALLED: str = "a descriptor set needs protobuf. Install with `pip install je_api_testka[grpc]`."


class ProtobufMethod:
    """Turns JSON values into the request message of one method, and its response messages into JSON values."""

    def __init__(self, descriptor_set: str, service: str, method: str) -> None:
        try:
            from google.protobuf import descriptor_pb2, descriptor_pool, json_format, message, message_factory
        except ImportError as error:
            raise APITesterException(PROTOBUF_NOT_INSTALLED) from error
        self._json_format = json_format
        self._pool = descriptor_pool.DescriptorPool()
        try:
            files = descriptor_pb2.FileDescriptorSet.FromString(Path(descriptor_set).read_bytes())
            for file in files.file:
                self._pool.AddSerializedFile(file.SerializeToString())
        except (OSError, TypeError, message.DecodeError) as error:
            raise APITesterException(
                f"cannot read the descriptor set {descriptor_set} (was it written with --include_imports?): "
                f"{error}") from error
        try:
            described = self._pool.FindServiceByName(service).methods_by_name[method]
        except KeyError as error:
            raise APITesterException(f"{descriptor_set} has no method {service}/{method}") from error
        if described.client_streaming:
            raise APITesterException(f"{service}/{method} takes a stream of requests, which is not supported")
        self.server_streaming: bool = described.server_streaming
        self._request = message_factory.GetMessageClass(described.input_type)
        self._response = message_factory.GetMessageClass(described.output_type)

    def encode(self, value: Any) -> bytes:
        """Return the serialized request for a JSON object (``None`` is an empty message)."""
        try:
            request = self._json_format.ParseDict(value or {}, self._request(), descriptor_pool=self._pool)
        except self._json_format.ParseError as error:
            raise APITesterException(f"the message does not fit {self._request.DESCRIPTOR.full_name}: "
                                     f"{error}") from error
        return request.SerializeToString()

    def decode(self, content: bytes) -> Any:
        """
        Return a response as a JSON object with the field names of the ``.proto`` file.

        Fields left at their default are included; 64-bit integers are strings, as in protobuf's JSON mapping.
        """
        return self._json_format.MessageToDict(
            self._response.FromString(content), preserving_proto_field_name=True,
            always_print_fields_with_no_presence=True, descriptor_pool=self._pool)
