"""Retailer-neutral orders: model, sources, persistence, import, and matching.

Modules:
    model: frozen order value types with construction invariants.
    invariants: the pure invariant checks the model runs at construction.
    adapter: the ``OrderSourceAdapter`` protocol for retailer order sources.
    transactions: the ``TransactionSource`` protocol and ``transaction_key``.
    qif_source: the QIF implementation of ``TransactionSource``.
    schema: SQLAlchemy Core tables of the orders persistence.
    migrations: frozen DDL migrations registered with the storage registry.
    repository: ``OrderRepository`` for order upserts and reads.
    match_repository: ``MatchRepository`` for persisted matches and reviews.
    import_service: ``OrderImportService`` for adapter imports.
    matching: pure matching rules and the match service.

The package module imports no submodule, so importing one submodule never loads
another through this file.
"""
