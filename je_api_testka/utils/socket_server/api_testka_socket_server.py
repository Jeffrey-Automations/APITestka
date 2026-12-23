"""
The APITestka socket server (port 9939): je_action_core's plain TCP action server running ``execute_action``.

A client sends one JSON action list per connection and reads one line per result, then
``Return_Data_Over_JE``; ``quit_server`` stops the server.

Whoever can connect can run actions. With a secret (the ``secret`` argument or the environment variable
``APITESTKA_SOCKET_TOKEN``) a request must start with the line ``AUTH <secret>``; the connection is not
encrypted, so the secret does not replace a trusted network.
"""
import argparse
import ipaddress
import os
import time

from je_action_core import (
    ActionRequestHandler,
    ActionTCPServer,
    ReplyMessages,
    SecretHeaderRequestHandler,
    SocketServerSettings,
    start_action_socket_server,
)

from je_api_testka.utils.exception.exceptions import APITesterException
from je_api_testka.utils.executor.action_executor import execute_action
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.logging.redaction import scrub

_DEFAULT_HOST = "localhost"
_DEFAULT_PORT = 9939
_QUIT_POLL_SECONDS = 0.2
#: Environment variable with the secret a request must carry; unset or empty means none.
SECRET_VARIABLE = "APITESTKA_SOCKET_TOKEN"  # nosec B105 - the name of the variable

# The names this module has always exported.
TCPServer = ActionTCPServer
TCPServerHandler = ActionRequestHandler


def _log_error(message: str) -> None:
    apitestka_logger.error(scrub(message))


def _is_loopback(host: str) -> bool:
    if host.lower() == _DEFAULT_HOST:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:  # another host name, or "" for every interface
        return False


def _checked_secret(secret: str | None) -> str | None:
    """The secret to ask for; a value no client could send is refused instead of locking everyone out."""
    if secret is None:
        secret = os.environ.get(SECRET_VARIABLE) or None
    if secret is not None and (not secret or not secret.isascii() or secret.split() != [secret]):
        raise APITesterException("the socket secret must be ASCII text without whitespace")
    return secret


def start_apitestka_socket_server(host: str = _DEFAULT_HOST, port: int = _DEFAULT_PORT,
                                  secret: str | None = None) -> ActionTCPServer:
    """
    啟動 TCP Socket 伺服器
    Start TCP socket server

    Binds exactly ``host`` and ``port``; the command line is read only by :func:`main`.

    :param host: 伺服器主機 / Server host
    :param port: 伺服器埠號 / Server port
    :param secret: 請求第一行必須是 ``AUTH <secret>``；預設讀取環境變數 ``APITESTKA_SOCKET_TOKEN``
                   A request must start with the line ``AUTH <secret>``; read from the environment
                   variable ``APITESTKA_SOCKET_TOKEN`` by default
    :return: TCPServer 實例 / TCPServer instance
    :raises APITesterException: 密鑰為空、含空白或非 ASCII 字元
                                when the secret is empty or has whitespace or non-ASCII characters
    """
    secret = _checked_secret(secret)
    apitestka_logger.info(
        f"api_testka_socket_server.py start_apitestka_socket_server host: {host} port: {port}"
    )
    if secret is None and not _is_loopback(host):
        apitestka_logger.warning(
            f"the socket server on {host or 'every interface'} runs the actions of anyone who can connect; "
            f"set {SECRET_VARIABLE}")
    # The document is not logged: it can carry credentials.
    settings = SocketServerSettings(
        execute=execute_action, log_info=apitestka_logger.info, log_error=_log_error, secret=secret,
        messages=ReplyMessages(log_command="socket request of {size} characters"))
    handler = ActionRequestHandler if secret is None else SecretHeaderRequestHandler
    return start_action_socket_server(host, port, settings, handler)


def _parse_cli_address(argv: list[str] | None) -> tuple[str, int]:
    """Host and port from ``[host [port]]`` command-line arguments (``None`` reads ``sys.argv``)."""
    parser = argparse.ArgumentParser(
        prog="python -m je_api_testka.utils.socket_server.api_testka_socket_server",
        description="Run the APITestka socket server until a client sends quit_server.")
    parser.add_argument("host", nargs="?", default=_DEFAULT_HOST)
    parser.add_argument("port", nargs="?", type=int, default=_DEFAULT_PORT)
    args = parser.parse_args(argv)
    return args.host, args.port


def main(argv: list[str] | None = None) -> None:
    """Start the server from the command line and block until a client sends ``quit_server``."""
    host, port = _parse_cli_address(argv)
    server = start_apitestka_socket_server(host, port)
    while not server.close_flag:
        time.sleep(_QUIT_POLL_SECONDS)


if __name__ == "__main__":
    main()
