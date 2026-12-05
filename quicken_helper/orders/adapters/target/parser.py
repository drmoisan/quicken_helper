"""Target capture parser (spec rules P1 to P8).

``parse_target_captures`` maps decoded Target captures through the strict
readers to order fields per P8, using the key names and capture rules of
``keys.py``, and builds each order with ``build_order_or_report``. An order
that fails a construction check is returned as a not-imported entry.
"""

from __future__ import annotations

from collections.abc import Sequence

from quicken_helper.orders.adapters.capture_orders import Capture, parse_captures
from quicken_helper.orders.adapters.not_imported import NotImportedOrder
from quicken_helper.orders.adapters.target.keys import (
    CAPTURE_RULES,
    ORDER_KEYS,
    RETAILER,
)
from quicken_helper.orders.model import Order

__all__ = ["parse_target_captures"]


def parse_target_captures(
    captures: Sequence[Capture],
) -> tuple[tuple[Order, ...], tuple[NotImportedOrder, ...]]:
    """Parse Target captures into built orders and not-imported entries.

    Thin wrapper that binds the Target retailer identifier, rules, and keys.

    Args:
        captures: The captures of one submission.

    Returns:
        tuple[tuple[Order, ...], tuple[NotImportedOrder, ...]]: The built
        orders and the reported orders, each in capture order.

    Raises:
        UnknownRuleError: When a capture names a rule Target does not define.
        UnknownShapeError: When any capture has an unknown shape.
    """
    return parse_captures(
        captures, retailer=RETAILER, rules=CAPTURE_RULES, keys=ORDER_KEYS
    )
