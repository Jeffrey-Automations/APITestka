===========
Quick Start
===========

A test is a request plus what must hold for the answer. Write it as JSON, in Python or as a pytest test; all three use the
same engine.

As an action file
-----------------

Save this as ``smoke.json``. An action is a command and its arguments.

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {
         "http_method": "get",
         "test_url": "https://httpbin.org/get",
         "result_check_dict": {
           "status_code": 200,
           "headers.Content-Type": {"$contains": "json"},
           "request_time_sec": {"$lt": 5}
         }
       }]
     ]
   }

.. code-block:: bash

   apitestka validate smoke.json                    # finds typing mistakes, sends nothing
   apitestka run smoke.json --report html:smoke     # runs it and writes smoke.html

A run that passes prints nothing and exits with 0. Change ``200`` to ``201`` and run it again: it names the request and the
check, and exits with 1.

.. code-block:: text

   apitestka run: FAILED GET https://httpbin.org/get: APIAssertException('status_code: value should be 201 but value was 200')

``apitestka scaffold https://httpbin.org/get smoke.json`` writes such a file for any URL.

In Python
---------

.. code-block:: python

   from je_api_testka import generate_html_report, test_api_method_requests, test_record_instance

   result = test_api_method_requests(
       "get", "https://httpbin.org/get", result_check_dict={"status_code": 200})

   if result is None:                                     # the request or a check failed
       print(test_record_instance.error_record_list[-1])
   else:
       print(result["response_data"]["json"])

   generate_html_report("smoke")

A failed request does not raise. It returns ``None`` and is kept in the :doc:`test record <../test_record/test_record_doc>`, so the requests after
it still run and the report shows them all.

In pytest
---------

.. code-block:: python

   from je_api_testka import test_api_method_requests


   def test_health(apitestka_record):
       test_api_method_requests("get", "https://httpbin.org/get", result_check_dict={"status_code": 200})
       assert not apitestka_record.error_record_list

An action file named ``smoke.apitestka.json`` is a pytest test as it is. See :doc:`pytest <../pytest/pytest_doc>`.

In the window
-------------

.. code-block:: bash

   pip install "je_api_testka[gui]"
   python -m je_api_testka.gui.main_window

See :doc:`GUI <../gui/gui_doc>`.

Next
----

* :doc:`Tutorial <../getting_started/getting_started_doc>`: log in, chain requests, clean up, switch environments.
* :doc:`Action files <../executor/executor_doc>`: everything an action can say.
* :doc:`Checks <../assertion/assertion_doc>`: paths, operators, schemas and snapshots.
* :doc:`Importing <../importing/importing_doc>`: start from an OpenAPI document, a Postman collection, a HAR recording or a cURL command.
