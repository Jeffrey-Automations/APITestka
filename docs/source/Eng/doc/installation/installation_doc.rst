============
Installation
============

APITestka needs Python 3.11 or later and runs on Windows, macOS and Linux.

.. code-block:: bash

   pip install je_api_testka
   apitestka --help

This installs the ``apitestka`` command, the Python package ``je_api_testka`` and a pytest plugin. The package depends on
``requests``, ``Flask``, ``httpx``, ``defusedxml`` and ``je_action_core``.

Extras
------

What only some projects need is an extra. A feature that is missing its extra says which one to install.

.. list-table::
   :header-rows: 1
   :widths: 21 79

   * - Extra
     - What it adds
   * - ``gui``
     - The desktop window (``PySide6==6.12.1``)
   * - ``websocket``
     - WebSocket requests and the WebSocket mock
   * - ``grpc``
     - gRPC requests and the gRPC mock
   * - ``schema``
     - JSON Schema and JSONPath checks
   * - ``yaml``
     - OpenAPI documents written in YAML
   * - ``security``
     - JWT and AWS SigV4 helpers
   * - ``otel``
     - OpenTelemetry tracing
   * - ``mcp``
     - The MCP server for Claude and other clients
   * - ``ai``
     - The Anthropic backend for generated tests and data

.. code-block:: bash

   pip install "je_api_testka[schema,yaml]"

Three things come from other packages:

* HTTP/2 needs ``pip install "httpx[http2]"``.
* Sending traces with ``otlp`` needs ``opentelemetry-exporter-otlp-proto-http``.
* Load tests need `LoadDensity <https://github.com/Jeffrey-Automations/LoadDensity>`__, ``pip install je_load_density``.

The window on Linux
-------------------

Qt needs a few system libraries that a minimal installation does not have:

.. code-block:: bash

   sudo apt-get install libegl1 libgl1 libx11-6 libxkbcommon0 libfontconfig1 libfreetype6

Shell completion
----------------

.. code-block:: bash

   apitestka completion bash >> ~/.bashrc                         # also: zsh, fish, powershell

Development version
-------------------

``je_api_testka_dev`` is built from the ``dev`` branch. It installs the same modules as ``je_api_testka``, so use one of the two in
an environment, not both.

From a checkout:

.. code-block:: bash

   git clone https://github.com/Jeffrey-Automations/APITestka.git
   cd APITestka
   pip install -r dev_requirements.txt
   pytest

Next
----

:doc:`Send your first request <../quick_start/quick_start_doc>`, or follow the :doc:`tutorial <../getting_started/getting_started_doc>` from a login to a report.
