"""The Target order source adapter (spec E6, P4).

``TargetAdapter`` implements ``OrderSourceAdapter`` over the captures of one
Target sync submission. It parses every capture at construction, raises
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
from quicken_helper.orders.adapters.target.keys import (
    CAPTURE_RULES,
    ORDER_KEYS,
    RETAILER,
)

__all__ = ["TargetAdapter"]


class TargetAdapter(CaptureOrderAdapter):
    """An ``OrderSourceAdapter`` over Target captures.

    Usage: ``TargetAdapter(captures)``; pass it to
    ``OrderImportService.import_from`` and read ``not_imported`` afterwards.
    The retailer identifier is ``target``. Parsing and order construction run
    once, at construction; the adapter performs no I/O.
    """

    def __init__(self, captures: Sequence[Capture]) -> None:
        """Parse every Target capture.

        Args:
            captures: The captures of one submission.

        Raises:
            UnknownRuleError: When a capture names an unknown rule.
            UnknownShapeError: When any capture has an unknown shape.
        """
        super().__init__(
            captures, retailer=RETAILER, rules=CAPTURE_RULES, keys=ORDER_KEYS
        )
