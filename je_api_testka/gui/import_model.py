"""Qt-free model behind the GUI's import page: a cURL command or a file becomes request actions."""
from __future__ import annotations

from pathlib import Path

from je_api_testka.cli.import_specs import import_spec_file
from je_api_testka.integrations.curl_import import curl_to_action
from je_api_testka.integrations.har_import import convert_har
from je_api_testka.integrations.postman_import import ImportedActions
from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.file_process.document_file import read_document


def import_curl(command: str) -> ImportedActions:
    """
    Convert one cURL command; line breaks after ``\\`` or ``^`` are fine.

    :raises APITesterException: when it is not a cURL command.
    """
    text = command.strip().replace("\\\n", " ").replace("^\n", " ")
    try:
        return ImportedActions(actions=[curl_to_action(text)])
    except ValueError as error:  # an open quote
        raise APITesterException(f"cannot read the cURL command: {error}") from error


def _is_har(path: str) -> bool:
    document = read_document(path)
    return isinstance(document, dict) and "log" in document


def import_file(path: str, base_url: str = "") -> ImportedActions:
    """
    Convert an OpenAPI document, a Postman collection or a HAR recording, whichever the file is.

    :param base_url: for OpenAPI, instead of the document's server.
    :raises APITesterException: when it is none of them, or cannot be read.
    """
    try:
        if _is_har(path):
            return ImportedActions(actions=convert_har(path))
        return import_spec_file(path, base_url=base_url)
    except (OSError, ValueError) as error:
        raise APITesterException(f"{Path(path).name}: {error}") from error
