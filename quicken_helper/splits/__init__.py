"""Quicken split building and review for matched retailer orders.

Modules:
    allocation: integer-cent conversion and the largest-remainder allocator.
    flags: the closed flag-reason and split-mode enumerations.
    memo: the split memo rule and the QIF category field.
    model: frozen value types of the split builder input and output.
    components: allocation of item prices, taxes, fees, and shipping to items.
    reconcile: zero-tolerance order checks and the charge and refund scopes.
    builder: ``build_splits``, the pure split builder.
    fingerprint: ``compute_input_fingerprint`` for idempotent rebuilds.
    migrations: the frozen DDL and registration of the review tables.
    review_records: frozen record types of the review store and service.
    repository: ``SplitReviewRepository``, the only access to the tables.
    errors: the validation, state, and storage errors of the review.
    upstream: the adapter from stored orders, matches, and results.
    service: ``ReviewService``, which builds, stores, and edits splits.

The package module imports no submodule, so importing one submodule never loads
another through this file.
"""
