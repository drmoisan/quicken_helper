"""Order matching: pure matching rules and the service that persists results.

Modules:
    targets: match targets of an order, the window, and ``charge_sign_amount``.
    candidates: the candidate rule and the removal of pinned pairs.
    assign: the value types and ``match_orders``, the pure entry point.
    service: ``OrderMatchService``, which reads, matches, and persists.

The package module imports no submodule.
"""
