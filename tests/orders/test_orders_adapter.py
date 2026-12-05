"""Tests of the ``OrderSourceAdapter`` and ``TransactionSource`` protocols."""

from __future__ import annotations

from collections.abc import Sequence

from strategies import RETAILER, make_order

from quicken_helper.orders.adapter import OrderSourceAdapter, OrderSourceError
from quicken_helper.orders.model import Order
from quicken_helper.orders.transactions import TransactionLoad, TransactionSource
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)


class FakeAdapter:
    """A test-only adapter returning fixed orders of one retailer."""

    def __init__(self, orders: Sequence[Order]) -> None:
        """Store the orders to return."""
        self._orders = tuple(orders)

    @property
    def retailer(self) -> str:
        """Return the synthetic retailer."""
        return RETAILER

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> Sequence[Order]:
        """Return the stored orders, checking cancellation between them."""
        result: list[Order] = []
        # Check cancellation before each order, as the protocol requires.
        for order in self._orders:
            check_cancelled(cancellation)
            result.append(order)
        return result


class FakeSource:
    """A test-only transaction source returning an empty load."""

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TransactionLoad:
        """Return an empty load."""
        return TransactionLoad(transactions=(), errors=())


def test_fake_adapter_and_source_satisfy_protocols() -> None:
    """Typed assignment to the protocols type-checks and the fakes behave."""
    # Arrange
    adapter: OrderSourceAdapter = FakeAdapter([make_order()])
    source: TransactionSource = FakeSource()

    # Act
    orders = adapter.read()
    load = source.read()

    # Assert
    assert adapter.retailer == RETAILER
    assert len(orders) == 1
    assert load.transactions == ()


def test_order_source_error_carries_detail() -> None:
    """``OrderSourceError`` is a ValueError carrying its detail."""
    # Act
    error = OrderSourceError("not an order export")

    # Assert
    assert isinstance(error, ValueError)
    assert error.detail == "not an order export"
