"""Tests for ``quicken_helper.sidecar.handlers_match``.

The session state is built in memory from ``QTransaction`` and
``ExcelTransaction`` values; the category name sources are injected fakes,
and the task runner is inline. Covers each method's success shape and -32002
path (SD11), index identity with equal-valued rows and out-of-range indices
(SD12), non-match reasons (SD22), the no-op unpair, and the two
cancellation check points of ``match.categories.run`` (SD13).
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Future
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from sidecar_harness import RecordingWriter, finished_of, make_handler_context

from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.controllers.task_runner import InlineExecutor
from quicken_helper.data_model.excel import ExcelTransaction
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import QTransaction
from quicken_helper.sidecar.context import (
    Handler,
    HandlerContext,
    SidecarServices,
    SidecarState,
)
from quicken_helper.sidecar.framing import JsonObject, RpcError
from quicken_helper.sidecar.handlers_match import (
    MATCH_HANDLERS,
    handle_categories_list,
    handle_categories_pair,
    handle_categories_run,
    handle_categories_unpair,
    handle_transactions_list,
    handle_transactions_pair,
    handle_transactions_run,
    handle_transactions_unpair,
)

QIF_NAMES = ["Auto", "Food"]
EXCEL_NAMES = ["Food", "Travel"]


def bank_row(payee: str, amount: str, day: int) -> ITransaction:
    """Return a bank transaction on January ``day`` of 2024."""
    return QTransaction(date=date(2024, 1, day), amount=Decimal(amount), payee=payee)


def excel_row(payee: str, amount: str, day: int, txn_id: str) -> ExcelTransaction:
    """Return an Excel transaction on January ``day`` of 2024."""
    return ExcelTransaction(
        date=date(2024, 1, day), amount=Decimal(amount), payee=payee, txn_id=txn_id
    )


def loaded_state() -> SidecarState:
    """Return a state with two bank rows and two matching Excel rows loaded."""
    state = SidecarState()
    state.data.qif_path = Path("a.qif")
    state.data.qif_txns = [bank_row("Cafe", "-5", 2), bank_row("Shop", "-9", 3)]
    state.data.excel_path = Path("b.xlsx")
    state.data.excel_txns = [
        excel_row("Cafe", "-5", 2, "G1"),
        excel_row("Shop", "-9", 3, "G2"),
    ]
    return state


def name_services() -> SidecarServices:
    """Return services whose category extractors return the fixed name lists."""
    return SidecarServices(
        extract_qif_categories=lambda records: list(QIF_NAMES),
        extract_excel_categories=lambda path: list(EXCEL_NAMES),
    )


def matched_context(
    state: SidecarState | None = None,
) -> tuple[HandlerContext, RecordingWriter]:
    """Return a context whose state holds an unpaired match and category session."""
    context, sink = make_handler_context(name_services(), state=state or loaded_state())
    data = context.state.data
    context.state.match_session = MatchSession(data.qif_txns, data.excel_txns)
    context.state.category_session = CategoryMatchSession(QIF_NAMES, EXCEL_NAMES)
    return context, sink


def test_match_handler_table_names_eight_methods() -> None:
    """The module's table holds the eight ``match.*`` method names."""
    assert sorted(MATCH_HANDLERS) == [
        "match.categories.list",
        "match.categories.pair",
        "match.categories.run",
        "match.categories.unpair",
        "match.transactions.list",
        "match.transactions.pair",
        "match.transactions.run",
        "match.transactions.unpair",
    ]


def test_transactions_run_pairs_and_stores_session() -> None:
    """``match.transactions.run`` stores a new session and reports its counts."""
    # Arrange
    context, sink = make_handler_context(state=loaded_state())

    # Act
    handle_transactions_run(context, {"min_score": 40}).start()

    # Assert
    assert finished_of(sink) == [
        {
            "task_id": "task-1",
            "outcome": "succeeded",
            "result": {
                "pair_count": 2,
                "unmatched_bank_count": 0,
                "unmatched_excel_count": 0,
            },
        }
    ]
    session = context.state.match_session
    assert session is not None
    assert session.pairing_snapshot() == [
        {"bank_index": 0, "excel_index": 0},
        {"bank_index": 1, "excel_index": 1},
    ]


@pytest.mark.parametrize(
    ("handler", "params", "required"),
    [
        (handle_transactions_run, {}, "qif_loaded"),
        (handle_transactions_list, {}, "match_session"),
        (
            handle_transactions_pair,
            {"bank_index": 0, "excel_index": 0},
            "match_session",
        ),
        (handle_transactions_unpair, {"bank_index": 0}, "match_session"),
        (handle_categories_run, {}, "qif_loaded"),
        (handle_categories_list, {}, "category_session"),
        (
            handle_categories_pair,
            {"excel_index": 0, "qif_index": 0},
            "category_session",
        ),
        (handle_categories_unpair, {"excel_index": 0}, "category_session"),
    ],
    ids=lambda value: getattr(value, "__name__", None),
)
def test_missing_state_returns_32002(
    handler: Handler, params: JsonObject, required: str
) -> None:
    """Each ``match.*`` method without its load or session returns -32002 and starts no task."""
    # Arrange
    context, sink = make_handler_context(name_services())

    # Act
    with pytest.raises(RpcError) as caught:
        handler(context, params)

    # Assert
    assert caught.value.code == -32002
    assert caught.value.message == "invalid_state"
    assert caught.value.data == {"required": required}
    assert sink.messages == []


def test_transactions_list_returns_rows_and_pairs() -> None:
    """The listing serializes bank and Excel rows with paired indices and the pairs."""
    # Arrange
    context, _ = matched_context()
    session = context.state.match_session
    assert session is not None
    session.manual_match(0, 1)

    # Act
    listing = handle_transactions_list(context, {})

    # Assert
    assert [row["paired_index"] for row in listing["bank"]] == [1, None]
    assert [row["paired_index"] for row in listing["excel"]] == [None, 0]
    assert [row["txn_id"] for row in listing["excel"]] == ["G1", "G2"]
    assert listing["pairs"] == [{"bank_index": 0, "excel_index": 1}]
    assert all("nonmatch_reason" not in row for row in listing["bank"])


def test_list_include_reasons_adds_nonmatch_reason_to_unpaired_bank_rows() -> None:
    """With ``include_reasons`` only unpaired bank rows carry ``nonmatch_reason``."""
    # Arrange
    context, _ = matched_context()
    session = context.state.match_session
    assert session is not None
    session.manual_match(0, 0)

    # Act
    listing = handle_transactions_list(context, {"include_reasons": True})

    # Assert
    first, second = listing["bank"]
    assert "nonmatch_reason" not in first
    assert second["nonmatch_reason"] == session.nonmatch_reason(1)
    assert isinstance(second["nonmatch_reason"], str)


def test_pair_by_index_selects_row_among_equal_values() -> None:
    """Pairing index 1 pairs position 1 when two bank and two Excel rows are equal."""
    # Arrange
    state = loaded_state()
    state.data.qif_txns = [bank_row("Same", "-4", 5), bank_row("Same", "-4", 5)]
    state.data.excel_txns = [
        excel_row("Same", "-4", 5, "G1"),
        excel_row("Same", "-4", 5, "G2"),
    ]
    context, _ = matched_context(state)

    # Act
    result = handle_transactions_pair(context, {"bank_index": 1, "excel_index": 1})

    # Assert
    assert result == {"pairs": [{"bank_index": 1, "excel_index": 1}]}
    listing = handle_transactions_list(context, {})
    assert [row["paired_index"] for row in listing["bank"]] == [None, 1]
    assert [row["paired_index"] for row in listing["excel"]] == [None, 1]


@pytest.mark.parametrize(
    ("handler", "params", "param"),
    [
        (handle_transactions_pair, {"bank_index": 2, "excel_index": 0}, "bank_index"),
        (handle_transactions_unpair, {"excel_index": 7}, "excel_index"),
        (handle_categories_pair, {"excel_index": 0, "qif_index": 2}, "qif_index"),
        (handle_categories_unpair, {"excel_index": 2}, "excel_index"),
    ],
    ids=[
        "transactions.pair",
        "transactions.unpair",
        "categories.pair",
        "categories.unpair",
    ],
)
def test_out_of_range_index_returns_32602(
    handler: Handler, params: JsonObject, param: str
) -> None:
    """An index outside its list returns -32602 naming the param."""
    # Arrange
    context, _ = matched_context()

    # Act
    with pytest.raises(RpcError) as caught:
        handler(context, params)

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data == {"param": param, "reason": "out of range"}


def test_categories_pair_and_list() -> None:
    """Pairing categories by index maps the names at those positions."""
    # Arrange
    context, _ = matched_context()

    # Act
    result = handle_categories_pair(context, {"excel_index": 0, "qif_index": 1})
    listing = handle_categories_list(context, {})

    # Assert
    assert result == {"pairs": [{"excel_index": 0, "qif_index": 1}]}
    assert listing["pairs"] == result["pairs"]
    assert listing["excel"][0] == {"index": 0, "name": "Food", "paired_index": 1}
    session = context.state.category_session
    assert session is not None
    assert session.mapping == {"Food": "Food"}


def test_categories_pair_rejection_returns_32602(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A ``(False, message)`` controller result returns -32602 with the message."""
    # Arrange
    context, _ = matched_context()

    def reject(self: CategoryMatchSession, excel: str, qif: str) -> tuple[bool, str]:
        """Return the controller's rejection of an unknown QIF name."""
        return False, "QIF category not in list."

    monkeypatch.setattr(CategoryMatchSession, "manual_match", reject)

    # Act
    with pytest.raises(RpcError) as caught:
        handle_categories_pair(context, {"excel_index": 0, "qif_index": 0})

    # Assert
    assert caught.value.code == -32602
    assert caught.value.data == {"param": "", "reason": "QIF category not in list."}


@pytest.mark.parametrize(
    ("handler", "params", "side"),
    [
        (handle_transactions_unpair, {"bank_index": 1}, "transactions"),
        (handle_categories_unpair, {"excel_index": 1}, "categories"),
    ],
    ids=["transactions", "categories"],
)
def test_unpair_unpaired_row_returns_current_pairs(
    handler: Callable[[HandlerContext, JsonObject], JsonObject],
    params: JsonObject,
    side: str,
) -> None:
    """Unpairing a row with no pair changes nothing and returns the current pairs."""
    # Arrange
    context, _ = matched_context()
    handle_transactions_pair(context, {"bank_index": 0, "excel_index": 0})
    handle_categories_pair(context, {"excel_index": 0, "qif_index": 1})
    before = {
        "transactions": handle_transactions_list(context, {})["pairs"],
        "categories": handle_categories_list(context, {})["pairs"],
    }

    # Act
    result = handler(context, params)

    # Assert
    assert result == {"pairs": before[side]}
    assert result["pairs"] != []


def test_unpair_paired_rows_removes_the_pair() -> None:
    """Unpairing a paired row on either side removes its pair."""
    # Arrange
    context, _ = matched_context()
    handle_transactions_pair(context, {"bank_index": 0, "excel_index": 1})
    handle_categories_pair(context, {"excel_index": 0, "qif_index": 1})

    # Act
    transactions = handle_transactions_unpair(context, {"excel_index": 1})
    categories = handle_categories_unpair(context, {"excel_index": 0})

    # Assert
    assert transactions == {"pairs": []}
    assert categories == {"pairs": []}


def test_categories_run_builds_session_from_loaded_names() -> None:
    """``match.categories.run`` matches the extracted names and stores the session."""
    # Arrange
    records: list[object] = []
    paths: list[Path] = []

    def qif_names(found: list[dict[str, Any]]) -> list[str]:
        """Record the category records and return the QIF names."""
        records.extend(found)
        return list(QIF_NAMES)

    def excel_names(path: Path) -> list[str]:
        """Record the workbook path and return the Excel names."""
        paths.append(path)
        return list(EXCEL_NAMES)

    services = SidecarServices(
        extract_qif_categories=qif_names, extract_excel_categories=excel_names
    )
    context, sink = make_handler_context(services, state=loaded_state())

    # Act
    handle_categories_run(context, {"threshold": 0.9}).start()

    # Assert
    assert finished_of(sink)[0]["result"] == {
        "pair_count": 1,
        "unmatched_qif_count": 1,
        "unmatched_excel_count": 1,
    }
    assert records == [
        {"category": "", "splits": []},
        {"category": "", "splits": []},
    ]
    assert paths == [Path("b.xlsx")]
    session = context.state.category_session
    assert session is not None
    assert session.mapping == {"Food": "Food"}


class CancelOnSubmitExecutor(InlineExecutor):
    """Inline executor that cancels the task after registration, before it runs.

    Attributes:
        cancel: Called once inside ``submit`` before the operation runs.
    """

    def __init__(self) -> None:
        """Create the executor; ``cancel`` is attached once the context exists."""
        self.cancel: Callable[[], None] = lambda: None

    def submit[**P, T](
        self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs
    ) -> Future[T]:
        """Run ``cancel``, then run ``fn`` inline as ``InlineExecutor`` does."""
        self.cancel()
        return super().submit(fn, *args, **kwargs)


def test_categories_run_cancelled_before_auto_match() -> None:
    """A token set before the operation starts finishes ``cancelled`` with no extraction."""
    # Arrange
    executor = CancelOnSubmitExecutor()
    services = SidecarServices(
        extract_qif_categories=lambda records: pytest.fail("extracted after cancel"),
    )
    context, sink = make_handler_context(services, executor, loaded_state())
    executor.cancel = lambda: context.tasks.cancel("task-1").start()

    # Act
    handle_categories_run(context, {}).start()

    # Assert
    finished = finished_of(sink)
    assert [f["outcome"] for f in finished] == ["cancelled"]
    assert finished[0]["error"] == {"code": -32006, "message": "task_cancelled"}
    assert context.state.category_session is None


def test_categories_run_cancelled_after_auto_match(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cancel during ``auto_match`` finishes ``cancelled`` with -32006 and stores no session."""
    # Arrange
    context, sink = make_handler_context(name_services(), state=loaded_state())

    def cancelling_auto_match(self: CategoryMatchSession, threshold: float) -> None:
        """Cancel the running task, as a client ``task.cancel`` would."""
        context.tasks.cancel("task-1").start()

    monkeypatch.setattr(CategoryMatchSession, "auto_match", cancelling_auto_match)

    # Act
    handle_categories_run(context, {}).start()

    # Assert
    finished = finished_of(sink)
    assert [f["outcome"] for f in finished] == ["cancelled"]
    assert finished[0]["error"]["code"] == -32006
    assert context.state.category_session is None
