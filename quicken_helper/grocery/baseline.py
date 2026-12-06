"""Baseline price resolution for necessary items (FR-18).

The price of a necessary item resolves through an ordered chain of injected
``BaselinePriceSource`` ports: the override table, then the BLS source. When
no source has a price the result is ``estimated``: the line is valued at
price paid with zero premium. This module is pure; it imports no price source
implementation and receives the chain from its caller.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from quicken_helper.grocery.buckets import estimated_line, necessary_line
from quicken_helper.grocery.lists import baseline_name
from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    BaselineSource,
    GroceryClass,
    LineBuckets,
    ListEntry,
)
from quicken_helper.grocery.ports import BaselinePriceSource

__all__ = ["BaselineResolver", "baseline_query", "necessary_buckets"]


def baseline_query(
    entry: ListEntry | None, fallback_name: str, purchase_date: date
) -> BaselineQuery:
    """Build the price query of one item.

    Args:
        entry: The matched list entry, or ``None`` for an item with none.
        fallback_name: Name used when there is no entry (the normalized
            description).
        purchase_date: Purchase date of the item.

    Returns:
        BaselineQuery: Keyed by the baseline equivalent of the entry, or its
        canonical name when no equivalent is set, with the BLS mapping of the
        entry when it has one.
    """
    if entry is None:
        return BaselineQuery(
            name=fallback_name, bls_item=None, unit=None, purchase_date=purchase_date
        )
    mapping = entry.baseline
    return BaselineQuery(
        name=baseline_name(entry),
        bls_item=None if mapping is None else mapping.bls_item,
        unit=None if mapping is None else mapping.unit,
        purchase_date=purchase_date,
    )


class BaselineResolver:
    """Resolves a baseline price through an ordered chain of sources.

    Purpose: apply the FR-18 order. The first source that returns a price
    wins, so the chain order (override, then BLS) is the precedence.

    Usage: construct with the sources in precedence order and call
    ``resolve`` once per item. The resolver holds no other state.

    Side effects: none of its own; a source may read a file, a cache, or the
    network.
    """

    def __init__(self, sources: Sequence[BaselinePriceSource]) -> None:
        """Store the chain.

        Args:
            sources: Price sources in precedence order.

        Returns:
            None
        """
        self._sources = tuple(sources)

    @property
    def sources(self) -> tuple[BaselinePriceSource, ...]:
        """Return the price sources in precedence order."""
        return self._sources

    def resolve(
        self, classification: GroceryClass, query: BaselineQuery
    ) -> BaselinePrice | None:
        """Return the baseline price of one item.

        Args:
            classification: Class of the item.
            query: The price query of the item.

        Returns:
            BaselinePrice | None: ``None`` for a discretionary item, which
            needs no baseline and causes no lookup. For a necessary item, the
            price of the first source that has one, else an ``estimated``
            price with no unit price.
        """
        if classification is GroceryClass.DISCRETIONARY:
            return None
        # Ask each source in precedence order and stop at the first price.
        for source in self._sources:
            price = source.lookup(query)
            if price is not None:
                return price
        return BaselinePrice(source=BaselineSource.ESTIMATED)


def necessary_buckets(
    price: BaselinePrice,
    actual: Decimal,
    *,
    quantity: Decimal,
    pack_size: Decimal | None,
) -> LineBuckets:
    """Partition a necessary line with its resolved price.

    Args:
        price: The resolved baseline price.
        actual: The line total.
        quantity: Item quantity.
        pack_size: Amount of one quantity unit in baseline units, or ``None``
            when no pack size could be derived.

    Returns:
        LineBuckets: The baseline partition when a unit price and a pack size
        exist; otherwise the estimated partition (necessary equals the line
        total, zero premium).
    """
    if price.unit_price is None or pack_size is None:
        return estimated_line(actual)
    return necessary_line(
        actual,
        quantity=quantity,
        pack_size=pack_size,
        baseline_unit_price=price.unit_price,
    )
