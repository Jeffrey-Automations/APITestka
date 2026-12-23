========
持續整合
========

流程需要從一次執行得到三樣東西：結束碼、能顯示的報告，以及不外洩的機密。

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

``envs/ci.json`` 以 ``{"token": {"$env": "SHOP_TOKEN"}}`` 引用機密。``validate`` 只看名稱，所以不需要機密。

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

結束碼
------

.. list-table::
   :header-rows: 1
   :widths: 15 61 35

   * - 狀態
     - ``apitestka run``
     - ``apitestka validate``
   * - 0
     - 全部通過
     - 沒有錯誤
   * - 1
     - 有項目失敗，或報告寫不出來
     - 有錯誤；加上 ``--strict`` 時警告也算
   * - 2
     - 沒有東西可執行：路徑不存在、設定檔無法載入、沒有動作具有該標籤
     - 沒有東西可檢查

不使用網路
----------

先錄下回應並提交該檔案，之後流程就重播它：

.. code-block:: bash

   apitestka run tests/ --env envs/ci.json --cassette tape.json                          # at your desk
   apitestka run tests/ --env envs/ci.json --cassette tape.json --cassette-mode replay   # in the pipeline

cassette 會存哪些內容，見\ :doc:`連線 <../connection/connection_doc>`。服務還不存在時，可以在背景啟動\ :doc:`模擬伺服器 <../mock_server/mock_server_doc>`。

通知他人
--------

``AT_notify_via_webhook`` 可以傳送到 Slack、Teams 或 Discord，``AT_post_pr_comment`` 可以在 pull request 留言，見
:doc:`通知與負載測試 <../integrations/integrations_doc>`。

留意變慢
--------

.. code-block:: bash

   apitestka run tests/ --report json:run
   apitestka trend --db trend.sqlite record --report run_success.json --label "$GITHUB_SHA"
   apitestka trend --db trend.sqlite check

有端點比先前的執行慢很多時，``check`` 會以 1 結束。請在各次執行之間保留 ``trend.sqlite``，例如放在流程的快取裡。見\ :doc:`報告 <../report/report_doc>`。

TestPioneer
-----------

`TestPioneer <https://github.com/Jeffrey-Automations/TestPioneer>`__ 啟動執行時會設定 ``TEST_PIONEER_ARTIFACT_DIR``。以相對名稱指定的
報告會寫到該資料夾底下，所需的資料夾會自動建立。絕對路徑，以及會離開該資料夾的名稱，則照原樣使用。
