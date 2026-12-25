=============
Configuration
=============

There is no configuration file. A run is described by its command line, and these environment variables apply to every way to
start.

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Variable
     - What it does
   * - ``APITESTKA_ALLOWED_PACKAGES``
     - Packages, separated by commas, that ``AT_add_package_to_executor`` may load; see :doc:`Action files <../executor/executor_doc>`
   * - ``APITESTKA_LOG_FILE``
     - Where the log is written
   * - ``APITESTKA_SOCKET_TOKEN``
     - The secret the :doc:`socket server <../socket_server/socket_server_doc>` asks for
   * - ``APITESTKA_OTEL``
     - ``1``, ``console`` or ``otlp``: trace every request, see :doc:`Reports <../report/report_doc>`
   * - ``APITESTKA_AI_BACKEND``
     - ``noop`` or ``anthropic``, see :doc:`AI backend <../ai/ai_doc>`
   * - ``APITESTKA_AI_MODEL``, ``APITESTKA_AI_EFFORT``
     - Model and effort of the ``anthropic`` backend
   * - ``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN``
     - Credentials of the ``anthropic`` backend, read by its SDK
   * - ``TEST_PIONEER_ARTIFACT_DIR``
     - Folder for reports, set by TestPioneer; see :doc:`Continuous integration <../ci/ci_doc>`

They are read when the package is imported or first needed, so set them before the program starts.

The log
-------

The log is ``~/.je_api_testka/logs/APITestka.log``. It names commands, methods, URLs and errors. Header values, bodies, cookies
and variables are never written to it, and passwords, tokens and keys inside a URL are masked. Every process appends to the
same file; one larger than 10 MB is moved to ``APITestka.log.1`` at the next start.

.. code-block:: bash

   APITESTKA_LOG_FILE=run.log apitestka run tests/

What a run leaves behind
------------------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - File
     - Written by
   * - The log
     - Every process
   * - Reports, cassettes, contracts, trend databases
     - Only where you name them
   * - ``__snapshots__/``
     - ``assert_snapshot``
   * - Theme, language and window size
     - The GUI, in the settings of the operating system
