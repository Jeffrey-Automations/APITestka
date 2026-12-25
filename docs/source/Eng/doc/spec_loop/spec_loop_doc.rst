=================
OpenAPI and Tests
=================

Tests know what an API does, an OpenAPI document says what it should do. APITestka goes both ways: it describes recorded
requests as a document, and it compares a document with what the tests did.

Describe what was recorded
--------------------------

.. code-block:: bash

   apitestka openapi --report run_success.json -o openapi.json
   apitestka openapi --run tests/ --title "Shop API" --api-version 2.0

``--report`` takes a report written with ``--report json:run``, ``--run`` runs action files first; both can be repeated. The result is an
OpenAPI 3.1 document, printed when there is no ``-o``. The exit status is 2 when no source is given or a path does not exist, and
1, without a file, when no successful request was found.

Requests with the same method and path become one operation: every status that was seen gets a response, the names of query
parameters become parameters, and JSON or text bodies become schemas.

.. code-block:: python

   from je_api_testka.spec import build_openapi, export_openapi, infer_schema, load_report_records, records_to_openapi

   records_to_openapi(title="Shop API", version="0.1.0")          # from the test record
   build_openapi(["run_success.json"], title="Shop API")          # from the record and saved reports
   export_openapi("openapi.json", ["run_success.json"])           # the same, written to a file
   records = load_report_records("run_success.json")
   infer_schema({"id": 7, "tags": ["new"]})                       # JSON Schema of one sample

Keep a document and the tests in step
-------------------------------------

``apitestka spec check`` takes the document you keep in the repository and a run of the tests:

.. code-block:: bash

   apitestka spec check openapi.json --run tests/ --min-coverage 0.8 \
       --missing-actions tests/generated.json --inferred-spec build/openapi.inferred.json

.. list-table::
   :header-rows: 1
   :widths: 31 69

   * - Question
     - What it does
   * - Do the answers fit the document?
     - Checks every recorded request: the operation exists, query parameters are declared and required ones sent, the request body fits, the status is declared, the response body fits. A request the document does not know is listed as undocumented, such as ``GET /orders/{id}``
   * - What did no test touch?
     - Lists the operations without a request; ``--min-coverage`` (0 to 1) is the share that must be covered
   * - Which tests are missing?
     - ``--missing-actions`` writes actions for the untested operations, filled from the examples and schemas of the document, or by the :doc:`AI backend <../ai/ai_doc>` when one is chosen
   * - What would the tests say?
     - ``--inferred-spec`` writes the document the tests describe, with the path templates, ``info`` and ``servers`` of yours. Review it before you replace anything

It exits with 1 on a request that does not fit, an undocumented operation or low coverage. ``--json`` prints the report as JSON. In
an action file the same is:

.. code-block:: json

   ["AT_check_spec_against_tests", {"spec_path": "openapi.json", "min_coverage": 0.8,
                                    "missing_actions_path": "tests/generated.json"}]

In Python:

.. code-block:: python

   from je_api_testka.spec import load_report_records
   from je_api_testka.spec.spec_loop import check_records_against_spec, infer_spec_from_tests, missing_test_actions
   from je_api_testka.utils.file_process.document_file import read_document

   spec = read_document("openapi.json")
   records = load_report_records("run_success.json")
   report = check_records_against_spec(records, spec)
   report.coverage, report.covered, report.uncovered, report.undocumented, report.problems
   report.failures(min_coverage=0.8)
   actions = missing_test_actions(spec, report)
   inferred = infer_spec_from_tests(records, spec)

Tests from a document
---------------------

:doc:`Importing <../importing/importing_doc>` turns a document into one request per operation. To compare two versions of a document, see
:doc:`Comparing <../diff/diff_doc>`.
