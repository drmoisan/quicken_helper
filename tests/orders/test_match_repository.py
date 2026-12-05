"""Tests of ``quicken_helper.orders.match_repository.MatchRepository``."""

from __future__ import annotations

import pytest
from fake_clock import FakeClock
from sqlalchemy.exc import IntegrityError
from strategies import matching_order, source_txn

from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.matching.assign import (
    MatchPair,
    MatchResult,
    Rejection,
    ReviewItem,
)
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.storage.database import Database


def ref(order_id: str, kind: TargetKind = "charge", position: int = 0) -> TargetRef:
    """Return a target of the synthetic retailer."""
    return TargetRef("example-retailer", order_id, kind, position)


@pytest.fixture
def matches(database: Database, clock: FakeClock) -> MatchRepository:
    """Return a match repository over a database holding three orders."""
    orders = OrderRepository(database, clock=clock)
    # Store three orders with two charges and one refund each.
    for order_id in ("SYN-ORDER-0001", "SYN-ORDER-0002", "SYN-ORDER-0003"):
        orders.upsert(
            matching_order(
                order_id, charges=("30.00", "20.00"), refunds=(("5.00", None),)
            )
        )
    return MatchRepository(database)


def test_replace_auto_results_keeps_manual(matches: MatchRepository) -> None:
    """Replacing keeps ``manual`` matches and swaps the auto pairs and reviews."""
    # Arrange
    manual = source_txn("-30.00", payee="Manual")
    old_auto = source_txn("-20.00", payee="Old")
    new_auto = source_txn("-20.00", payee="New")
    matches.pin(ref("SYN-ORDER-0001"), manual)
    matches.replace_auto_results(
        MatchResult(
            pairs=(MatchPair(ref("SYN-ORDER-0001", position=1), old_auto.key),),
            reviews=(ReviewItem(ref("SYN-ORDER-0002"), "no_candidate", ()),),
            excluded_before_start_count=0,
        ),
        transactions={old_auto.key: old_auto},
    )
    new_review = ReviewItem(ref("SYN-ORDER-0003"), "ambiguous", ("aa", "bb"))

    # Act
    matches.replace_auto_results(
        MatchResult(
            pairs=(MatchPair(ref("SYN-ORDER-0002", position=1), new_auto.key),),
            reviews=(new_review,),
            excluded_before_start_count=0,
        ),
        transactions={new_auto.key: new_auto},
    )

    # Assert
    assert [
        (m.target, m.transaction_key, m.status) for m in matches.list_matches()
    ] == [
        (ref("SYN-ORDER-0001"), manual.key, "manual"),
        (ref("SYN-ORDER-0002", position=1), new_auto.key, "auto"),
    ]
    assert matches.list_reviews() == (new_review,)


def test_pin_removes_rejection(matches: MatchRepository) -> None:
    """Pinning a rejected pair stores a manual match and removes the rejection."""
    # Arrange
    txn = source_txn("-30.00")
    matches.pin(ref("SYN-ORDER-0001"), txn)
    matches.unpin(ref("SYN-ORDER-0001"))

    # Act
    matches.pin(ref("SYN-ORDER-0001"), txn)

    # Assert
    assert [m.status for m in matches.list_matches()] == ["manual"]
    assert matches.list_rejections() == ()


@pytest.mark.parametrize("status", ["auto", "manual"])
def test_unpin_records_rejection(matches: MatchRepository, status: str) -> None:
    """Unpinning an auto or manual match removes it and records a rejection."""
    # Arrange
    txn = source_txn("-30.00")
    target = ref("SYN-ORDER-0001")
    if status == "manual":
        matches.pin(target, txn)
    else:
        matches.replace_auto_results(
            MatchResult(
                pairs=(MatchPair(target, txn.key),),
                reviews=(),
                excluded_before_start_count=0,
            ),
            transactions={txn.key: txn},
        )

    # Act
    key = matches.unpin(target)

    # Assert
    assert key == txn.key
    assert matches.list_matches() == ()
    assert matches.list_rejections() == (Rejection(target, txn.key),)


def test_unpin_without_match_writes_nothing(matches: MatchRepository) -> None:
    """Unpinning an unmatched or unknown target returns ``None``."""
    # Act / Assert
    assert matches.unpin(ref("SYN-ORDER-0001")) is None
    assert matches.unpin(ref("SYN-ORDER-0404")) is None
    assert matches.list_rejections() == ()


def test_transaction_key_unique(matches: MatchRepository) -> None:
    """A key already matched cannot be pinned to a second target."""
    # Arrange
    txn = source_txn("-30.00")
    matches.pin(ref("SYN-ORDER-0001"), txn)

    # Act / Assert
    with pytest.raises(IntegrityError):
        matches.pin(ref("SYN-ORDER-0002"), txn)
    assert [m.target for m in matches.list_matches()] == [ref("SYN-ORDER-0001")]


def test_lists_sorted(matches: MatchRepository) -> None:
    """Matches, reviews, and rejections list by retailer, order, kind, position."""
    # Arrange
    targets = [
        ref("SYN-ORDER-0003"),
        ref("SYN-ORDER-0002", "refund"),
        ref("SYN-ORDER-0002", position=1),
        ref("SYN-ORDER-0001"),
    ]
    expected = sorted(targets)
    rejected = [source_txn("-1.00", payee=f"Rejected {letter}") for letter in "ABCD"]
    kept = [source_txn("-1.00", payee=f"Kept {letter}") for letter in "ABCD"]
    # Pin and unpin in reverse order to fill the rejections.
    for target, txn in zip(targets, rejected, strict=True):
        matches.pin(target, txn)
        matches.unpin(target)
    # Pin other transactions, still in reverse order, to fill the matches.
    for target, txn in zip(targets, kept, strict=True):
        matches.pin(target, txn)
    matches.replace_auto_results(
        MatchResult(
            pairs=(),
            reviews=tuple(ReviewItem(t, "no_candidate", ()) for t in targets),
            excluded_before_start_count=0,
        ),
        transactions={},
    )

    # Act
    listed = (
        [m.target for m in matches.list_matches()],
        [r.target for r in matches.list_reviews()],
        [r.target for r in matches.list_rejections()],
    )

    # Assert
    assert listed == (expected, expected, expected)
