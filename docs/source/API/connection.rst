==========
Connection
==========

Guide: :doc:`connection <../Eng/doc/connection/connection_doc>`.

Recordings
----------

.. currentmodule:: je_api_testka.connection

.. autofunction:: use_cassette

.. autofunction:: stop_cassette

.. autofunction:: cassette_in_use

.. autofunction:: replay_or_record

.. autoclass:: Cassette
   :members:

.. autoclass:: CassetteRecord

Addresses
---------

.. currentmodule:: je_api_testka.connection

.. autofunction:: dns_override

.. autofunction:: set_dns_override

.. autofunction:: clear_dns_override

Certificates and proxies
------------------------

.. currentmodule:: je_api_testka.connection

.. autoclass:: ConnectionOptions

.. autofunction:: apply_to_requests_kwargs

.. autofunction:: apply_to_httpx_kwargs
