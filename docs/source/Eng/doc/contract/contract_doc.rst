=========
Contracts
=========

A consumer contract says which answers a client relies on. The client records it from its tests, and the server is checked
against it, so neither needs the other to be running. The files use the Pact specification v2 and can go to a Pact Broker or
Pactflow.

.. code-block:: bash

   apitestka contract record --report run_success.json --consumer web --provider shop -o pacts/web-shop.json
   apitestka contract verify pacts/web-shop.json --base-url http://localhost:8000
   apitestka contract compare pacts/web-shop.json openapi.json

``verify`` and ``compare`` print a report, as JSON with ``--json``. They exit with 1 when the contract does not hold and with 2 when a
file cannot be read. In action files the commands are ``AT_write_contract``, ``AT_verify_contract`` and
``AT_check_contract_against_openapi``; the last two fail with the report as the reason.

Record
------

Requests with the same method, path, query and status become one interaction. By default the provider must return the same
structure and the same types, not the same values; ``--body-rule equality`` asks for the values. ``--base-path /api/v1`` drops a
prefix from the paths, and ``--run tests/`` runs action files first.

In Python, interactions can also be written by hand:

.. code-block:: python

   from je_api_testka.contract import add_interaction, new_pact, write_contract, write_pact

   write_contract("pacts/web-shop.json", consumer="web", provider="shop",
                  report_paths=["run_success.json"], base_path="/api/v1")

   pact = new_pact("web", "shop")
   add_interaction(pact, "get item 1", {"method": "GET", "path": "/items/1"},
                   {"status": 200, "body": {"id": 1, "name": "a"}},
                   provider_state="item 1 exists",
                   matching_rules={"$.body": {"match": "type"}})
   write_pact(pact, "pacts/by-hand.json")

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Rule
     - Holds when
   * - none
     - The values are equal
   * - ``{"match": "type"}``
     - The JSON types are the same. Every element of a list must fit the first expected one; ``"min"`` is the least number of elements
   * - ``{"match": "regex", "regex": "..."}``
     - The whole text of the value matches

A rule counts for its path and everything below, and the most specific one wins; ``[*]`` and ``.*`` stand for any index or key. An
answer may have keys the contract does not name. Names of headers ignore case, and ``Content-Type`` compares only the media type.

Verify against a running provider
---------------------------------

Every interaction is sent to the provider and its answer compared. If interactions name a state, such as "item 1 exists",
``--provider-states-url`` names a URL that receives ``{"consumer": ..., "state": ...}`` before each of them. In Python a function can
do it:

.. code-block:: python

   from je_api_testka.contract import ProviderTarget, read_pact, verify_pact


   def prepare(state: str) -> None:
       print(f"make sure that {state}")


   report = verify_pact(read_pact("pacts/web-shop.json"),
                        ProviderTarget("http://localhost:8000", state_handler=prepare, timeout=10))
   print(report.render_text())
   report.ok, report.to_dict()

Only paths below the base URL are sent. Paths that climb out of it (``..``, also percent-encoded), name another host or contain a
query or fragment are refused; a query belongs in the ``query`` field.

Compare with an OpenAPI document
--------------------------------

No provider has to run for this. For every interaction the document must have the operation, declare its query parameters and
find the required ones, accept the request body, declare the status (exactly, as ``2XX`` or as ``default``) and accept the response
body.

Path templates such as ``/items/{id}`` match, and the path of the first server URL is ignored. Schemas may use local ``$ref``, ``allOf``,
``anyOf``, ``oneOf``, ``nullable``, ``enum``, ``required`` and ``additionalProperties: false``.

.. code-block:: python

   from je_api_testka.contract import check_contract_against_openapi

   check_contract_against_openapi("pacts/web-shop.json", "openapi.json")      # raises APIContractException on a problem

The provider keeps its document honest with :doc:`its own tests <../spec_loop/spec_loop_doc>`.
