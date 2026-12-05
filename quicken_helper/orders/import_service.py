"""``OrderImportService``: import an adapter's orders into the repository.

Each order is upserted in its own transaction, so orders already written stay
committed when a later order fails or the run is cancelled.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from quicken_helper.orders.adapter import OrderSourceError
from quicken_helper.orders.repository import UpsertOutcome
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

if TYPE_CHECKING:
    from datetime import date

    from quicken_helper.orders.adapter import OrderSourceAdapter
    from quicken_helper.orders.repository import OrderRepository

__all__ = ["IMPORT_LABEL", "ImportSummary", "OrderImportService"]

IMPORT_LABEL = "Importing orders"


@dataclass(frozen=True, kw_only=True)
class ImportSummary:
    """The counts of one import run.

    Attributes:
        read_count: Orders returned by the adapter.
        inserted_count: Orders written as new.
        updated_count: Orders whose stored content changed.
        unchanged_count: Orders whose stored content was identical (no write).
        skipped_before_start_count: Orders dated before ``sync_start``.
    """

    read_count: int
    inserted_count: int
    updated_count: int
    unchanged_count: int
    skipped_before_start_count: int


class OrderImportService:
    """Imports the orders of one adapter run into an ``OrderRepository``.

    Usage: construct with the repository and the sync start date (from the
    settings), then call ``import_from`` per adapter. The service reads the
    adapter's orders, skips orders dated before ``sync_start``, rejects an order
    of another retailer, and upserts the rest one transaction at a time.

    Attributes:
        _repository: The order repository.
        _sync_start: The first order date that is imported.
    """

    def __init__(self, repository: OrderRepository, *, sync_start: date) -> None:
        """Create the service.

        Args:
            repository: The order repository.
            sync_start: Orders with ``order_date < sync_start`` are skipped.
        """
        self._repository = repository
        self._sync_start = sync_start

    def import_from(
        self,
        adapter: OrderSourceAdapter,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> ImportSummary:
        """Import every order of an adapter.

        Args:
            adapter: The order source.
            progress: Receives ``start`` with the order count and label
                ``Importing orders``, ``advance`` after each order, and
                ``finish`` on every exit path.
            cancellation: Checked before each order; ``None`` disables it.

        Returns:
            The counts of the run.

        Raises:
            OrderSourceError: When an order's retailer differs from
                ``adapter.retailer``; earlier orders stay committed.
            OperationCancelledError: When the token is cancelled; earlier orders
                stay committed.

        Side effects:
            Writes orders through the repository, one transaction per order.
        """
        orders = adapter.read(cancellation=cancellation)
        counts = dict.fromkeys(UpsertOutcome, 0)
        skipped = 0
        progress.start(len(orders), label=IMPORT_LABEL)
        try:
            # Process the orders in source order, checking cancellation first
            # so that a cancelled run writes nothing further.
            for order in orders:
                check_cancelled(cancellation)
                # A foreign retailer is an adapter defect and stops the run; a
                # pre-start order is a normal skip; every other order is written.
                if order.retailer != adapter.retailer:
                    raise OrderSourceError(
                        f"order {order.order_id!r} has retailer {order.retailer!r},"
                        f" not the adapter retailer {adapter.retailer!r}"
                    )
                if order.order_date < self._sync_start:
                    skipped += 1
                else:
                    counts[self._repository.upsert(order)] += 1
                progress.advance()
        finally:
            progress.finish()
        return ImportSummary(
            read_count=len(orders),
            inserted_count=counts[UpsertOutcome.INSERTED],
            updated_count=counts[UpsertOutcome.UPDATED],
            unchanged_count=counts[UpsertOutcome.UNCHANGED],
            skipped_before_start_count=skipped,
        )
