======================
Continuous Integration
======================

A pipeline needs three things from a run: an exit status, a report it can show, and secrets that stay secret.

GitHub Actions
--------------

.. code-block:: yaml

   name: API tests
   on: [push, pull_request]

   jobs:
     api:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - uses: actions/setup-python@v5
           with:
             python-version: "3.13"
         - run: pip install "je_api_testka[schema]"
         - run: apitestka validate tests/ --env envs/ci.json
         - run: apitestka run tests/ --env envs/ci.json --report junit:junit.xml --report html:report
           env:
             SHOP_TOKEN: ${{ secrets.SHOP_TOKEN }}
         - uses: actions/upload-artifact@v4
           if: always()
           with:
             name: api-report
             path: |
               junit.xml
               report.html

``envs/ci.json`` refers to the secret as ``{"token": {"$env": "SHOP_TOKEN"}}``. ``validate`` looks only at the names, so it needs no
secret.

GitLab CI
---------

.. code-block:: yaml

   api-tests:
     image: python:3.13
     script:
       - pip install je_api_testka
       - apitestka run tests/ --env envs/ci.json --report junit:junit.xml
     artifacts:
       when: always
       reports:
         junit: junit.xml

Exit status
-----------

.. list-table::
   :header-rows: 1
   :widths: 15 60 35

   * - Status
     - ``apitestka run``
     - ``apitestka validate``
   * - 0
     - Everything passed
     - No mistakes
   * - 1
     - Something failed, or a report was not written
     - Mistakes, with ``--strict`` also warnings
   * - 2
     - Nothing to run: no such path, a profile that cannot be loaded, no action with the tag
     - Nothing to check

Without the network
-------------------

Record the answers once and commit the file. The pipeline then replays them:

.. code-block:: bash

   apitestka run tests/ --env envs/ci.json --cassette tape.json                          # at your desk
   apitestka run tests/ --env envs/ci.json --cassette tape.json --cassette-mode replay   # in the pipeline

See :doc:`Connection <../connection/connection_doc>` for what a cassette stores. For a service that is not there yet, start a
:doc:`mock server <../mock_server/mock_server_doc>` in the background.

Tell people
-----------

``AT_notify_via_webhook`` writes to Slack, Teams or Discord and ``AT_post_pr_comment`` writes to a pull request, see
:doc:`Notifications and load tests <../integrations/integrations_doc>`.

Watch for slowdowns
-------------------

.. code-block:: bash

   apitestka run tests/ --report json:run
   apitestka trend --db trend.sqlite record --report run_success.json --label "$GITHUB_SHA"
   apitestka trend --db trend.sqlite check

``check`` exits with 1 when an endpoint is much slower than in earlier runs. Keep ``trend.sqlite`` between runs, for example in the
cache of the pipeline. See :doc:`Reports <../report/report_doc>`.

TestPioneer
-----------

`TestPioneer <https://github.com/Jeffrey-Automations/TestPioneer>`__ starts a run with ``TEST_PIONEER_ARTIFACT_DIR`` set. A report
with a relative name is then written below that folder, and the folders it needs are created. An absolute name, and a name that
would leave the folder, are used as given.
