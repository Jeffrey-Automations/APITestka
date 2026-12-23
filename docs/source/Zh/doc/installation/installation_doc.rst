====
安裝
====

APITestka 需要 Python 3.11 以上，可在 Windows、macOS 與 Linux 執行。

.. code-block:: bash

   pip install je_api_testka
   apitestka --help

安裝後會有 ``apitestka`` 指令、Python 套件 ``je_api_testka`` 與一個 pytest 外掛。套件依賴 ``requests``、``Flask``、``httpx``、
``defusedxml`` 與 ``je_action_core``。

Extra
-----

只有部分專案需要的功能放在 extra 裡。缺少 extra 時，該功能會告訴你要安裝哪一個。

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Extra
     - 內容
   * - ``gui``
     - 桌面視窗（``PySide6==6.12.1``）
   * - ``websocket``
     - WebSocket 請求與 WebSocket 模擬伺服器
   * - ``grpc``
     - gRPC 請求與 gRPC 模擬伺服器
   * - ``schema``
     - JSON Schema 與 JSONPath 檢查
   * - ``yaml``
     - 以 YAML 撰寫的 OpenAPI 文件
   * - ``security``
     - JWT 與 AWS SigV4 輔助函式
   * - ``otel``
     - OpenTelemetry 追蹤
   * - ``mcp``
     - 給 Claude 與其他用戶端使用的 MCP server
   * - ``ai``
     - 用來產生測試與資料的 Anthropic 後端

.. code-block:: bash

   pip install "je_api_testka[schema,yaml]"

另外有三項來自其他套件：

* HTTP/2 需要 ``pip install "httpx[http2]"``。
* 以 ``otlp`` 送出追蹤資料需要 ``opentelemetry-exporter-otlp-proto-http``。
* 負載測試需要 `LoadDensity <https://github.com/Jeffrey-Automations/LoadDensity>`__，即 ``pip install je_load_density``。

在 Linux 使用視窗
-----------------

Qt 需要幾個系統函式庫，精簡安裝的系統通常沒有：

.. code-block:: bash

   sudo apt-get install libegl1 libgl1 libx11-6 libxkbcommon0 libfontconfig1 libfreetype6

Shell 補全
----------

.. code-block:: bash

   apitestka completion bash >> ~/.bashrc                         # also: zsh, fish, powershell

開發版
------

``je_api_testka_dev`` 由 ``dev`` 分支建置。它安裝的模組與 ``je_api_testka`` 相同，所以同一個環境只能擇一安裝。

從原始碼安裝：

.. code-block:: bash

   git clone https://github.com/Jeffrey-Automations/APITestka.git
   cd APITestka
   pip install -r dev_requirements.txt
   pytest

下一步
------

:doc:`送出第一個請求 <../quick_start/quick_start_doc>`，或跟著\ :doc:`教學 <../getting_started/getting_started_doc>`\ 從登入做到報告。
