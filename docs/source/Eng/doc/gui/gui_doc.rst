GUI
===

A desktop window for the same engine the command line uses: send requests, build and run action files, look at
records and write reports.

.. code-block:: bash

   pip install "je_api_testka[gui]"
   python -m je_api_testka.gui.main_window

.. image:: ../../../images/gui_request.png
   :alt: The request page with three checks, one of which failed

The sidebar groups the pages by what you want to do.

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Page
     - What it is for
   * - **Request**
     - Send one request and read the answer. Params, headers, body, authorization, checks and options are
       tables and forms, not JSON boxes.
   * - **Environments**
     - Named sets of variables that fill the ``{{name}}`` places in requests and action files.
   * - **Run tests**
     - Write actions, or choose a file or a folder; check them for mistakes, then run them.
   * - **Import**
     - Turn an OpenAPI document, a Postman collection, a HAR recording or a cURL command into requests.
   * - **Records & Reports**
     - Every request so far, failures first; compare two answers and write reports.
   * - **OpenAPI**, **Contracts**
     - Compare the records with your document, generate missing tests, record and verify contracts.
   * - **Mock server**
     - Answer requests on your machine from a table of routes.
   * - **Load Test**, **Trends**
     - Run requests as a LoadDensity load test; watch latencies over several runs.
   * - **Tools**
     - Format and compare JSON, reformat XML, create a project folder.

From one request to a test
--------------------------

1. On **Request**, enter a URL and press **Send**. A cURL command pasted into the URL box fills the whole page.
2. Open **Checks** and add what must hold: ``status_code`` equals ``200``, ``json.items[0].id`` exists,
   ``headers.Content-Type`` contains ``json``. Send again: the answer says which checks passed.
3. Press **Add to test**. The request, with its checks, is appended to the actions on **Run tests**.
4. Press **Check** to find mistakes without sending anything, then **Run**.
5. Write a report on **Records & Reports**.

In a check, ``200`` is a number and ``"200"`` is text; the conditions are those of
:doc:`result_check_dict <../assertion/assertion_doc>`. Any status is shown as it came. In the record, an error
status counts as a failure unless a check expects it, as in an action file.

.. image:: ../../../images/gui_run.png
   :alt: The run page after a run with one failure

The **Options** tab of **Run tests** has what ``apitestka run`` offers: tags, requests at the same time, and a
recording to replay.

Environments
------------

Choose the active environment at the top of the sidebar. Its variables count at once, and only one environment is
active at a time. An exported environment is a profile for ``apitestka run --env``, and such a profile can be
imported. A value ``{"$env": "NAME"}`` is read from that environment variable when the environment is activated; the
file keeps only the name.

Credentials
-----------

* Requests, history, environments and records stay in memory and are gone when the window closes. Only the theme, the
  language and the window size are remembered.
* Records and reports mask passwords, tokens and cookies. **Show secrets** turns that off for the page and for the
  reports written from it.
* An exported environment contains its values as they are. Use ``{"$env": "NAME"}`` for secrets.

.. image:: ../../../images/gui_records_dark.png
   :alt: The records page in the dark theme

Keyboard
--------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Key
     - What it does
   * - ``Ctrl+Enter``
     - The main action of the page: send, run, convert, start
   * - ``Ctrl+1`` … ``Ctrl+9``
     - Open one of the first nine pages
   * - ``Ctrl+L``
     - Go to the URL
   * - ``Ctrl+J``
     - Show or hide the log
   * - ``Delete``
     - Remove the selected row of a table

Lines of ``name: value`` can be pasted into the tables of params, headers and variables.

Appearance
----------

**Theme** follows the system, or is light or dark. **Language** has English, 繁體中文, 简体中文 and 日本語; a switch
keeps what you typed.

Embedding
---------

``je_api_testka.gui.main_widget.APITestkaWidget`` is a plain ``QWidget`` without required arguments. It brings no
style of its own, so it looks like the application around it, and its shortcuts work only while the focus is inside.

.. code-block:: python

   from PySide6.QtWidgets import QApplication, QMainWindow

   from je_api_testka.gui.main_widget import APITestkaWidget

   app = QApplication([])
   window = QMainWindow()
   window.setCentralWidget(APITestkaWidget())
   window.show()
   app.exec()

The models behind the pages (``request_model``, ``run_model``, ``import_model``, ``records_model``,
``env_manager_model``, ``history_panel``) do not need Qt.
