"""Tests of ``quicken_helper.sidecar.handlers_orders`` (the ``orders.*`` methods)."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from orders_harness import (
    FIXED_TIME,
    MemoryBackend,
    memory_backend,
    orders_harness,
    qif_txn,
    seed,
)
from sidecar_harness import (
    DispatchHarness,
    QueuedExecutor,
    RecordingWriter,
    finished_of,
    make_dispatch_harness,
)

from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.orders.matching.service import MatchRunSummary, OrderMatchService
from quicken_helper.orders.matching.targets import TargetRef
from quicken_helper.orders.qif_source import QifTransactionSource
from quicken_helper.orders.transactions import SourceTransaction, TransactionSource
from quicken_helper.settings.model import Settings
from quicken_helper.settings.store import SettingsSnapshot
from quicken_helper.sidecar import context as sidecar_context
from quicken_helper.sidecar.context import (
    OrdersBackend,
    SidecarServices,
    SidecarState,
    default_orders_backend,
    default_orders_database,
)
from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.tasks import TaskManager
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.errors import StorageUnavailableError
from quicken_helper.storage.selection import StorageStatus
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
)
from tests.orders.strategies import ORDER_DATE, RETAILER, matching_order

O1, O2 = "SYN-ORDER-0001", "SYN-ORDER-0002"
BEFORE_START = date(2024, 6, 1)
ORDER_METHODS = [
    "orders.list",
    "orders.get",
    "orders.match.run",
    "orders.match.list",
    "orders.match.pair",
    "orders.match.unpair",
]


@pytest.fixture
def memory() -> Iterator[MemoryBackend]:
    """Yield an in-memory backend with sync start 2025-01-01; dispose it after."""
    built = memory_backend()
    yield built
    built.database.engine.dispose()


@pytest.fixture
def backend(memory: MemoryBackend) -> OrdersBackend:
    """Return the in-memory backend."""
    return memory.backend


def loaded(qif: list[ITransaction]) -> tuple[SourceTransaction, ...]:
    """Return the source transactions (with keys) of loaded QIF transactions."""
    return QifTransactionSource.from_transactions(qif, lines_read=1).read().transactions


def target(order_id: str = O1, kind: str = "charge", position: int = 0) -> JsonObject:
    """Return the target params of the synthetic retailer."""
    return {
        "retailer": RETAILER,
        "order_id": order_id,
        "target_kind": kind,
        "target_position": position,
    }


def ref(order_id: str = O1, position: int = 0) -> TargetRef:
    """Return a charge target of the synthetic retailer."""
    return TargetRef(RETAILER, order_id, "charge", position)


def error_of(answer: JsonObject) -> dict[str, Any]:
    """Return the error object of a response."""
    error: dict[str, Any] = answer["error"]
    return error


def run_empty(backend: OrdersBackend) -> None:
    """Run matching over no transactions, so every unpinned target is reviewed."""
    backend.service.run(QifTransactionSource.from_transactions([], lines_read=0))


def seed_one_per_status(backend: OrdersBackend) -> None:
    """Seed one order per match status: matched, partial, review, unmatched, excluded."""
    seed(
        backend,
        matching_order(O1, charges=("20.00",)),
        matching_order(O2, charges=("30.00", "35.00")),
        matching_order("SYN-ORDER-0003", charges=("40.00",)),
        matching_order("SYN-ORDER-0004"),
        matching_order("SYN-ORDER-0009", charges=("10.00",), order_date=BEFORE_START),
    )
    txns = loaded([qif_txn("-20.00"), qif_txn("-30.00")])
    backend.service.pair(ref(O1), txns[0].key, txns)
    backend.service.pair(ref(O2), txns[1].key, txns)
    run_empty(backend)


def test_orders_list_returns_summaries_with_status(backend: OrdersBackend) -> None:
    """Two orders list in repository order with their derived status."""
    # Arrange
    seed(backend, matching_order(O1, charges=("20.00",)), matching_order(O2))
    qif = [qif_txn("-20.00")]
    harness = orders_harness(backend, qif=qif)
    harness.send(
        "orders.match.pair", {**target(), "transaction_key": loaded(qif)[0].key}
    )

    # Act
    answer = harness.send("orders.list", request_id=2)

    # Assert
    rows = answer["result"]["orders"]
    assert [(r["order_id"], r["match_status"]) for r in rows] == [
        (O1, "matched"),
        (O2, "unmatched"),
    ]


@pytest.mark.parametrize(
    ("status", "order_id"),
    [
        ("matched", O1),
        ("partial", O2),
        ("review", "SYN-ORDER-0003"),
        ("unmatched", "SYN-ORDER-0004"),
        ("excluded", "SYN-ORDER-0009"),
    ],
)
def test_orders_list_filters_by_match_status(
    backend: OrdersBackend, status: str, order_id: str
) -> None:
    """Each status filter returns exactly the order of that status."""
    # Arrange
    seed_one_per_status(backend)

    # Act
    answer = orders_harness(backend).send("orders.list", {"match_status": status})

    # Assert
    assert [r["order_id"] for r in answer["result"]["orders"]] == [order_id]


def test_orders_list_rejects_unknown_match_status(backend: OrdersBackend) -> None:
    """An unknown status is -32602 naming ``match_status``."""
    # Act
    answer = orders_harness(backend).send("orders.list", {"match_status": "other"})

    # Assert
    assert error_of(answer)["code"] == -32602
    assert error_of(answer)["data"]["param"] == "match_status"


def test_orders_get_returns_detail(backend: OrdersBackend) -> None:
    """The detail carries the item, charge, refund, match, and review rows."""
    # Arrange
    seed(backend, matching_order(O1, charges=("20.00",), refunds=(("5.00", None),)))
    txns = loaded([qif_txn("-20.00")])
    backend.service.pair(ref(), txns[0].key, txns)
    run_empty(backend)

    # Act
    answer = orders_harness(backend).send(
        "orders.get", {"retailer": RETAILER, "order_id": O1}
    )

    # Assert
    order = answer["result"]["order"]
    assert [len(order[k]) for k in ("items", "charges", "refunds", "matches")] == [
        1,
        1,
        1,
        1,
    ]
    assert order["matches"][0]["transaction_key"] == txns[0].key
    assert [(r["reason"], r["expected_amount"]) for r in order["reviews"]] == [
        ("refund_date_unknown", "5.00")
    ]
    assert order["match_status"] == "partial"


def test_orders_get_unknown_order(backend: OrdersBackend) -> None:
    """An unknown order is -32602 with reason ``unknown_order``."""
    # Act
    answer = orders_harness(backend).send(
        "orders.get", {"retailer": RETAILER, "order_id": "SYN-ORDER-0404"}
    )

    # Assert
    assert error_of(answer)["code"] == -32602
    assert error_of(answer)["data"]["reason"] == "unknown_order"


def test_match_run_without_qif_is_invalid_state(backend: OrdersBackend) -> None:
    """Without a loaded QIF the run is -32002 with ``required`` ``qif_loaded``."""
    # Act
    answer = orders_harness(backend).send("orders.match.run", {})

    # Assert
    assert error_of(answer)["code"] == -32002
    assert error_of(answer)["data"] == {"required": "qif_loaded"}


def test_match_run_no_account_block_starts_no_task(backend: OrdersBackend) -> None:
    """A QIF text with lines and no transaction is -32004 before any task."""
    # Arrange
    harness = orders_harness(backend, qif=[], lines_read=4)

    # Act
    answer = harness.send("orders.match.run", {})

    # Assert
    assert error_of(answer)["code"] == -32004
    assert error_of(answer)["data"]["reason"] == "no_account_block"
    assert harness.context.tasks.is_busy is False
    assert [m for m in harness.sink.messages if "method" in m] == []


def summary_harness(backend: OrdersBackend, **kwargs: Any) -> DispatchHarness:
    """Seed the scenario of ``test_run_summary_counts`` and return a harness."""
    seed(
        backend,
        matching_order(O1, charges=("10.00",)),
        matching_order(O2, charges=("20.00",)),
        matching_order("SYN-ORDER-0003", charges=("30.00",)),
        matching_order("SYN-ORDER-0004", charges=("40.00",)),
        matching_order("SYN-ORDER-0005", refunds=(("5.00", None),)),
        matching_order("SYN-ORDER-0006", charges=("50.00",), order_date=BEFORE_START),
    )
    qif = [
        qif_txn("-20.00", payee="Manual"),
        qif_txn("-10.00", payee="Auto"),
        qif_txn("-30.00", payee="X"),
        qif_txn("-30.00", payee="Y"),
    ]
    txns = loaded(qif)
    backend.service.pair(ref(O2), txns[0].key, txns)
    return orders_harness(backend, qif=qif, **kwargs)


def test_match_run_finishes_with_counts(backend: OrdersBackend) -> None:
    """The run's ``task.finished`` result holds the summary counts."""
    # Arrange
    harness = summary_harness(backend)

    # Act
    answer = harness.send("orders.match.run", {})

    # Assert
    assert answer["result"] == {"task_id": "task-1"}
    finished = finished_of(harness.sink)
    assert finished == [
        {
            "task_id": "task-1",
            "outcome": "succeeded",
            "result": dataclasses.asdict(
                MatchRunSummary(
                    matched_count=2,
                    ambiguous_count=1,
                    no_candidate_count=1,
                    refund_date_unknown_count=1,
                    excluded_before_start_count=1,
                )
            ),
        }
    ]


def test_match_run_emits_progress_notifications(backend: OrdersBackend) -> None:
    """The run reports progress from 0.0 to 1.0 before one ``task.finished``."""
    # Arrange
    harness = summary_harness(backend)

    # Act
    harness.send("orders.match.run", {})

    # Assert
    methods = [m["method"] for m in harness.sink.messages if "method" in m]
    progress = [
        m["params"] for m in harness.sink.messages if m.get("method") == "task.progress"
    ]
    assert methods[-1] == "task.finished"
    assert methods.count("task.finished") == 1
    assert {(p["task_id"], p["message"]) for p in progress} == {
        ("task-1", "Matching orders")
    }
    assert (progress[0]["fraction"], progress[-1]["fraction"]) == (0.0, 1.0)


class CancellingWriter(RecordingWriter):
    """Sink that cancels the task when the first ``task.progress`` is written."""

    def __init__(self) -> None:
        """Create the sink; ``manager`` is attached after the manager exists."""
        super().__init__()
        self.manager: TaskManager | None = None
        self.cancelled = False

    def write(self, data: bytes) -> int:
        """Record ``data``; on the first progress, cancel its task."""
        written = super().write(data)
        last = self.messages[-1]
        if not self.cancelled and last.get("method") == "task.progress":
            self.cancelled = True
            assert self.manager is not None
            self.manager.cancel(last["params"]["task_id"]).start()
        return written


def test_match_run_cancel_mid_run(backend: OrdersBackend) -> None:
    """A cancel during the run finishes it as cancelled and writes no match."""
    # Arrange
    sink = CancellingWriter()
    harness = summary_harness(backend, sink=sink)
    sink.manager = harness.context.tasks
    before = backend.matches.list_matches()

    # Act
    harness.send("orders.match.run", {})

    # Assert
    finished = finished_of(sink)
    assert [(f["outcome"], f["error"]["code"]) for f in finished] == [
        ("cancelled", -32006)
    ]
    assert backend.matches.list_matches() == before


class ExplodingService(OrderMatchService):
    """A match service whose run raises an unexpected error."""

    def run(
        self,
        source: TransactionSource,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> MatchRunSummary:
        """Raise an unexpected error."""
        raise RuntimeError("synthetic failure")


def test_match_run_service_error_finishes_with_32603(backend: OrdersBackend) -> None:
    """An unexpected service error finishes the task with -32603."""
    # Arrange
    service = ExplodingService(
        backend.orders, backend.matches, sync_start=date(2025, 1, 1)
    )
    failing = dataclasses.replace(backend, service=service)
    harness = orders_harness(failing, qif=[qif_txn("-20.00")])

    # Act
    harness.send("orders.match.run", {})

    # Assert
    assert [f["error"]["code"] for f in finished_of(harness.sink)] == [-32603]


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


@pytest.mark.parametrize("method", ORDER_METHODS)
def test_orders_methods_busy_while_task_registered(
    backend: OrdersBackend, method: str
) -> None:
    """Every orders method is -32007 while a task is registered."""
    # Arrange
    harness = orders_harness(backend, executor=QueuedExecutor())
    harness.context.tasks.begin(lambda progress, token: {}).start()

    # Act
    answer = harness.send(method, {})

    # Assert
    assert error_of(answer)["code"] == -32007


def test_orders_backend_uses_default_sync_start() -> None:
    """The default factory reads the default sync start 2025-01-01 (inclusive)."""
    # Arrange
    database = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    built = default_orders_backend(
        database=lambda: database,
        read_settings=lambda: SettingsSnapshot(Settings(), "defaults", ()),
    )
    seed(
        built,
        matching_order(O1, order_date=date(2024, 12, 31)),
        matching_order(O2, order_date=date(2025, 1, 1)),
    )

    # Act
    answer = orders_harness(built).send("orders.list", {})
    database.engine.dispose()

    # Assert
    assert SidecarServices().orders_backend is default_orders_backend
    assert built.sync_start == date(2025, 1, 1)
    assert [(r["order_id"], r["match_status"]) for r in answer["result"]["orders"]] == [
        (O1, "excluded"),
        (O2, "unmatched"),
    ]


def test_orders_backend_built_once_and_storage_errors_are_invalid_state(
    backend: OrdersBackend,
) -> None:
    """Storage that is not ready is -32002; a ready backend is built once and cached."""
    # Arrange
    calls: list[str] = []
    status = StorageStatus("sqlite", "unavailable", None, (), "available")

    def factory() -> OrdersBackend:
        """Fail on the first call, then return the backend."""
        calls.append("built")
        if len(calls) == 1:
            raise StorageUnavailableError(status)
        return backend

    harness = make_dispatch_harness(
        services=SidecarServices(orders_backend=factory), state=SidecarState()
    )

    # Act
    failed = harness.send("orders.list", {}, request_id=1)
    first = harness.send("orders.list", {}, request_id=2)
    second = harness.send("orders.list", {}, request_id=3)

    # Assert
    assert error_of(failed)["data"] == {"required": "storage"}
    assert first["result"] == second["result"] == {"orders": []}
    assert calls == ["built", "built"]


def test_default_orders_database_uses_foundation_selector(
    monkeypatch: pytest.MonkeyPatch, memory: MemoryBackend
) -> None:
    """The default database is the ready database of the foundation selector."""

    # Arrange
    class Selector:
        """Selector stand-in returning the in-memory database."""

        def database(self) -> object:
            """Return the in-memory database."""
            return memory.database

    class Foundation:
        """Foundation stand-in returning the selector."""

        def selector(self) -> Selector:
            """Return the selector stand-in."""
            return Selector()

    monkeypatch.setattr(sidecar_context, "default_foundation", Foundation)

    # Act
    database = default_orders_database()

    # Assert
    assert database is memory.database
