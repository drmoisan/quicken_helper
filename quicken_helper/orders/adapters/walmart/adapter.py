"""The Walmart order source adapter (spec E6, P4).

``WalmartAdapter`` implements ``OrderSourceAdapter`` over the captures of one
Walmart sync submission. It parses every capture at construction, raises
``UnknownRuleError`` for a rule outside ``keys.py`` and ``UnknownShapeError``
for an unknown payload shape, and exposes the orders that were reported and
not built as ``not_imported``.
"""

from __future__ import annotations

from collections.abc import Sequence

from quicken_helper.orders.adapters.capture_orders import (
    Capture,
    CaptureOrderAdapter,
)
from quicken_helper.orders.adapters.walmart.keys import (
    CAPTURE_RULES,
    ORDER_KEYS,
    RETAILER,
)

__all__ = ["WalmartAdapter"]


class WalmartAdapter(CaptureOrderAdapter):
    """An ``OrderSourceAdapter`` over Walmart captures.

    Usage: ``WalmartAdapter(captures)``; pass it to
    ``OrderImportService.import_from`` and read ``not_imported`` afterwards.
    The retailer identifier is ``walmart``. Parsing and order construction run
    once, at construction; the adapter performs no I/O.
    """

    def __init__(self, captures: Sequence[Capture]) -> None:
        """Parse every Walmart capture.

        Args:
            captures: The captures of one submission.

        Raises:
            UnknownRuleError: When a capture names an unknown rule.
            UnknownShapeError: When any capture has an unknown shape.
        """
        super().__init__(
            captures, retailer=RETAILER, rules=CAPTURE_RULES, keys=ORDER_KEYS
        )
