from __future__ import annotations

import threading
from typing import Optional, Tuple

from flask.app import Flask
from werkzeug.serving import BaseWSGIServer, make_server

from je_api_testka.utils.exception.exception_tags import get_bad_api_router_setting
from je_api_testka.utils.exception.exceptions import MockServerException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger
from je_api_testka.utils.mock_server.dynamic_router import DynamicRouter
from je_api_testka.utils.mock_server.fault_injection import FaultInjector
from je_api_testka.utils.mock_server.openapi_loader import register_openapi_routes
from je_api_testka.utils.mock_server.proxy_recorder import attach_proxy
from je_api_testka.utils.mock_server.stateful_store import StatefulStore
from je_api_testka.utils.mock_server.template_response import make_template_view
from je_api_testka.utils.mock_server.webhook_receiver import WebhookReceiver


class FlaskMockServer:

    def __init__(self, host, port):
        """
        初始化模擬伺服器
        Initialize mock server

        :param host: 模擬伺服器的主機名稱 / Mock server host name
        :param port: 模擬伺服器的埠號 / Mock server port
        """
        # Mock server intended for local API testing only; no form auth surface,
        # no CSRF token mechanism is applicable. Not for production use.
        self.app = Flask(__name__)  # NOSONAR S4502
        self.host = host
        self.port = port
        self.state = StatefulStore()
        self.fault_injector = FaultInjector()
        self.dynamic_router = DynamicRouter()
        self.webhook_receiver = WebhookReceiver()
        self._background: Optional[Tuple[BaseWSGIServer, threading.Thread]] = None

    @classmethod
    def api_testka_index_function(cls) -> str:
        """
        預設首頁路由函式
        Default index route function
        """
        apitestka_logger.info("FlaskMockServer api_testka_index_function")
        return "APITestka main index"

    def add_dynamic_route(self, rule: str, methods=None) -> None:
        """Register a single endpoint backed by the configured DynamicRouter."""
        apitestka_logger.info(f"FlaskMockServer add_dynamic_route rule: {rule}")
        view = self.fault_injector.wrap(self.dynamic_router.dispatch)
        methods = methods or ["GET"]
        self.app.route(rule, methods=methods, endpoint=f"dynamic {'|'.join(methods)} {rule}")(view)

    def load_openapi(self, spec: dict) -> dict:
        """Mass-register endpoints from an OpenAPI 3.x document."""
        apitestka_logger.info("FlaskMockServer load_openapi")
        return register_openapi_routes(self, spec)

    def add_template_route(self, rule: str, body_template, status: int = 200,
                           methods=None) -> None:
        """Register a route whose body is rendered through {{var}} templating."""
        apitestka_logger.info(f"FlaskMockServer add_template_route rule: {rule}")
        view = make_template_view(body_template, status=status)
        methods = methods or ["GET"]
        # The endpoint names both, so one path can answer each method differently.
        self.app.route(rule, methods=methods, endpoint=f"template {'|'.join(methods)} {rule}")(view)

    def add_webhook(self, route: str = "/webhook") -> None:
        """Register a webhook capture endpoint."""
        self.webhook_receiver.attach(self.app, route=route)

    def add_proxy(self, upstream_base: str, cassette_path: str,
                  route: str = "/proxy/<path:upstream_path>",
                  replay_only: bool = False) -> None:
        """Mount a record-replay proxy."""
        attach_proxy(self.app, upstream_base, cassette_path, route=route,
                     replay_only=replay_only)

    def add_router(self, rule_and_function_dict: dict, **kwargs) -> None:
        """
        新增路由到 Flask 應用程式
        Add routes to Flask application

        :param rule_and_function_dict: 字典格式 {"路徑(path)": 對應函式}
                                       Dictionary {"path": function}
        :param kwargs: 可選參數，例如 methods=["GET", "POST"]
                       Optional parameters, e.g., methods=["GET", "POST"]
        """
        apitestka_logger.info(
            "FlaskMockServer add_router "
            f"rules: {list(rule_and_function_dict)} kwargs: {kwargs}"
        )
        for rule, function in rule_and_function_dict.items():
            if isinstance(rule, str) and callable(function):
                # 將路由與函式綁定到 Flask 應用程式
                # Bind route and function to Flask application
                self.app.route(rule, **kwargs)(function)
            else:
                # 若路由或函式型態錯誤，拋出自訂例外
                # Raise custom exception if route or function type is invalid
                apitestka_logger.error(
                    f"add_router, rules: {list(rule_and_function_dict)}, params: {kwargs}, "
                    f"failed: {MockServerException(get_bad_api_router_setting)}"
                )
                raise MockServerException(get_bad_api_router_setting)

    def start_mock_server(self) -> None:
        """
        啟動模擬伺服器
        Start mock server
        """
        apitestka_logger.info("FlaskMockServer start_mock_server")
        # 預設加入首頁路由 / Add default index route
        self.add_router(
            {"/": self.api_testka_index_function},
            methods=["GET"]
        )
        # 啟動 Flask 應用程式 / Run Flask application
        self.app.run(self.host, self.port)

    @property
    def is_running(self) -> bool:
        """
        背景伺服器是否正在執行
        True while the server :meth:`start_in_background` started is serving
        """
        return self._background is not None

    def start_in_background(self) -> str:
        """
        在背景執行緒啟動伺服器，直到呼叫 stop；連接埠 0 代表任一可用連接埠
        Serve on a daemon thread until :meth:`stop`; port 0 takes any free port

        :return: 伺服器網址 / the server's base URL
        :raises MockServerException: 已經啟動，或無法使用該位址 / when it already runs or cannot use the address
        """
        if self._background is not None:
            raise MockServerException(f"the mock server already runs on {self.host}:{self.port}")
        if not any(rule.rule == "/" for rule in self.app.url_map.iter_rules()):
            self.add_router({"/": self.api_testka_index_function}, methods=["GET"])
        try:
            server = make_server(self.host, self.port, self.app, threaded=True)
        except (OSError, SystemExit) as error:  # werkzeug exits the process when the port is taken
            raise MockServerException(f"cannot serve on {self.host}:{self.port}; is the port in use?") from error
        self.port = server.server_port
        thread = threading.Thread(target=server.serve_forever, name="apitestka-http-mock", daemon=True)
        thread.start()
        self._background = (server, thread)
        apitestka_logger.info(f"FlaskMockServer start_in_background port: {self.port}")
        # A mock for the local machine; there is no certificate to serve HTTPS with.
        return f"http://{self.host}:{self.port}"  # NOSONAR S5332

    def stop(self) -> None:
        """
        停止背景伺服器並釋放連接埠；沒有啟動時不做任何事
        Stop the background server and free its port; does nothing when none runs
        """
        if self._background is None:
            return
        server, thread = self._background
        self._background = None
        server.shutdown()
        thread.join()
        server.server_close()
        apitestka_logger.info(f"FlaskMockServer stop port: {self.port}")


# 建立全域模擬伺服器實例，預設 host=localhost, port=8090
# Create global mock server instance, default host=localhost, port=8090
flask_mock_server_instance = FlaskMockServer("localhost", 8090)
