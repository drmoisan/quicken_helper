"""Tests of ``quicken_helper.orders.import_service.OrderImportService``."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

import pytest
from fake_clock import FakeClock
from strategies import RETAILER, matching_order

from quicken_helper.orders.adapter import OrderSourceError
from quicken_helper.orders.import_service import (
    IMPORT_LABEL,
    ImportSummary,
    OrderImportService,
)
from quicken_helper.orders.model import Order
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.storage.database import Database
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    OperationCancelledError,
    ProgressReporter,
)

SYNC_START = date(2025, 1, 1)


class FakeAdapter:
    """An order source that returns fixed orders of the synthetic retailer.

    Attributes:
        orders: The orders returned by ``read``.
    """

    def __init__(self, *orders: Order) -> None:
        """Hold the orders to return.

        Args:
            orders: The orders.
        """
        self.orders = orders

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
        """Return the held orders."""
        return self.orders


class CancellingProgress:
    """A progress reporter that records calls and cancels after the first advance.

    Attributes:
        calls: The recorded calls.
        token: The token cancelled on the first ``advance``.
    """

    def __init__(self, token: CancellationToken) -> None:
        """Hold the token to cancel.

        Args:
            token: The run's token.
        """
        self.calls: list[tuple[str, object]] = []
        self.token = token

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record the start."""
        self.calls.append(("start", (total, label)))

    def advance(self, count: int = 1) -> None:
        """Record the advance and cancel the token."""
        self.calls.append(("advance", count))
        self.token.cancel()

    def finish(self) -> None:
        """Record the finish."""
        self.calls.append(("finish", None))


@pytest.fixture
def repository(database: Database, clock: FakeClock) -> OrderRepository:
    """Return a repository over the test database."""
    return OrderRepository(database, clock=clock)


@pytest.fixture
def service(repository: OrderRepository) -> OrderImportService:
    """Return a service with sync start 2025-01-01."""
    return OrderImportService(repository, sync_start=SYNC_START)


def test_second_import_is_all_unchanged(service: OrderImportService) -> None:
    """A second import of the same two orders reports both as unchanged."""
    # Arrange
    adapter = FakeAdapter(
        matching_order("SYN-ORDER-0001"), matching_order("SYN-ORDER-0002")
    )
    service.import_from(adapter)

    # Act
    summary = service.import_from(adapter)

    # Assert
    assert summary == ImportSummary(
        read_count=2,
        inserted_count=0,
        updated_count=0,
        unchanged_count=2,
        skipped_before_start_count=0,
    )


def test_orders_before_sync_start_are_skipped(
    service: OrderImportService, repository: OrderRepository
) -> None:
    """An order dated one day before the sync start is counted and not written."""
    # Arrange
    adapter = FakeAdapter(matching_order(order_date=date(2024, 12, 31)))

    # Act
    summary = service.import_from(adapter)

    # Assert
    assert repository.get_order(RETAILER, "SYN-ORDER-0001") is None
    assert summary.skipped_before_start_count == 1
    assert summary.inserted_count == 0


def test_order_dated_sync_start_is_imported(
    service: OrderImportService, repository: OrderRepository
) -> None:
    """An order dated exactly on the sync start is written (inclusive edge)."""
    # Arrange
    order = matching_order(order_date=SYNC_START)

    # Act
    summary = service.import_from(FakeAdapter(order))

    # Assert
    assert repository.get_order(RETAILER, "SYN-ORDER-0001") == order
    assert summary.inserted_count == 1
    assert summary.skipped_before_start_count == 0


def test_retailer_mismatch_raises_and_keeps_prior_upserts(
    service: OrderImportService, repository: OrderRepository
) -> None:
    """A foreign-retailer order raises after the earlier order is committed."""
    # Arrange
    adapter = FakeAdapter(
        matching_order("SYN-ORDER-0001"),
        matching_order("SYN-ORDER-0002", retailer="other-retailer"),
    )

    # Act
    with pytest.raises(OrderSourceError) as raised:
        service.import_from(adapter)

    # Assert
    assert "other-retailer" in raised.value.detail
    assert repository.get_order(RETAILER, "SYN-ORDER-0001") is not None
    assert repository.get_order("other-retailer", "SYN-ORDER-0002") is None


def test_cancellation_between_orders_keeps_prior_upserts(
    service: OrderImportService, repository: OrderRepository
) -> None:
    """Cancelling after the first upsert stops before the second order."""
    # Arrange
    token = CancellationToken()
    progress = CancellingProgress(token)
    adapter = FakeAdapter(
        matching_order("SYN-ORDER-0001"), matching_order("SYN-ORDER-0002")
    )

    # Act
    with pytest.raises(OperationCancelledError):
        service.import_from(adapter, progress=progress, cancellation=token)

    # Assert
    assert repository.get_order(RETAILER, "SYN-ORDER-0001") is not None
    assert repository.get_order(RETAILER, "SYN-ORDER-0002") is None
    assert progress.calls == [
        ("start", (2, IMPORT_LABEL)),
        ("advance", 1),
        ("finish", None),
    ]


def test_summary_counts(service: OrderImportService) -> None:
    """One new, one changed, one unchanged, and one pre-start order each count 1."""
    # Arrange
    service.import_from(
        FakeAdapter(
            matching_order("SYN-ORDER-0002", charges=("10.00",)),
            matching_order("SYN-ORDER-0003"),
        )
    )
    adapter = FakeAdapter(
        matching_order("SYN-ORDER-0001"),
        matching_order("SYN-ORDER-0002", charges=("12.00",)),
        matching_order("SYN-ORDER-0003"),
        matching_order("SYN-ORDER-0004", order_date=date(2024, 6, 1)),
    )

    # Act
    summary = service.import_from(adapter)

    # Assert
    assert summary == ImportSummary(
        read_count=4,
        inserted_count=1,
        updated_count=1,
        unchanged_count=1,
        skipped_before_start_count=1,
    )
