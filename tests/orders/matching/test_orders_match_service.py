"""Tests of ``quicken_helper.orders.matching.service.OrderMatchService``."""

from __future__ import annotations

from datetime import date, timedelta
from typing import NamedTuple

import pytest

from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.matching.assign import ReviewItem
from quicken_helper.orders.matching.service import (
    MATCH_LABEL,
    ManualMatchError,
    ManualMatchReason,
    MatchRunSummary,
    OrderMatchService,
    OrderMatchStatus,
)
from quicken_helper.orders.matching.targets import TargetKind, TargetRef
from quicken_helper.orders.model import Order
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.orders.transactions import SourceTransaction, TransactionLoad
from quicken_helper.storage.database import Database
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    OperationCancelledError,
    ProgressReporter,
)
from tests.orders.fake_clock import FakeClock
from tests.orders.strategies import ORDER_DATE, RETAILER, matching_order, source_txn

SYNC_START = date(2025, 1, 1)
BEFORE_START = date(2024, 6, 1)


class FakeSource:
    """A transaction source that returns fixed transactions.

    Attributes:
        transactions: The transactions returned by ``read``.
    """

    def __init__(self, *transactions: SourceTransaction) -> None:
        """Hold the transactions.

        Args:
            transactions: The transactions.
        """
        self.transactions = transactions

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TransactionLoad:
        """Return the held transactions with no error."""
        return TransactionLoad(transactions=self.transactions, errors=())


class RecordingProgress:
    """A progress reporter that records calls and may cancel on an advance.

    Attributes:
        calls: The recorded calls.
        token: The token to cancel, or ``None``.
        cancel_on: The 1-based advance call that cancels the token.
    """

    def __init__(
        self, token: CancellationToken | None = None, *, cancel_on: int = 0
    ) -> None:
        """Hold the optional token and the advance that cancels it.

        Args:
            token: The token to cancel, or ``None``.
            cancel_on: The 1-based advance call that cancels the token.
        """
        self.calls: list[tuple[str, object]] = []
        self.token = token
        self.cancel_on = cancel_on

    def start(self, total: int | None, *, label: str = "") -> None:
        """Record the start."""
        self.calls.append(("start", (total, label)))

    def advance(self, count: int = 1) -> None:
        """Record the advance and cancel the token on the chosen call."""
        self.calls.append(("advance", count))
        advances = sum(1 for name, _ in self.calls if name == "advance")
        if self.token is not None and advances == self.cancel_on:
            self.token.cancel()

    def finish(self) -> None:
        """Record the finish."""
        self.calls.append(("finish", None))


class Env(NamedTuple):
    """The repositories and the service under test."""

    orders: OrderRepository
    matches: MatchRepository
    service: OrderMatchService


@pytest.fixture
def env(database: Database, clock: FakeClock) -> Env:
    """Return repositories and a service with sync start 2025-01-01."""
    orders = OrderRepository(database, clock=clock)
    matches = MatchRepository(database)
    service = OrderMatchService(orders, matches, sync_start=SYNC_START)
    return Env(orders, matches, service)


def ref(order_id: str, kind: TargetKind = "charge", position: int = 0) -> TargetRef:
    """Return a target of the synthetic retailer."""
    return TargetRef(RETAILER, order_id, kind, position)


def store(env: Env, *orders: Order) -> None:
    """Upsert each order."""
    # Store every order in its own transaction.
    for order in orders:
        env.orders.upsert(order)


def snapshot(env: Env) -> tuple[object, object, object]:
    """Return the matches, reviews, and rejections."""
    return (
        env.matches.list_matches(),
        env.matches.list_reviews(),
        env.matches.list_rejections(),
    )


def test_run_persists_auto_pairs_and_reviews(env: Env) -> None:
    """One certain charge is paired as auto; a two-candidate charge is reviewed."""
    # Arrange
    store(
        env,
        matching_order("SYN-ORDER-0001", charges=("30.00",)),
        matching_order("SYN-ORDER-0002", charges=("20.00",)),
    )
    source = FakeSource(
        source_txn("-30.00", payee="A"),
        source_txn("-20.00", payee="B"),
        source_txn("-20.00", payee="C"),
    )

    # Act
    env.service.run(source)

    # Assert
    assert [(m.target, m.status) for m in env.matches.list_matches()] == [
        (ref("SYN-ORDER-0001"), "auto")
    ]
    assert [(r.target, r.reason) for r in env.matches.list_reviews()] == [
        (ref("SYN-ORDER-0002"), "ambiguous")
    ]


def test_run_keeps_manual_matches(env: Env) -> None:
    """A manual match survives a run unchanged and its target is not reviewed."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("30.00",)))
    pinned = source_txn("-30.00", payee="A")
    other = source_txn("-30.00", payee="B")
    env.service.pair(ref("SYN-ORDER-0001"), pinned.key, [pinned, other])
    before = env.matches.list_matches()

    # Act
    env.service.run(FakeSource(pinned, other))

    # Assert
    assert env.matches.list_matches() == before
    assert before[0].status == "manual"
    assert env.matches.list_reviews() == ()


def test_run_cancelled_before_persist_writes_nothing(env: Env) -> None:
    """A token cancelled on the second advance stops the run before it writes."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("30.00",)))
    env.service.run(FakeSource())
    before = snapshot(env)
    token = CancellationToken()
    progress = RecordingProgress(token, cancel_on=2)

    # Act
    with pytest.raises(OperationCancelledError):
        env.service.run(
            FakeSource(source_txn("-30.00")), progress=progress, cancellation=token
        )

    # Assert
    assert snapshot(env) == before
    assert progress.calls[-1] == ("finish", None)


def test_run_reports_progress_stages(env: Env) -> None:
    """A run reports start(3), three advances, and finish, in that order."""
    # Arrange
    progress = RecordingProgress()

    # Act
    env.service.run(FakeSource(), progress=progress)

    # Assert
    assert progress.calls == [
        ("start", (3, MATCH_LABEL)),
        ("advance", 1),
        ("advance", 1),
        ("advance", 1),
        ("finish", None),
    ]
    assert MATCH_LABEL == "Matching orders"


def test_run_summary_counts(env: Env) -> None:
    """The summary counts auto and manual matches and each review reason."""
    # Arrange
    store(
        env,
        matching_order("SYN-ORDER-0001", charges=("10.00",)),
        matching_order("SYN-ORDER-0002", charges=("20.00",)),
        matching_order("SYN-ORDER-0003", charges=("30.00",)),
        matching_order("SYN-ORDER-0004", charges=("40.00",)),
        matching_order("SYN-ORDER-0005", refunds=(("5.00", None),)),
        matching_order("SYN-ORDER-0006", charges=("50.00",), order_date=BEFORE_START),
    )
    manual = source_txn("-20.00", payee="Manual")
    env.service.pair(ref("SYN-ORDER-0002"), manual.key, [manual])
    source = FakeSource(
        manual,
        source_txn("-10.00", payee="Auto"),
        source_txn("-30.00", payee="X"),
        source_txn("-30.00", payee="Y"),
    )

    # Act
    summary = env.service.run(source)

    # Assert
    assert summary == MatchRunSummary(
        matched_count=2,
        ambiguous_count=1,
        no_candidate_count=1,
        refund_date_unknown_count=1,
        excluded_before_start_count=1,
    )


def test_pair_outside_window_with_exact_amount(env: Env) -> None:
    """A manual pair ignores the date window when the amount is exact."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("20.00",)))
    late = source_txn("-20.00", ORDER_DATE + timedelta(days=10))

    # Act
    env.service.pair(ref("SYN-ORDER-0001"), late.key, [late])

    # Assert
    assert [(m.transaction_key, m.status) for m in env.matches.list_matches()] == [
        (late.key, "manual")
    ]


def test_pair_removes_review(env: Env) -> None:
    """Pairing a reviewed target removes its review."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("20.00",)))
    env.service.run(FakeSource())
    assert env.matches.list_reviews() == (
        ReviewItem(ref("SYN-ORDER-0001"), "no_candidate", ()),
    )
    txn = source_txn("-20.00", ORDER_DATE + timedelta(days=30))

    # Act
    env.service.pair(ref("SYN-ORDER-0001"), txn.key, [txn])

    # Assert
    assert env.matches.list_reviews() == ()


GOOD = source_txn("-20.00", payee="Good")
TRANSFER = source_txn("-20.00", payee="Transfer", is_transfer=True)
MISMATCH = source_txn("-25.00", payee="Mismatch")
USED = source_txn("-20.00", payee="Used")
UNKNOWN_KEY = "f" * 64

PAIR_REJECTIONS: dict[ManualMatchReason, tuple[TargetRef, str]] = {
    "unknown_target": (ref("SYN-ORDER-0404"), GOOD.key),
    "order_excluded": (ref("SYN-ORDER-0009"), GOOD.key),
    "target_already_matched": (ref("SYN-ORDER-0002"), GOOD.key),
    "unknown_transaction": (ref("SYN-ORDER-0001"), UNKNOWN_KEY),
    "transfer_transaction": (ref("SYN-ORDER-0001"), TRANSFER.key),
    "transaction_in_use": (ref("SYN-ORDER-0001"), USED.key),
    "amount_mismatch": (ref("SYN-ORDER-0001"), MISMATCH.key),
}


@pytest.mark.parametrize("reason", list(PAIR_REJECTIONS))
def test_pair_rejects(env: Env, reason: ManualMatchReason) -> None:
    """Each invalid manual pair raises its reason and writes nothing."""
    # Arrange
    store(
        env,
        matching_order("SYN-ORDER-0001", charges=("20.00",)),
        matching_order("SYN-ORDER-0002", charges=("20.00",)),
        matching_order("SYN-ORDER-0009", charges=("20.00",), order_date=BEFORE_START),
    )
    transactions = [GOOD, TRANSFER, MISMATCH, USED]
    env.service.pair(ref("SYN-ORDER-0002"), USED.key, transactions)
    before = snapshot(env)
    target, key = PAIR_REJECTIONS[reason]

    # Act
    with pytest.raises(ManualMatchError) as raised:
        env.service.pair(target, key, transactions)

    # Assert
    assert raised.value.reason == reason
    assert snapshot(env) == before


def test_pair_rejects_opposite_sign(env: Env) -> None:
    """A positive transaction cannot pay a charge target."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("20.00",)))
    credit = source_txn("20.00")

    # Act
    with pytest.raises(ManualMatchError) as raised:
        env.service.pair(ref("SYN-ORDER-0001"), credit.key, [credit])

    # Assert
    assert raised.value.reason == "amount_mismatch"
    assert env.matches.list_matches() == ()


def test_unpair_records_rejection_and_next_run_skips_pair(env: Env) -> None:
    """Unpairing an auto pair records a rejection that the next run honours."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("20.00",)))
    txn = source_txn("-20.00")
    env.service.run(FakeSource(txn))

    # Act
    key = env.service.unpair(ref("SYN-ORDER-0001"))
    summary = env.service.run(FakeSource(txn))

    # Assert
    assert key == txn.key
    assert [r.transaction_key for r in env.matches.list_rejections()] == [txn.key]
    assert env.matches.list_matches() == ()
    assert [(r.target, r.reason) for r in env.matches.list_reviews()] == [
        (ref("SYN-ORDER-0001"), "no_candidate")
    ]
    assert summary.matched_count == 0


@pytest.mark.parametrize(
    ("target", "reason"),
    [
        (ref("SYN-ORDER-0404"), "unknown_target"),
        (ref("SYN-ORDER-0001", position=1), "unknown_target"),
        (ref("SYN-ORDER-0001"), "target_not_matched"),
    ],
)
def test_unpair_rejects(env: Env, target: TargetRef, reason: str) -> None:
    """Unpairing an unknown or unmatched target raises its reason."""
    # Arrange
    store(env, matching_order("SYN-ORDER-0001", charges=("20.00",)))

    # Act
    with pytest.raises(ManualMatchError) as raised:
        env.service.unpair(target)

    # Assert
    assert raised.value.reason == reason
    assert env.matches.list_rejections() == ()


TWO_CHARGES = matching_order("SYN-ORDER-0001", charges=("20.00", "30.00"))
FIRST, SECOND = ref("SYN-ORDER-0001"), ref("SYN-ORDER-0001", position=1)


@pytest.mark.parametrize(
    ("order", "matched", "reviewed", "expected"),
    [
        (
            matching_order(charges=("20.00",), order_date=BEFORE_START),
            {FIRST},
            set[TargetRef](),
            "excluded",
        ),
        (TWO_CHARGES, {FIRST, SECOND}, set[TargetRef](), "matched"),
        (TWO_CHARGES, {FIRST}, {SECOND}, "partial"),
        (TWO_CHARGES, set[TargetRef](), {SECOND}, "review"),
        (TWO_CHARGES, set[TargetRef](), set[TargetRef](), "unmatched"),
        (matching_order(), set[TargetRef](), set[TargetRef](), "unmatched"),
    ],
    ids=["excluded", "matched", "partial", "review", "no-run", "no-target"],
)
def test_order_match_status(
    env: Env,
    order: Order,
    matched: set[TargetRef],
    reviewed: set[TargetRef],
    expected: OrderMatchStatus,
) -> None:
    """The derived status follows the precedence of the spec."""
    # Act
    status = env.service.order_match_status(order, matched=matched, reviewed=reviewed)

    # Assert
    assert status == expected


@pytest.mark.parametrize(
    ("txn", "present"),
    [
        (source_txn("-20.00", payee="Transfer", is_transfer=True), False),
        (source_txn("-20.00", None, payee="Undated"), False),
        (USED, False),
        (source_txn("-35.00", payee="Other amount"), False),
        (source_txn("-20.00", ORDER_DATE + timedelta(days=40), payee="Late"), True),
    ],
    ids=["transfer", "undated", "used", "amount", "qualifying"],
)
def test_review_candidates_rule(
    env: Env, txn: SourceTransaction, present: bool
) -> None:
    """Only a dated, unused, non-transfer transaction of a reviewed amount qualifies."""
    # Arrange
    store(
        env,
        matching_order("SYN-ORDER-0001", charges=("20.00",)),
        matching_order("SYN-ORDER-0002", charges=("20.00",)),
    )
    env.service.run(FakeSource())
    env.service.pair(ref("SYN-ORDER-0002"), USED.key, [USED])

    # Act
    candidates = env.service.review_candidates([txn])

    # Assert
    assert (txn in candidates) is present
