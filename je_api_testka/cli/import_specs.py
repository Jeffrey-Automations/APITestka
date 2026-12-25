"""
OpenAPI 3.x and Postman 2.1 collection importers.

Both functions return a list of ``["AT_test_api_method", {...}]`` actions that
``execute_action`` runs as they are.
"""
from __future__ import annotations

from typing import Any, List

from je_api_testka.integrations.postman_import import ImportedActions, import_collection
from je_api_testka.spec.openapi_actions import openapi_actions
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.file_process.document_file import read_document
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

AUTO: str = "auto"
OPENAPI: str = "openapi"
POSTMAN: str = "postman"
SPEC_FORMATS = (AUTO, OPENAPI, POSTMAN)
UNSUPPORTED_SPEC_FORMAT: str = "Unsupported spec format. Choose 'openapi' or 'postman'."
UNKNOWN_DOCUMENT: str = "this is neither an OpenAPI 3 document nor a Postman collection"
SWAGGER_DOCUMENT: str = "Swagger 2.0 is not supported; convert the document to OpenAPI 3 first"


def convert_openapi(spec: dict, base_url: str = "") -> List[list]:
    """
    Convert an OpenAPI 3.x dict into a list of executor actions, one per operation.

    Each action carries example parameters and body and expects the documented success status;
    see :mod:`je_api_testka.spec.openapi_actions`.
    """
    apitestka_logger.info("import_specs convert_openapi")
    return openapi_actions(spec, base_url)


def convert_postman(collection: dict) -> List[list]:
    """Convert a Postman 2.1 collection dict into executor actions; what is left out is logged."""
    apitestka_logger.info("import_specs convert_postman")
    result = import_collection(collection)
    for note in result.notes:
        apitestka_logger.warning(f"import_specs convert_postman {note}")
    return result.actions


def spec_format_of(document: Any) -> str:
    """
    Tell an OpenAPI document from a Postman collection.

    :raises APITesterException: when it is neither.
    """
    if isinstance(document, dict):
        if "swagger" in document:
            raise APITesterException(SWAGGER_DOCUMENT)
        if "openapi" in document or "paths" in document:
            return OPENAPI
        if "item" in document:
            return POSTMAN
    raise APITesterException(UNKNOWN_DOCUMENT)


def import_spec_file(input_path: str, spec_format: str = AUTO, base_url: str = "") -> ImportedActions:
    """
    Read a JSON or YAML file and convert it; ``base_url`` is for OpenAPI only.

    :raises APITesterException: for a document of another kind.
    :raises OSError: when the file cannot be read.
    :raises ValueError: when it is not valid JSON or YAML.
    """
    document = read_document(input_path)
    wanted = spec_format_of(document) if spec_format == AUTO else spec_format
    if wanted == OPENAPI:
        return ImportedActions(actions=convert_openapi(document, base_url))
    if wanted == POSTMAN:
        return import_collection(document)
    raise APITesterException(UNSUPPORTED_SPEC_FORMAT)


def convert_spec_file(input_path: str, spec_format: str = AUTO, base_url: str = "") -> List[list]:
    """:func:`import_spec_file`, for the actions only."""
    return import_spec_file(input_path, spec_format, base_url).actions
