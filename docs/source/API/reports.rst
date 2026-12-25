===================
Records and Reports
===================

Guides: :doc:`test record <../Eng/doc/test_record/test_record_doc>`, :doc:`reports <../Eng/doc/report/report_doc>`.

The record
----------

.. currentmodule:: je_api_testka

.. py:data:: test_record_instance

   The record of this process.

.. currentmodule:: je_api_testka.utils.test_record.test_record_class

.. autoclass:: TestRecord
   :members:

Reports
-------

.. currentmodule:: je_api_testka

.. autofunction:: generate_html_report

.. autofunction:: generate_json_report

.. autofunction:: generate_xml_report

.. autofunction:: generate_html

.. autofunction:: generate_json

.. autofunction:: generate_xml

.. autofunction:: set_report_masking

.. currentmodule:: je_api_testka.utils.generate_report.junit_report

.. autofunction:: generate_junit_report

.. currentmodule:: je_api_testka.utils.generate_report.allure_report

.. autofunction:: generate_allure_report

.. currentmodule:: je_api_testka.utils.generate_report.markdown_report

.. autofunction:: generate_markdown_report

.. autofunction:: render_markdown

.. currentmodule:: je_api_testka.utils.generate_report.badge

.. autofunction:: generate_badge

.. currentmodule:: je_api_testka.utils.generate_report.run_diff

.. autofunction:: diff_runs

Trends
------

.. currentmodule:: je_api_testka.utils.generate_report.latency_trends

.. autofunction:: record_endpoint_latencies

.. autofunction:: detect_latency_anomalies

.. autofunction:: assert_no_latency_anomalies

.. autoclass:: AnomalyPolicy

.. autoclass:: EndpointVerdict

.. currentmodule:: je_api_testka.utils.generate_report.trend_report

.. autofunction:: generate_trend_report

.. currentmodule:: je_api_testka.utils.generate_report.trend_store

.. autofunction:: record_current_run

.. autofunction:: list_trend_rows

Tracing
-------

.. currentmodule:: je_api_testka.utils.observability.otel_hooks

.. autofunction:: enable_tracing

.. autofunction:: disable_tracing

.. autofunction:: instrument_request
