========
疑難排解
========

``apitestka validate`` 在送出請求之前就能找出大部分錯誤，這一頁說明其餘的情況。:doc:`日誌 <../configuration/configuration_doc>`\ 會記錄執行了什麼、什麼失敗。

請求
----

每個送往 ``localhost`` 的請求都要兩秒
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

在 Windows 上，``localhost`` 會先以 IPv6 位址嘗試。只監聽 IPv4 的伺服器要等該次嘗試失敗後才會回應。請改用
``http://127.0.0.1:8090``。

呼叫回傳 ``None``
~~~~~~~~~~~~~~~~~

請求或其中一項檢查失敗了。原因在 ``test_record_instance.error_record_list[-1]``，見\ :doc:`測試紀錄 <../test_record/test_record_doc>`。

錯誤回應被算成失敗
~~~~~~~~~~~~~~~~~~

狀態碼 400 以上算失敗，除非有檢查預期它：``"result_check_dict": {"status_code": 404}``。

``got an unexpected keyword argument``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

選項打錯字，或屬於另一個後端：``allow_redirects`` 用於 ``requests``，``follow_redirects`` 用於 ``httpx``。

``'list' object is not callable``、``Invalid "auth" argument``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

JSON 沒有 tuple，所以動作檔不能使用 ``auth``。請送出標頭，見 :doc:`HTTP 請求 <../http/http_doc>`。

``Using http2=True, but the 'h2' package is not installed``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "httpx[http2]"

動作檔
------

``variable token is not defined``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

沒有任何東西設定它：沒有 ``--env`` 或 ``--var``，或應該用 ``extract`` 設定它的請求失敗了。要送出 ``{{token}}`` 這段文字本身時，請在動作上加
``"render_variables": false``。

``Executor received invalid data``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

命令不存在。請對照\ :doc:`命令參考 <../commands/commands_doc>`。

``package '...' is not allowed``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:doc:`套件閘門 <../executor/executor_doc>`\ 是關閉的。執行檔案的人可以允許該套件：``apitestka run tests/ --allow-package NAME``。

設定檔或 schema 被當成測試執行
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``apitestka run FOLDER`` 會執行資料夾底下的每個 ``.json`` 檔。其他檔案請放在資料夾之外。

報告與錄製
----------

``the json report ... was not written``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

資料夾不存在，請先建立。

``the cassette tape.json holds no GET ...``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

使用 ``--cassette-mode replay`` 時不會送出任何請求。方法、URL 或內容與錄下的請求不同，例如含有時間戳記。請用
``--cassette-mode record`` 重新錄製。

模擬伺服器與視窗
----------------

``cannot serve on 127.0.0.1:8090; is the port in use?``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

有其他程式使用這個連接埠。用 ``--port`` 換一個，或在 Python 裡使用連接埠 0。

在 Linux 上無法開啟視窗
~~~~~~~~~~~~~~~~~~~~~~~

請安裝 :doc:`Qt 需要的系統函式庫 <../installation/installation_doc>`。
