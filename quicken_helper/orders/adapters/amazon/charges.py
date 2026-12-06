"""Derivation of per-shipment charges of one Amazon order.

The export itemizes no payment, so each charge is an inference: Amazon charges a
card at shipment, so the ``Total Owed`` values of the rows of one shipment are
summed into one ``OrderCharge``. A shipment is identified by its tracking token
when present, otherwise by its UTC ship date. Rows with neither are unshipped
and add no charge. The resulting order keeps ``charges_complete`` ``False``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from quicken_helper.orders.adapters.amazon.mapper import ItemDraft
from quicken_helper.orders.model import OrderCharge

__all__ = ["FLAG_UNSHIPPED_ITEMS", "ChargeDerivation", "derive_charges"]

FLAG_UNSHIPPED_ITEMS = "unshipped_items"

_CENT = Decimal("0.01")
_ZERO = Decimal("0")


@dataclass(frozen=True)
class ChargeDerivation:
    """The charges derived for one order.

    Attributes:
        charges: One charge per shipment with a non-zero sum, sorted by charge
            date (unknown dates last) and then by the group's first row.
        unshipped_items: ``True`` when any row has no shipment.
    """

    charges: tuple[OrderCharge, ...]
    unshipped_items: bool


@dataclass(frozen=True)
class _ShipmentGroup:
    """The rows of one shipment in row order.

    Attributes:
        items: The item drafts that share the shipment key.
    """

    items: list[ItemDraft]

    def charge_date(self) -> date | None:
        """Return the earliest ship date of the group.

        Returns:
            The earliest known ship date, or ``None`` when no row has one.
        """
        # Only rows with a known ship date contribute to the charge date.
        dates = [item.ship_date for item in self.items if item.ship_date is not None]
        return min(dates) if dates else None


def _shipment_key(item: ItemDraft) -> str | None:
    """Return the shipment key of a row.

    Args:
        item: The item draft.

    Returns:
        A tracking-token key, else a ship-date key, else ``None`` for a row
        without a shipment. The prefixes keep the two key kinds apart.
    """
    # The tracking token is the more specific shipment identity, so it is used
    # first; a ship date groups the rows shipped the same day without a token.
    if item.tracking is not None:
        return f"tracking:{item.tracking}"
    if item.ship_date is not None:
        return f"date:{item.ship_date.isoformat()}"
    return None


def derive_charges(items: Sequence[ItemDraft]) -> ChargeDerivation:
    """Derive the per-shipment charges of one order.

    Args:
        items: The order's item drafts in row order.

    Returns:
        The charges and whether any row is unshipped. Each charge amount is the
        group's ``Total Owed`` sum quantized to cents with ``ROUND_HALF_EVEN``;
        a zero sum yields no charge. Identical input yields identical output.
    """
    groups: dict[str, _ShipmentGroup] = {}
    unshipped_items = False
    # Assign each row to its shipment group in row order; a row without a key
    # only marks the order as having unshipped items.
    for item in items:
        key = _shipment_key(item)
        if key is None:
            unshipped_items = True
            continue
        groups.setdefault(key, _ShipmentGroup(items=[])).items.append(item)
    built: list[tuple[date | None, int, OrderCharge]] = []
    # Sum each group into one charge; a group that sums to zero carried nothing
    # chargeable and is dropped so the positivity invariant is not violated.
    for group in groups.values():
        amount = sum((item.total_owed for item in group.items), _ZERO).quantize(
            _CENT, rounding=ROUND_HALF_EVEN
        )
        if amount == _ZERO:
            continue
        charge_date = group.charge_date()
        charge = OrderCharge(amount=amount, charge_date=charge_date)
        built.append((charge_date, group.items[0].row_number, charge))
    # Stable order: by charge date with unknown dates last, then by first row.
    built.sort(key=lambda entry: (entry[0] is None, entry[0] or date.min, entry[1]))
    return ChargeDerivation(
        charges=tuple(entry[2] for entry in built), unshipped_items=unshipped_items
    )
