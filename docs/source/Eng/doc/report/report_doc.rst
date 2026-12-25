=======
Reports
=======

A report shows what is in the :doc:`test record <../test_record/test_record_doc>`. The shortest way is an option of the run:

.. code-block:: bash

   apitestka run tests/ --report html:run --report junit:junit.xml

.. list-table::
   :header-rows: 1
   :widths: 17 19 33 31

   * - Format
     - ``--report``
     - Python
     - Files
   * - HTML page
     - ``html:run``
     - ``generate_html_report("run")``
     - ``run.html``
   * - JSON
     - ``json:run``
     - ``generate_json_report("run")``
     - ``run_success.json``, ``run_failure.json``
   * - XML
     - ``xml:run``
     - ``generate_xml_report("run")``
     - ``run_success.xml``, ``run_failure.xml``
   * - JUnit, for CI systems
     - ``junit:junit.xml``
     - ``generate_junit_report("junit.xml")``
     - ``junit.xml``
   * - Markdown, for a comment
     - ``markdown:run.md``
     - ``generate_markdown_report("run.md")``
     - ``run.md``
   * - Allure results
     - ``allure:allure-results``
     - ``generate_allure_report("allure-results")``
     - A folder for ``allure generate``
   * - shields.io badge
     - 
     - ``generate_badge("badge.json")``
     - ``badge.json``

.. code-block:: python

   from je_api_testka import generate_html_report, generate_json_report, generate_xml_report
   from je_api_testka.utils.generate_report.allure_report import generate_allure_report
   from je_api_testka.utils.generate_report.badge import generate_badge
   from je_api_testka.utils.generate_report.junit_report import generate_junit_report
   from je_api_testka.utils.generate_report.markdown_report import generate_markdown_report

The folder of a report must exist, except that of the Allure results. A report that cannot be written raises ``OSError``.
``apitestka summary run`` prints the counts and the last failures of a saved JSON report.

Credentials
-----------

Every report masks what goes by the name of a credential (``password``, ``access_token``, ``client_secret``, ``X-Api-Key``,
``Authorization`` and similar) in headers, URLs and JSON, form, XML or plain bodies, every cookie value, and a token or a name and
password after ``Bearer`` or ``Basic`` wherever it appears. Any other secret under another name, or in the path of a URL, looks like
data and stays visible, so look through a report before you share it.

.. code-block:: python

   from je_api_testka import set_report_masking

   set_report_masking(False)          # or: apitestka run tests/ --report html:run --show-secrets

An action file cannot turn the masking off.

Compare two runs
----------------

.. code-block:: python

   from je_api_testka.utils.generate_report.run_diff import diff_runs

   change = diff_runs("yesterday_failure.json", "today_failure.json")
   change.new_failures, change.new_passes, change.still_failing

Trends
------

``apitestka trend`` stores the response times of each run per endpoint and says when one became slow:

.. code-block:: bash

   apitestka run tests/ --report json:run
   apitestka trend record --report run_success.json --label build-128 --openapi openapi.json
   apitestka trend check                          # exit status 1 when an endpoint became slow
   apitestka trend report -o trends.html

An endpoint is the method and the path with its identifiers taken out: the template of the OpenAPI document when one is given,
otherwise ``/items/42`` becomes ``/items/{id}``. The database is ``apitestka_trend.sqlite``; ``apitestka trend --db FILE ...`` names
another one.

The last run is compared with the median of the runs before it. An endpoint is slow when all of these hold:

.. list-table::
   :header-rows: 1
   :widths: 19 15 71

   * - Option of ``check``
     - Default
     - Meaning
   * - ``--metric``
     - ``p95_ms``
     - What to compare: also ``mean_ms``, ``p50_ms``, ``max_ms``
   * - ``--window``
     - 20
     - How many earlier runs count
   * - ``--min-history``
     - 5
     - Runs needed before anything is judged
   * - ``--min-increase``
     - 0.2
     - At least 20 % slower than the median
   * - ``--min-delta-ms``
     - 5
     - And at least 5 ms slower
   * - ``--threshold``
     - 3.5
     - And this far outside the usual spread: ``0.6745 * (value - median) / MAD``, where MAD is the median absolute deviation

When earlier runs all took the same time, only the two increases count. An endpoint that became faster is never reported.

.. code-block:: python

   from je_api_testka.utils.generate_report.latency_trends import (
       AnomalyPolicy, assert_no_latency_anomalies, detect_latency_anomalies, record_endpoint_latencies,
   )
   from je_api_testka.utils.generate_report.trend_report import generate_trend_report

   record_endpoint_latencies("trend.sqlite", run_label="build-128")
   for verdict in detect_latency_anomalies("trend.sqlite", AnomalyPolicy(metric="p95_ms")):
       print(verdict.endpoint, verdict.status, verdict.latest, verdict.baseline_median)
   assert_no_latency_anomalies("trend.sqlite")
   generate_trend_report("trends.html", "trend.sqlite")

In action files, ``policy`` takes the same fields:

.. code-block:: json

   ["AT_assert_no_latency_anomalies", {"db_path": "trend.sqlite", "policy": {"metric": "p95_ms", "window": 10}}]

``record_current_run("trend.sqlite")`` and ``list_trend_rows("trend.sqlite")`` of ``trend_store`` keep only the counts of each run.

Tracing
-------

With the ``otel`` extra, every ``requests``, ``httpx`` and GraphQL request can be an OpenTelemetry span with ``http.method``, ``http.url``
(credentials masked) and ``http.status_code``. A 4xx or 5xx, and a request without an answer, is marked as an error.

.. code-block:: bash

   APITESTKA_OTEL=1 opentelemetry-instrument apitestka run tests/     # to the provider that is in place
   APITESTKA_OTEL=console apitestka run tests/                        # printed
   APITESTKA_OTEL=otlp apitestka run tests/                           # to a collector

``console`` and ``otlp`` set up a provider only when there is none. ``AT_enable_tracing`` and ``AT_disable_tracing`` do the same in an
action file.
