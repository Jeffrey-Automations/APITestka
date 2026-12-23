=============================
遠端自動化（Socket 伺服器）
=============================

APITestka 內建 TCP Socket 伺服器，用於遠端命令執行。

啟動伺服器
----------

.. code-block:: python

   from je_api_testka import start_apitestka_socket_server

   # 啟動 Socket 伺服器（預設：localhost:9939）
   server = start_apitestka_socket_server(host="localhost", port=9939)

用戶端可透過 TCP 傳送 JSON 格式的動作列表，伺服器會執行並回傳結果。
傳送 ``quit_server`` 可關閉伺服器。

CLI 用法
--------

.. code-block:: bash

   python -m je_api_testka.utils.socket_server.api_testka_socket_server localhost 9939

要求密鑰
--------

連得上伺服器的人就能執行 action。設定密鑰後，請求的第一行必須是 ``AUTH <secret>``，後面才是 action 清單或
``quit_server``；其他內容一律回答 ``auth error``，不會執行。

.. code-block:: bash

   APITESTKA_SOCKET_TOKEN=... python -m je_api_testka.utils.socket_server.api_testka_socket_server

.. code-block:: python

   server = start_apitestka_socket_server(secret=os.environ["MY_SECRET"])   # 不用環境變數時

   client.sendall(f"AUTH {secret}\n{json.dumps(actions)}".encode("utf-8"))

密鑰是不含空白的 ASCII 文字。連線沒有加密，所以密鑰不能取代可信任的網路：在其他機器連得到的位址上啟動而沒有密鑰時，
日誌會有警告。日誌只記錄請求的大小，不記錄內容。
