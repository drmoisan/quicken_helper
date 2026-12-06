"""Tests of the manual ``orders.match.*`` methods of ``handlers_orders``.

Covers ``orders.match.list``, ``orders.match.pair``, and ``orders.match.unpair``;
the listing, detail, and run methods are tested in ``test_sidecar_handlers_orders.py``.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from orders_harness import (
    BEFORE_START,
    O1,
    O2,
    MemoryBackend,
    error_of,
    loaded,
    memory_backend,
    orders_harness,
    qif_txn,
    ref,
    run_empty,
    seed,
    target,
)

from quicken_helper.sidecar.context import OrdersBackend
from tests.orders.strategies import ORDER_DATE, matching_order


@pytest.fixture
def backend() -> Iterator[OrdersBackend]:
    """Yield an in-memory backend with sync start 2025-01-01; dispose it after."""
    built: MemoryBackend = memory_backend()
    yield built.backend
    built.database.engine.dispose()


def test_match_list_returns_matches_reviews_candidates(backend: OrdersBackend) -> None:
    """Only a dated, unused, non-transfer transaction of a reviewed amount is listed."""
    # Arrange
    seed(
        backend,
        matching_order(O1, charges=("30.00",)),
        matching_order(O2, charges=("20.00",)),
    )
    qif = [
        qif_txn("-20.00", ORDER_DATE + timedelta(days=40), payee="Late"),
        qif_txn("-20.00", payee="Transfer", category="[Savings]"),
        qif_txn("-20.00", None, payee="Undated"),
        qif_txn("-30.00", payee="Matched"),
    ]
    txns = loaded(qif)
    harness = orders_harness(backend, qif=qif)
    harness.context.state.data.qif_stats = None
    paired = harness.send(
        "orders.match.pair", {**target(), "transaction_key": txns[3].key}
    )
    run_empty(backend)

    # Act
    answer = harness.send("orders.match.list", {}, request_id=2)

    # Assert
    result = answer["result"]
    assert [m["transaction_key"] for m in paired["result"]["matches"]] == [txns[3].key]
    assert [m["transaction_key"] for m in result["matches"]] == [txns[3].key]
    assert [
        (r["order_id"], r["reason"], r["expected_amount"]) for r in result["reviews"]
    ] == [(O2, "no_candidate", "20.00")]
    assert [c["transaction_key"] for c in result["candidates"]] == [txns[0].key]


def test_match_list_candidates_empty_without_qif(backend: OrdersBackend) -> None:
    """Without a loaded QIF the candidate list is empty."""
    # Arrange
    seed(backend, matching_order(O1, charges=("20.00",)))
    run_empty(backend)

    # Act
    answer = orders_harness(backend).send("orders.match.list", {})

    # Assert
    assert answer["result"]["candidates"] == []
    assert len(answer["result"]["reviews"]) == 1


PAIR_QIF = [
    qif_txn("-20.00", payee="Good"),
    qif_txn("-20.00", payee="Transfer", category="[Savings]"),
    qif_txn("-25.00", payee="Mismatch"),
    qif_txn("-20.00", payee="Used"),
]


@pytest.mark.parametrize(
    ("reason", "order_id", "key_index"),
    [
        ("unknown_target", "SYN-ORDER-0404", 0),
        ("order_excluded", "SYN-ORDER-0009", 0),
        ("target_already_matched", O2, 0),
        ("unknown_transaction", O1, None),
        ("transfer_transaction", O1, 1),
        ("transaction_in_use", O1, 3),
        ("amount_mismatch", O1, 2),
    ],
)
def test_match_pair_reasons(
    backend: OrdersBackend, reason: str, order_id: str, key_index: int | None
) -> None:
    """Each refused pair is -32602 with its reason."""
    # Arrange
    seed(
        backend,
        matching_order(O1, charges=("20.00",)),
        matching_order(O2, charges=("20.00",)),
        matching_order("SYN-ORDER-0009", charges=("20.00",), order_date=BEFORE_START),
    )
    txns = loaded(PAIR_QIF)
    backend.service.pair(ref(O2), txns[3].key, txns)
    # A missing index stands for a key that no loaded transaction carries.
    key = "f" * 64 if key_index is None else txns[key_index].key

    # Act
    answer = orders_harness(backend, qif=PAIR_QIF).send(
        "orders.match.pair", {**target(order_id), "transaction_key": key}
    )

    # Assert
    assert error_of(answer)["code"] == -32602
    assert error_of(answer)["data"]["reason"] == reason


def test_match_pair_without_qif(backend: OrdersBackend) -> None:
    """Pairing without a loaded QIF is -32002."""
    # Act
    answer = orders_harness(backend).send(
        "orders.match.pair", {**target(), "transaction_key": "f" * 64}
    )

    # Assert
    assert error_of(answer)["code"] == -32002


@pytest.mark.parametrize(
    ("order_id", "reason"),
    [("SYN-ORDER-0404", "unknown_target"), (O1, "target_not_matched")],
)
def test_match_unpair_reasons(
    backend: OrdersBackend, order_id: str, reason: str
) -> None:
    """Unpairing an unknown or unmatched target is -32602 with its reason."""
    # Arrange
    seed(backend, matching_order(O1, charges=("20.00",)))

    # Act
    answer = orders_harness(backend).send("orders.match.unpair", target(order_id))

    # Assert
    assert error_of(answer)["code"] == -32602
    assert error_of(answer)["data"] == {"param": "", "reason": reason}


def test_match_unpair_returns_matches(backend: OrdersBackend) -> None:
    """A successful unpair returns the remaining matches and records a rejection."""
    # Arrange
    seed(backend, matching_order(O1, charges=("20.00",)))
    txns = loaded([qif_txn("-20.00")])
    backend.service.pair(ref(), txns[0].key, txns)

    # Act
    answer = orders_harness(backend).send("orders.match.unpair", target())

    # Assert
    assert answer["result"] == {"matches": []}
    assert [r.transaction_key for r in backend.matches.list_rejections()] == [
        txns[0].key
    ]
