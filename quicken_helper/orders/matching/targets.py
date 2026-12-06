"""Match targets of orders (matching rules 1 to 5).

A target is one charge, one refund, or the implied charge of an order without
charges. Each target expects one signed transaction amount inside a date window
of ``MATCH_WINDOW_DAYS`` days after its anchor date.

This module is pure: it imports no I/O, storage, or sidecar module.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from quicken_helper.orders.model import Order

__all__ = [
    "MATCH_WINDOW_DAYS",
    "MatchTarget",
    "TargetKind",
    "TargetRef",
    "build_targets",
    "charge_sign_amount",
    "in_window",
    "order_targets",
]

MATCH_WINDOW_DAYS = 5

type TargetKind = Literal["charge", "refund", "implied"]

TARGET_KINDS: tuple[TargetKind, ...] = ("charge", "implied", "refund")


@dataclass(frozen=True, order=True)
class TargetRef:
    """The identity of one match target.

    Instances sort by (``retailer``, ``order_id``, ``kind``, ``position``), the
    order of every matching result.

    Attributes:
        retailer: Retailer of the order.
        order_id: Order identifier.
        kind: ``charge``, ``refund``, or ``implied``.
        position: Charge or refund position; 0 for the implied target.
    """

    retailer: str
    order_id: str
    kind: TargetKind
    position: int


@dataclass(frozen=True, kw_only=True)
class MatchTarget:
    """A target with the amount and window it accepts.

    Attributes:
        ref: The target identity.
        expected_amount: The positive charge, refund, or total amount.
        window_start: The window anchor (order date for charges, refund date for
            refunds), or ``None`` for a refund without a date.
    """

    ref: TargetRef
    expected_amount: Decimal
    window_start: date | None


def charge_sign_amount(target: MatchTarget) -> Decimal:
    """Return the signed transaction amount a target expects (rule 3).

    This is the one place the sign convention is applied: a charge or implied
    target expects a debit (``-amount``) and a refund a credit (``+amount``), in
    ``Bank`` and ``CCard`` registers alike.

    Args:
        target: The match target.

    Returns:
        The signed amount.
    """
    if target.ref.kind == "refund":
        return target.expected_amount
    return -target.expected_amount


def in_window(target: MatchTarget, txn_date: date | None) -> bool:
    """Return whether a transaction date lies in the target window (rule 4).

    Args:
        target: The match target.
        txn_date: The transaction date, or ``None``.

    Returns:
        ``True`` when both dates are known and
        ``window_start <= txn_date <= window_start + MATCH_WINDOW_DAYS``.
    """
    if target.window_start is None or txn_date is None:
        return False
    end = target.window_start + timedelta(days=MATCH_WINDOW_DAYS)
    return target.window_start <= txn_date <= end


def order_targets(order: Order) -> tuple[MatchTarget, ...]:
    """Return the targets of one order (rule 2), charges first, then refunds.

    Args:
        order: The order.

    Returns:
        One ``charge`` target per charge, or one ``implied`` target for an order
        without charges and with a positive known total, then one ``refund``
        target per refund.
    """
    targets: list[MatchTarget] = []
    # Each charge is a target anchored on the order date (the charge date is
    # informational only).
    for position, charge in enumerate(order.charges):
        targets.append(
            _target(order, "charge", position, charge.amount, order.order_date)
        )
    # An order without charges is matched on its total when the total is positive.
    if not order.charges and order.total is not None and order.total > 0:
        targets.append(_target(order, "implied", 0, order.total, order.order_date))
    # Each refund is anchored on its own date, which may be unknown.
    for position, refund in enumerate(order.refunds):
        targets.append(
            _target(order, "refund", position, refund.amount, refund.refund_date)
        )
    return tuple(targets)


def build_targets(
    orders: Sequence[Order], *, sync_start: date
) -> tuple[tuple[MatchTarget, ...], int]:
    """Return the targets of every order dated on or after ``sync_start`` (rule 1).

    Args:
        orders: The orders.
        sync_start: The first order date that is matched.

    Returns:
        The targets and the number of orders excluded as dated before
        ``sync_start``.
    """
    targets: list[MatchTarget] = []
    excluded = 0
    # Orders before the sync start contribute no target and are only counted.
    for order in orders:
        if order.order_date < sync_start:
            excluded += 1
            continue
        targets.extend(order_targets(order))
    return tuple(targets), excluded


def _target(
    order: Order, kind: TargetKind, position: int, amount: Decimal, start: date | None
) -> MatchTarget:
    """Build one target of ``order``.

    Args:
        order: The order of the target.
        kind: The target kind.
        position: The target position.
        amount: The expected positive amount.
        start: The window anchor.

    Returns:
        The target.
    """
    return MatchTarget(
        ref=TargetRef(order.retailer, order.order_id, kind, position),
        expected_amount=amount,
        window_start=start,
    )
