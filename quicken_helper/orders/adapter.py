"""The order source adapter protocol.

A retailer order source (an export file, a captured payload, pasted text)
implements ``OrderSourceAdapter``. The adapter receives its input at
construction; ``read`` takes no input argument and returns ``Order`` objects
whose ``retailer`` equals ``adapter.retailer``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from quicken_helper.orders.model import Order
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
)

__all__ = ["OrderSourceAdapter", "OrderSourceError"]


class OrderSourceError(ValueError):
    """Raised when an adapter's input is not in the adapter's format.

    The import service also raises it when an adapter returns an order of a
    retailer other than its own.

    Attributes:
        detail: A message describing the input defect.
    """

    def __init__(self, detail: str) -> None:
        """Create the error.

        Args:
            detail: A message describing the input defect.
        """
        super().__init__(detail)
        self.detail = detail


class OrderSourceAdapter(Protocol):
    """A source of orders of one retailer.

    ``read`` raises ``OrderInvariantError`` from model construction, ``OSError``
    for input I/O, or ``OrderSourceError`` for input in the wrong format, and
    calls ``check_cancelled(cancellation)`` between orders.
    """

    @property
    def retailer(self) -> str:
        """Return the retailer identifier of every order this adapter reads."""
        ...

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> Sequence[Order]:
        """Read the orders of the adapter's input.

        Args:
            progress: Reporter of the read.
            cancellation: Token checked between orders; ``None`` disables it.

        Returns:
            The orders in source order.
        """
        ...
