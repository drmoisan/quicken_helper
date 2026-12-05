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

The package module imports no submodule, so importing one submodule never loads
another through this file.
"""
