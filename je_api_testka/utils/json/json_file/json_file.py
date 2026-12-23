"""Action files: je_action_core's JSON reader and writer with APITestka's exception and messages."""
from typing import Any

from je_action_core import ActionJsonFile, JsonFileMessages, JsonFileSettings

from je_api_testka.utils.exception.exception_tags import cant_find_json_error, cant_save_json_error
from je_api_testka.utils.exception.exceptions import APITesterJsonException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

_json_file = ActionJsonFile(JsonFileSettings(
    error=APITesterJsonException,
    messages=JsonFileMessages(missing=f"{cant_find_json_error}: {{path}}",
                              unreadable=f"{cant_find_json_error}: {{path}}: {{error}}",
                              unwritable=f"{cant_save_json_error}: {{path}}: {{error}}"),
    log_info=apitestka_logger.info,
))


def read_action_json(json_file_path: str) -> Any:
    """
    Read a JSON file as UTF-8.

    :param json_file_path: path of the file.
    :return: what the file holds.
    :raises APITesterJsonException: when the file is missing, cannot be read or is not JSON; the cause is chained.
    """
    return _json_file.read(json_file_path)


def write_action_json(json_save_path: str, action_json: Any) -> None:
    """
    Write actions, or any other JSON value, as UTF-8 with non-ASCII text kept as it is.

    :param json_save_path: path of the file.
    :param action_json: what to write.
    :raises APITesterJsonException: when the file cannot be written, or the value is no JSON; the file is then left
        as it was, and the cause is chained.
    """
    _json_file.write(json_save_path, action_json)
