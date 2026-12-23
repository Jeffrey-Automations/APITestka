=============
Socket Server
=============

Socket server 會執行其他程式透過 TCP 送來的動作清單。連得上它的人就能執行動作，所以請把它放在 ``localhost`` 或可信任的網路，並要求
密碼。

.. code-block:: bash

   APITESTKA_SOCKET_TOKEN=... python -m je_api_testka.utils.socket_server.api_testka_socket_server localhost 9939

.. code-block:: python

   import json
   import os
   import socket

   from je_api_testka import start_apitestka_socket_server

   secret = os.environ["MY_SECRET"]
   server = start_apitestka_socket_server(host="localhost", port=9939, secret=secret)

   with socket.create_connection(("localhost", 9939)) as client:
       client.sendall(f"AUTH {secret}\n{json.dumps([['AT_fake_uuid']])}".encode("utf-8"))
       print(client.recv(8192).decode("utf-8"))

* 請求的第一行是 ``AUTH <secret>``，後面是動作清單。其他內容一律回答 ``auth error``，不會執行。沒有設定密碼時，請求只有動作清單。
* 密碼是不含空白的 ASCII 文字。連線沒有加密，所以密碼不能取代可信任的網路。
* 在其他機器連得到的位址上啟動而沒有密碼時，日誌會有警告。
* 送出 ``quit_server`` 而不是動作清單時，伺服器會結束。
* 日誌只記錄請求的大小，不記錄內容。
* :doc:`套件閘門 <../executor/executor_doc>`\ 在這裡同樣關閉。
