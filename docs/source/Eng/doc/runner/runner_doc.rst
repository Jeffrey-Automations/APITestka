=============================
Order, Tags and Parallel Runs
=============================

Three options on an action decide when it runs and whether it is part of a run:

.. code-block:: json

   {
     "api_testka": [
       ["AT_test_api_method", {"id": "login", "http_method": "post", "test_url": "{{base}}/login",
                               "json": {"user": "ann"}, "extract": {"token": "json.token"}}],
       ["AT_test_api_method", {"id": "profile", "depends_on": ["login"], "tags": ["smoke"],
                               "http_method": "get", "test_url": "{{base}}/me"}],
       ["AT_test_api_method", {"tags": ["slow"], "http_method": "get", "test_url": "{{base}}/export"}]
     ]
   }

Selecting by tag
----------------

.. code-block:: bash

   apitestka run tests/ --tag smoke
   apitestka run tests/ --tag smoke --tag slow --include-untagged

The first command runs ``profile``, and ``login`` because ``profile`` depends on it. When no action has the tag, the run exits with 2,
so a typing mistake does not look like success. ``teardown`` runs whenever something was selected.

Several requests at once
------------------------

.. code-block:: bash

   apitestka run tests/ --parallel 8

A request waits for the actions it ``depends_on`` and for the request whose ``extract`` sets a variable it uses. All others go out
together, up to the number given. Commands that are not requests, such as loading a profile, starting a mock or writing a
report, run alone and in their place.

In Python
---------

.. code-block:: python

   from je_api_testka.runner import filter_actions_by_tag, order_actions, run_actions_parallel

   actions = [
       ["AT_fake_word", {"id": "second", "depends_on": ["first"], "tags": ["smoke"]}],
       ["AT_fake_uuid", {"id": "first", "tags": ["smoke"]}],
   ]
   ordered = order_actions(filter_actions_by_tag(actions, {"smoke"}))     # first, second
   results = run_actions_parallel(ordered, max_workers=8)                 # results by index

``order_actions`` sorts by ``depends_on`` and raises when actions wait for each other. ``run_actions_parallel`` starts everything at
once, without looking at ``depends_on``.

``RetryPolicy`` and ``retry_call`` repeat any function:

.. code-block:: python

   from je_api_testka import RetryPolicy, retry_call

   retry_call(print, "ready", policy=RetryPolicy(max_attempts=5, initial_delay_seconds=1))
