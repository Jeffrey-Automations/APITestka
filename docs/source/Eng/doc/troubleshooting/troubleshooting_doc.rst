===============
Troubleshooting
===============

``apitestka validate`` finds most mistakes before anything is sent. This page is about the rest. The :doc:`log <../configuration/configuration_doc>` says
what ran and what failed.

Requests
--------

Every request to ``localhost`` takes two seconds
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

On Windows, ``localhost`` is tried as an IPv6 address first. A server that listens on IPv4 only answers after that attempt has
failed. Use ``http://127.0.0.1:8090``.

The call returns ``None``
~~~~~~~~~~~~~~~~~~~~~~~~~

The request or one of its checks failed. The reason is in ``test_record_instance.error_record_list[-1]``, see
:doc:`Test record <../test_record/test_record_doc>`.

An error answer counts as a failure
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A status of 400 or more fails, unless a check expects it: ``"result_check_dict": {"status_code": 404}``.

``got an unexpected keyword argument``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

An option has a typing mistake, or belongs to the other backend: ``allow_redirects`` is for ``requests``, ``follow_redirects`` for
``httpx``.

``'list' object is not callable``, ``Invalid "auth" argument``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

JSON has no tuples, so ``auth`` cannot be used in an action file. Send the header, see
:doc:`HTTP requests <../http/http_doc>`.

``Using http2=True, but the 'h2' package is not installed``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "httpx[http2]"

Action files
------------

``variable token is not defined``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Nothing set it: no ``--env`` or ``--var``, or the request whose ``extract`` should have set it failed. To send the text ``{{token}}``
itself, put ``"render_variables": false`` on the action.

``Executor received invalid data``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The command does not exist. Compare it with the :doc:`command reference <../commands/commands_doc>`.

``package '...' is not allowed``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The :doc:`package gate <../executor/executor_doc>` is closed. Whoever runs the file can allow the package:
``apitestka run tests/ --allow-package NAME``.

A profile or a schema is run as if it were a test
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``apitestka run FOLDER`` runs every ``.json`` file below the folder. Keep other files outside it.

Reports and recordings
----------------------

``the json report ... was not written``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The folder does not exist. Create it first.

``the cassette tape.json holds no GET ...``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

With ``--cassette-mode replay`` nothing is sent. The method, the URL or the body differs from the recorded request, for example
because of a time stamp. Record again with ``--cassette-mode record``.

Mock server and window
----------------------

``cannot serve on 127.0.0.1:8090; is the port in use?``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Another program uses the port. Take another one with ``--port``, or port 0 in Python.

The window does not open on Linux
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Install the :doc:`system libraries of Qt <../installation/installation_doc>`.
