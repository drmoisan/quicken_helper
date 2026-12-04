"""Persistent storage of the desktop application (SQLAlchemy Core, no ORM).

- ``errors``: the storage error hierarchy.
- ``types``: ``ExactDecimal``, the money column type.
- ``engines`` and ``database``: engine construction and the ``Database`` wrapper.
- ``upsert``: the dialect-specific idempotent insert-or-update helper.
- ``migrations`` and ``catalog``: the per-package migration registry and runner.
- ``selection``: engine selection, probing, and identity checking.
- ``postgres_container``: the dedicated Postgres container helper.

See ``README.md`` in this package for the repository-class pattern. Nothing
connects or imports a database driver at import time.
"""
