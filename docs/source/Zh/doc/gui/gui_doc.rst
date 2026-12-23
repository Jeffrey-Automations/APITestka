圖形介面
========

與命令列使用同一套核心的桌面視窗：送出請求、建立並執行動作檔、查看紀錄、寫出報告。

.. code-block:: bash

   pip install "je_api_testka[gui]"
   python -m je_api_testka.gui.main_window

.. image:: ../../../images/gui_request.png
   :alt: 請求頁，有三項檢查，其中一項失敗

側邊欄依用途把頁面分組。

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - 頁面
     - 用途
   * - **請求**
     - 送出一個請求並查看回應。參數、標頭、內容、授權、檢查與選項都是表格和表單，不必手寫 JSON。
   * - **環境**
     - 具名的變數組，填入請求與動作檔裡的 ``{{name}}``。
   * - **執行測試**
     - 撰寫動作，或選擇檔案、資料夾；先檢查有沒有錯誤，再執行。
   * - **匯入**
     - 把 OpenAPI 文件、Postman collection、HAR 錄製檔或 cURL 命令轉成請求。
   * - **紀錄與報告**
     - 目前為止的所有請求，失敗的排在前面；可以比較兩個回應並寫出報告。
   * - **OpenAPI**、**契約**
     - 把紀錄和你的文件比對、產生缺少的測試、錄製並驗證契約。
   * - **模擬伺服器**
     - 依路由表在本機回應請求。
   * - **負載測試**、**趨勢**
     - 把請求跑成 LoadDensity 負載測試；觀察多次執行的延遲。
   * - **工具**
     - 排版與比較 JSON、重新排版 XML、建立專案資料夾。

從一個請求到一份測試
--------------------

1. 在 **請求** 輸入網址並按 **送出**。把 cURL 命令貼到網址列，會填好整頁。
2. 開啟 **檢查**，加入必須成立的條件：``status_code`` 等於 ``200``、``json.items[0].id`` 存在、
   ``headers.Content-Type`` 包含 ``json``。再送出一次，回應會列出哪些檢查通過。
3. 按 **加入測試**，請求連同檢查會加到 **執行測試** 頁的動作後面。
4. 按 **檢查**，不送出任何請求就能找出錯誤，再按 **執行**。
5. 在 **紀錄與報告** 寫出報告。

檢查的預期值中，``200`` 是數字，``"200"`` 是文字；條件與
:doc:`result_check_dict <../assertion/assertion_doc>` 相同。任何狀態碼都會照原樣顯示。在紀錄裡，錯誤狀態碼算失敗，
除非有檢查預期它，這與動作檔的規則相同。

.. image:: ../../../images/gui_run.png
   :alt: 執行測試頁，執行後有一個失敗

**執行測試** 的 **選項** 分頁提供 ``apitestka run`` 的選項：標籤、同時送出的請求數，以及要重播的錄製檔。

環境
----

在側邊欄最上方選擇啟用的環境。它的變數立即生效，同一時間只有一個環境啟用。匯出的環境可以給
``apitestka run --env`` 使用，這種設定檔也能匯入。值寫成 ``{"$env": "NAME"}`` 時，啟用環境時才會從該環境變數讀取，
檔案裡只留名稱。

憑證
----

* 請求、歷史、環境與紀錄只留在記憶體，關閉視窗就消失。會記住的只有主題、語言與視窗大小。
* 紀錄與報告會遮罩密碼、token 與 cookie。勾選 **顯示機密** 會讓這一頁和從這裡寫出的報告不再遮罩。
* 匯出的環境會包含原本的值。機密請改用 ``{"$env": "NAME"}``。

.. image:: ../../../images/gui_records_dark.png
   :alt: 深色主題的紀錄頁

鍵盤
----

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - 按鍵
     - 作用
   * - ``Ctrl+Enter``
     - 該頁的主要動作：送出、執行、轉換、啟動
   * - ``Ctrl+1`` … ``Ctrl+9``
     - 開啟前九頁的其中一頁
   * - ``Ctrl+L``
     - 移到網址列
   * - ``Ctrl+J``
     - 顯示或隱藏日誌
   * - ``Delete``
     - 移除表格中選取的列

參數、標頭與變數的表格可以直接貼上多行 ``名稱: 值``。

外觀
----

**主題** 可以跟隨系統，或固定為淺色、深色。**語言** 有 English、繁體中文、简体中文與日本語，切換後會保留已輸入的內容。

嵌入
----

``je_api_testka.gui.main_widget.APITestkaWidget`` 是一般的 ``QWidget``，沒有必填參數。它不帶自己的樣式，
外觀會與周圍的應用程式一致，快捷鍵也只在焦點位於其中時有效。

.. code-block:: python

   from PySide6.QtWidgets import QApplication, QMainWindow

   from je_api_testka.gui.main_widget import APITestkaWidget

   app = QApplication([])
   window = QMainWindow()
   window.setCentralWidget(APITestkaWidget())
   window.show()
   app.exec()

頁面背後的模型（``request_model``、``run_model``、``import_model``、``records_model``、``env_manager_model``、
``history_panel``）不需要 Qt。
