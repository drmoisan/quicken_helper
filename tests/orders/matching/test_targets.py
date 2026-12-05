"""Tests of match targets and the sign convention (matching rules 1 to 3)."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from quicken_helper.orders.matching.assign import match_orders
from quicken_helper.orders.matching.candidates import is_candidate
from quicken_helper.orders.matching.targets import (
    MatchTarget,
    TargetKind,
    TargetRef,
    build_targets,
    charge_sign_amount,
    order_targets,
)
from tests.orders.strategies import ORDER_DATE, matching_order, source_txn

SYNC_START = date(2025, 1, 1)


@pytest.mark.parametrize(
    ("kind", "expected"),
    [("charge", "-20.00"), ("implied", "-20.00"), ("refund", "20.00")],
)
@pytest.mark.parametrize("account_type", ["Bank", "CCard"])
def test_charge_sign_amount(kind: TargetKind, expected: str, account_type: str) -> None:
    """Charges and implied targets expect a debit and refunds a credit in both registers."""
    # Arrange
    target = MatchTarget(
        ref=TargetRef("example-retailer", "SYN-ORDER-0001", kind, 0),
        expected_amount=Decimal("20.00"),
        window_start=ORDER_DATE,
    )
    txn = source_txn(expected, account="Card", account_type=account_type)

    # Act
    signed = charge_sign_amount(target)

    # Assert
    assert signed == Decimal(expected)
    assert is_candidate(target, txn, set())


def test_targets_per_charge_and_refund() -> None:
    """Each charge and refund is a target with its amount and window anchor."""
    # Arrange
    order = matching_order(
        charges=("30.00", "20.00"), refunds=(("5.00", date(2025, 3, 10)),)
    )

    # Act
    targets = order_targets(order)

    # Assert
    assert [(t.ref.kind, t.ref.position) for t in targets] == [
        ("charge", 0),
        ("charge", 1),
        ("refund", 0),
    ]
    assert [t.expected_amount for t in targets] == [
        Decimal("30.00"),
        Decimal("20.00"),
        Decimal("5.00"),
    ]
    assert [t.window_start for t in targets] == [
        ORDER_DATE,
        ORDER_DATE,
        date(2025, 3, 10),
    ]


def test_implied_target_for_positive_total() -> None:
    """An order without charges and a total of 40.00 has one implied target."""
    # Act
    targets = order_targets(matching_order(total="40.00"))

    # Assert
    assert len(targets) == 1
    assert (targets[0].ref.kind, targets[0].ref.position) == ("implied", 0)
    assert targets[0].expected_amount == Decimal("40.00")


@pytest.mark.parametrize("total", [None, "0"])
def test_no_target_without_charges_and_total(total: str | None) -> None:
    """An order without charges and with a missing or zero total has no target."""
    # Act / Assert
    assert order_targets(matching_order(total=total)) == ()


def test_order_before_sync_start_is_excluded() -> None:
    """An order dated one day before the start is excluded and only counted."""
    # Arrange
    order = matching_order(
        order_date=SYNC_START - timedelta(days=1), charges=("20.00",)
    )
    txn = source_txn("-20.00", SYNC_START - timedelta(days=1))

    # Act
    result = match_orders([order], [txn], sync_start=SYNC_START)
    targets, excluded = build_targets([order], sync_start=SYNC_START)

    # Assert
    assert result.pairs == ()
    assert result.reviews == ()
    assert result.excluded_before_start_count == 1
    assert (targets, excluded) == ((), 1)
