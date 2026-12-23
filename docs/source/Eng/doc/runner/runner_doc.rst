======
Runner
======

Three orthogonal helpers for organising large action lists. They all expect
the same action-list shape used by ``execute_action``. Runner-specific metadata
(``id``, ``depends_on``, ``tags``, ``profiles``) may stay in the kwargs: the executor strips it
before invoking the underlying ``AT_`` function, so filtered or ordered lists run
as they are.

Parallel runner
---------------

.. code-block:: python

   from je_api_testka.runner import run_actions_parallel

   actions = [["AT_test_api_method", {"http_method": "get",
                                       "test_url": f"https://x.invalid/{i}"}]
              for i in range(20)]
   results = run_actions_parallel(actions, max_workers=8)

Tag filtering
-------------

Each action can carry a ``tags`` list inside its kwargs dict. ``filter_actions_by_tag``
keeps only those whose tags intersect the requested set.

.. code-block:: python

   from je_api_testka.runner import filter_actions_by_tag

   smoke_only = filter_actions_by_tag(actions, {"smoke"})
   smoke_plus_untagged = filter_actions_by_tag(actions, {"smoke"}, include_untagged=True)

Dependency-aware ordering
-------------------------

``order_actions`` performs a topological sort using ``id`` and ``depends_on``
keys; cycles raise an exception.

.. code-block:: python

   from je_api_testka.runner import order_actions

   ordered = order_actions([
       ["AT_login",  {"id": "login"}],
       ["AT_query",  {"id": "query", "depends_on": ["login"]}],
   ])

Data rows
---------

``AT_for_each_row`` runs a list of actions once per row of a ``.csv``, ``.tsv`` or ``.json`` file, or of an inline
``rows`` list. The columns are variables while the actions of that row run, and hide shared variables of the same
name. Values from CSV are text. A failing row does not stop the next one; no rows at all is an error.

.. code-block:: json

   ["AT_for_each_row", {"data_file": "users.csv", "actions": [
     ["AT_test_api_method", {"http_method": "get", "test_url": "{{base}}/users/{{id}}",
                             "result_check_dict": {"json.name": "{{name}}"}}]
   ]}]

In Python the same is ``run_for_each_row(actions, data_file="users.csv")`` from ``je_api_testka.runner``.
