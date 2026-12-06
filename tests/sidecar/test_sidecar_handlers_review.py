"""Tests for ``quicken_helper.sidecar.handlers_review``.

The handlers are called directly with a ``HandlerContext`` over the in-memory
orders backend, the real review repository on the same in-memory database, a
fake categorization repository, the in-memory category services, and a
settings holder (``review_harness.make_review_rig``). Tasks run inline. Every
value is synthetic (payee ``Example Store``, amount ``-42.10``).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterator
from dataclasses import replace
from typing import Any

import pytest
from categories_fakes import storage_unavailable_error
from orders_harness import FIXED_TIME, MemoryBackend
from review_harness import (
    GADGET,
    ORDER_1,
    ORDER_2,
    ORDER_3,
    WIDGET,
    ReviewRig,
    example_order,
    make_review_rig,
)

from quicken_helper.categories.working_copy import DefinitionIOError
from quicken_helper.categorization.matched_items import item_ref
from quicken_helper.settings.store import SettingsIOError
from quicken_helper.settings.validation import FieldError, SettingsValidationError
from quicken_helper.sidecar.context import HandlerContext
from quicken_helper.sidecar.framing import RpcError
from quicken_helper.splits.repository import BuildWrite, SplitReviewRepository
from quicken_helper.storage import catalog
from quicken_helper.storage.database import create_memory_database
from quicken_helper.storage.migrations import MigrationRegistry
from tests.orders.strategies import RETAILER

DECIMAL_TEXT = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
TWO_ITEMS = ((WIDGET, "30.00"), (GADGET, "12.10"))
WIDGET_REF = item_ref(RETAILER, ORDER_1, 0)


@pytest.fixture
def rigs() -> Iterator[Callable[..., ReviewRig]]:
    """Yield a rig builder and dispose the database of every rig it built."""
    built: list[ReviewRig] = []

    def build(*amounts: str, **options: Any) -> ReviewRig:
        """Build one rig and remember it for disposal."""
        rig = make_review_rig(*amounts, **options)
        built.append(rig)
        return rig

    yield build
    # Dispose every in-memory engine the test opened.
    for rig in built:
        rig.close()


def rpc_error(rig: ReviewRig, method: str, params: dict[str, Any]) -> RpcError:
    """Return the ``RpcError`` that the handler of ``method`` raises."""
    with pytest.raises(RpcError) as caught:
        rig.call(method, params)
    return caught.value


def built_rig(
    rigs: Callable[..., ReviewRig], *categories: str | None
) -> tuple[ReviewRig, str]:
    """Return a rig with one two-item order matched to ``-42.10`` and built."""
    rig = rigs()
    chosen = categories or (rig.category, rig.other_category)
    key = rig.add(example_order(ORDER_1, TWO_ITEMS), 0, *chosen)
    assert rig.build()["outcome"] == "succeeded"
    return rig, key


@pytest.mark.parametrize(
    ("method", "params"),
    [
        ("review.rows.list", {"extra": 1}),
        ("review.rows.approve", {}),
        ("review.rows.approve_unflagged", {"x": 1}),
        ("review.items.set_category", {"transaction_key": "k"}),
        ("review.splits.set_tag", {"transaction_key": "k", "position": "0", "tag": ""}),
        ("review.settings.set_split_mode", {}),
        ("review.splits.build", {"transaction_keys": "k"}),
    ],
)
def test_malformed_params_rejected(
    rigs: Callable[..., ReviewRig], method: str, params: dict[str, Any]
) -> None:
    """A missing, extra, or wrongly typed param is -32602 for every method."""
    # Arrange
    rig = rigs()

    # Act
    error = rpc_error(rig, method, params)

    # Assert
    assert error.code == -32602


@pytest.mark.parametrize("tag", ["a/b", "a:b", "a\x07b"])
def test_forbidden_tag_character_rejected(
    rigs: Callable[..., ReviewRig], tag: str
) -> None:
    """A tag holding ``/``, ``:``, or a control character is -32602 (SB20)."""
    # Arrange
    rig, key = built_rig(rigs)

    # Act
    error = rpc_error(
        rig,
        "review.splits.set_tag",
        {"transaction_key": key, "position": 0, "tag": tag},
    )

    # Assert
    assert error.code == -32602
    assert error.data == {"param": "tag", "reason": "invalid_tag"}


def test_unknown_split_mode_rejected(rigs: Callable[..., ReviewRig]) -> None:
    """A split mode outside the settings literal is -32602 and writes nothing."""
    # Arrange
    rig = rigs()

    # Act
    error = rpc_error(rig, "review.settings.set_split_mode", {"split_mode": "category"})

    # Assert
    assert error.code == -32602
    assert rig.settings[0].splits.mode == "per_category_tag"


@pytest.mark.parametrize(
    ("category", "reason"),
    [("", "empty_category"), ("No Such Category", "unknown_category")],
)
def test_empty_or_unknown_category_rejected(
    rigs: Callable[..., ReviewRig], category: str, reason: str
) -> None:
    """An empty or undefined category is -32602 and records no correction."""
    # Arrange
    rig, key = built_rig(rigs)
    params = {"transaction_key": key, "item_key": WIDGET_REF, "category": category}

    # Act
    error = rpc_error(rig, "review.items.set_category", params)

    # Assert
    assert error.code == -32602
    assert error.data == {"param": "category", "reason": reason}
    assert rig.categorization.repository.recorded == []


def test_unknown_key_item_and_position_rejected(rigs: Callable[..., ReviewRig]) -> None:
    """An unknown transaction key, item key, or split position is -32002."""
    # Arrange
    rig, key = built_rig(rigs)

    # Act
    errors = [
        rpc_error(rig, "review.rows.approve", {"transaction_key": "txn-9999"}),
        rpc_error(
            rig,
            "review.items.set_category",
            {
                "transaction_key": key,
                "item_key": "unknown:item:9",
                "category": rig.category,
            },
        ),
        rpc_error(
            rig,
            "review.splits.set_tag",
            {"transaction_key": key, "position": 9, "tag": "x"},
        ),
    ]

    # Assert
    assert [error.code for error in errors] == [-32002, -32002, -32002]


def test_approve_flagged_row_without_splits_rejected(
    rigs: Callable[..., ReviewRig],
) -> None:
    """Approving a flagged row without splits is -32002 and creates no splits."""
    # Arrange
    rig, key = built_rig(rigs, None, None)

    # Act
    error = rpc_error(rig, "review.rows.approve", {"transaction_key": key})
    listed = rig.call("review.rows.list")

    # Assert
    assert error.code == -32002
    assert listed["rows"][0]["review_state"] == "flagged"
    assert listed["rows"][0]["splits"] == []
    assert "missing_category" in listed["rows"][0]["flag_reasons"]


def test_approve_and_approve_unflagged_return_rows_and_count(
    rigs: Callable[..., ReviewRig],
) -> None:
    """Approve returns the approved row; approve-all then finds nothing pending."""
    # Arrange
    rig, key = built_rig(rigs)

    # Act
    approved = rig.call("review.rows.approve", {"transaction_key": key})
    count = rig.call("review.rows.approve_unflagged")

    # Assert
    assert approved["row"]["review_state"] == "approved"
    assert count == {"approved_count": 0}


def test_approve_unflagged_counts_pending_rows(rigs: Callable[..., ReviewRig]) -> None:
    """Approve-all-unflagged approves the one pending row and returns 1."""
    # Arrange
    rig, _ = built_rig(rigs)

    # Act
    count = rig.call("review.rows.approve_unflagged")

    # Assert
    assert count == {"approved_count": 1}


def test_set_category_records_correction_then_rebuilds(
    rigs: Callable[..., ReviewRig],
) -> None:
    """A category edit records a four-argument correction and an approved row returns to pending."""
    # Arrange
    rig, key = built_rig(rigs)
    rig.call("review.rows.approve", {"transaction_key": key})

    # Act
    result = rig.call(
        "review.items.set_category",
        {
            "transaction_key": key,
            "item_key": WIDGET_REF,
            "category": rig.other_category,
        },
    )

    # Assert
    assert rig.categorization.repository.recorded == [
        (WIDGET_REF, WIDGET, RETAILER, rig.other_category)
    ]
    assert result["row"]["review_state"] == "pending"
    assert [split["category"] for split in result["row"]["splits"]] == [
        rig.other_category
    ]


def test_set_tag_returns_rebuilt_row_with_tag(rigs: Callable[..., ReviewRig]) -> None:
    """A tag edit sets the tag on the split's items and returns the rebuilt row."""
    # Arrange
    rig, key = built_rig(rigs)

    # Act
    result = rig.call(
        "review.splits.set_tag",
        {"transaction_key": key, "position": 0, "tag": " Gift "},
    )

    # Assert
    tags = {split["tag"] for split in result["row"]["splits"]}
    assert "Gift" in tags


def test_build_without_loaded_qif_rejected_with_qif_loaded(
    rigs: Callable[..., ReviewRig],
) -> None:
    """Building without a loaded QIF is -32002 ``qif_loaded`` and starts no task."""
    # Arrange
    rig = rigs(qif_loaded=False)

    # Act
    error = rpc_error(rig, "review.splits.build", {})

    # Assert
    assert error.code == -32002
    assert error.data == {"required": "qif_loaded"}
    assert rig.sink.messages == []


def test_rows_list_works_without_loaded_qif(rigs: Callable[..., ReviewRig]) -> None:
    """Rows built earlier are listed after the QIF is unloaded."""
    # Arrange
    rig, key = built_rig(rigs)
    rig.context.state.data.qif_path = None

    # Act
    listed = rig.call("review.rows.list")

    # Assert
    assert [row["transaction_key"] for row in listed["rows"]] == [key]
    assert listed["rows"][0]["payee"] == "Example Store"


def test_storage_unavailable_maps_to_required_storage(
    rigs: Callable[..., ReviewRig],
) -> None:
    """A storage outage of the review repository is -32002 ``required`` ``storage``."""

    # Arrange
    def unavailable(memory: MemoryBackend) -> SplitReviewRepository:
        """Raise the outage that a storage selector raises."""
        raise storage_unavailable_error()

    rig = rigs(repository=unavailable)

    # Act
    error = rpc_error(rig, "review.rows.list", {})

    # Assert
    assert error.code == -32002
    assert error.data == {"required": "storage"}


def test_database_failure_maps_to_io_error(rigs: Callable[..., ReviewRig]) -> None:
    """A ready database without the review tables fails with -32003."""
    # Arrange
    registry = MigrationRegistry()
    catalog.register(registry)
    database = create_memory_database(registry, clock=lambda: FIXED_TIME)

    def bare(memory: MemoryBackend) -> SplitReviewRepository:
        """Return a repository over the database that lacks the review tables."""
        return SplitReviewRepository(database, clock=lambda: FIXED_TIME)

    rig = rigs(repository=bare)

    # Act
    error = rpc_error(rig, "review.rows.list", {})
    database.engine.dispose()

    # Assert
    assert error.code == -32003
    assert error.data == {"reason": "ReviewStorageError"}


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (SettingsIOError("read failed: denied"), "read failed: denied"),
        (DefinitionIOError("unreadable"), "DefinitionIOError"),
        (PermissionError("denied"), "PermissionError"),
    ],
)
def test_file_failures_map_to_io_error(
    rigs: Callable[..., ReviewRig], failure: Exception, reason: str
) -> None:
    """A settings or definition file failure is -32003 with a path-free reason."""
    # Arrange
    rig = rigs()

    def failing() -> Any:
        """Raise the file failure."""
        raise failure

    services = replace(rig.context.services, read_settings=failing)
    rig.context = HandlerContext(rig.context.state, services, rig.context.tasks)

    # Act
    error = rpc_error(rig, "review.rows.list", {})

    # Assert
    assert error.code == -32003
    assert error.data == {"reason": reason}


def test_split_mode_defaults_to_per_category_tag(
    rigs: Callable[..., ReviewRig],
) -> None:
    """``review.rows.list`` over default settings reports ``per_category_tag``."""
    # Arrange
    rig = rigs()

    # Act
    listed = rig.call("review.rows.list")

    # Assert
    assert listed == {"split_mode": "per_category_tag", "rows": []}


def test_set_split_mode_writes_settings_change(rigs: Callable[..., ReviewRig]) -> None:
    """Setting the split mode writes ``splits.mode`` and returns it."""
    # Arrange
    rig = rigs()

    # Act
    result = rig.call("review.settings.set_split_mode", {"split_mode": "per_item"})

    # Assert
    assert result == {"split_mode": "per_item"}
    assert rig.settings[0].splits.mode == "per_item"
    assert rig.call("review.rows.list")["split_mode"] == "per_item"


@pytest.mark.parametrize(
    ("failure", "code", "data"),
    [
        (
            SettingsValidationError((FieldError("splits.mode", "invalid value"),)),
            -32602,
            {"param": "changes.splits.mode", "reason": "invalid value"},
        ),
        (
            SettingsIOError("write failed: denied"),
            -32003,
            {"reason": "write failed: denied"},
        ),
    ],
)
def test_set_split_mode_maps_settings_failures(
    rigs: Callable[..., ReviewRig], failure: Exception, code: int, data: dict[str, str]
) -> None:
    """A rejected change is -32602 and a failed settings write is -32003."""
    # Arrange
    rig = rigs()

    def failing(changes: object) -> Any:
        """Raise the settings failure."""
        raise failure

    services = replace(rig.context.services, update_settings=failing)
    rig.context = HandlerContext(rig.context.state, services, rig.context.tasks)

    # Act
    error = rpc_error(rig, "review.settings.set_split_mode", {"split_mode": "per_item"})

    # Assert
    assert error.code == code
    assert error.data == data


def test_cancelled_build_keeps_earlier_transactions_committed(
    rigs: Callable[..., ReviewRig],
) -> None:
    """A cancel after the first stored build leaves that build committed and stops the rest."""
    # Arrange
    holder: list[ReviewRig] = []

    class CancellingRepository(SplitReviewRepository):
        """Requests cancellation of the running task after each stored build."""

        def save_build(self, write: BuildWrite) -> bool:
            """Store the build, then cancel the running task."""
            written = super().save_build(write)
            holder[0].context.tasks.cancel("task-1").start()
            return written

    def cancelling(memory: MemoryBackend) -> SplitReviewRepository:
        """Return the cancelling repository over the rig database."""
        return CancellingRepository(memory.database, clock=lambda: FIXED_TIME)

    rig = rigs("-42.10", "-12.10", repository=cancelling)
    holder.append(rig)
    first = rig.add(example_order(ORDER_1), 0, rig.category)
    second = rig.add(example_order(ORDER_2, ((GADGET, "12.10"),)), 1, rig.category)

    # Act
    finished = rig.build()
    keys = [row["transaction_key"] for row in rig.call("review.rows.list")["rows"]]

    # Assert
    assert finished["outcome"] == "cancelled"
    assert len(keys) == 1
    assert keys[0] in {first, second}


def test_build_reports_progress_start_and_advance(
    rigs: Callable[..., ReviewRig],
) -> None:
    """Two built transactions report the fractions 0.0, 0.5, and 1.0 in order."""
    # Arrange
    rig = rigs("-42.10", "-12.10")
    rig.add(example_order(ORDER_1), 0, rig.category)
    rig.add(example_order(ORDER_2, ((GADGET, "12.10"),)), 1, rig.category)

    # Act
    rig.build()

    # Assert
    fractions = [
        message["params"]["fraction"]
        for message in rig.sink.messages
        if message.get("method") == "task.progress"
    ]
    assert fractions == [0.0, 0.5, 1.0]


def test_build_finished_counts_built_unchanged_flagged(
    rigs: Callable[..., ReviewRig],
) -> None:
    """One new, one unchanged, and one flagged transaction count 1, 1, and 1."""
    # Arrange
    rig = rigs("-42.10", "-12.10", "-7.00")
    unchanged = rig.add(example_order(ORDER_1), 0, rig.category)
    assert rig.build({"transaction_keys": [unchanged]})["result"]["built"] == 1
    rig.add(example_order(ORDER_2, ((GADGET, "12.10"),)), 1, rig.category)
    rig.add(example_order(ORDER_3, ((WIDGET, "7.00"),)), 2, None)

    # Act
    finished = rig.build()

    # Assert
    assert finished["result"] == {"built": 1, "unchanged": 1, "flagged": 1}


def test_serialized_amounts_are_decimal_text(rigs: Callable[..., ReviewRig]) -> None:
    """Every row, split, and item amount matches the protocol decimal pattern."""
    # Arrange
    rig, _ = built_rig(rigs)

    # Act
    row = rig.call("review.rows.list")["rows"][0]

    # Assert
    amounts = [row["amount"]]
    amounts += [split["amount"] for split in row["splits"]]
    amounts += [item["amount"] for item in row["items"]]
    assert amounts and all(DECIMAL_TEXT.match(amount) for amount in amounts)
    assert row["amount"] == "-42.10"


def test_build_with_transaction_keys_builds_only_listed_transactions(
    rigs: Callable[..., ReviewRig],
) -> None:
    """Only the listed matched transaction is built."""
    # Arrange
    rig = rigs("-42.10", "-12.10")
    first = rig.add(example_order(ORDER_1), 0, rig.category)
    rig.add(example_order(ORDER_2, ((GADGET, "12.10"),)), 1, rig.category)

    # Act
    finished = rig.build({"transaction_keys": [first]})

    # Assert
    assert finished["result"] == {"built": 1, "unchanged": 0, "flagged": 0}
    listed = rig.call("review.rows.list")["rows"]
    assert [row["transaction_key"] for row in listed] == [first]


def test_build_without_transaction_keys_builds_every_matched_transaction(
    rigs: Callable[..., ReviewRig],
) -> None:
    """Without ``transaction_keys`` every matched transaction of the loaded QIF is built."""
    # Arrange
    rig = rigs("-42.10", "-12.10")
    first = rig.add(example_order(ORDER_1), 0, rig.category)
    second = rig.add(example_order(ORDER_2, ((GADGET, "12.10"),)), 1, rig.category)

    # Act
    finished = rig.build()

    # Assert
    assert finished["result"] == {"built": 2, "unchanged": 0, "flagged": 0}
    listed = {row["transaction_key"] for row in rig.call("review.rows.list")["rows"]}
    assert listed == {first, second}


def test_build_with_unknown_transaction_key_rejected_before_task(
    rigs: Callable[..., ReviewRig],
) -> None:
    """A listed key that is not a matched loaded transaction is -32002 before any task."""
    # Arrange
    rig = rigs("-42.10", "-12.10")
    first = rig.add(example_order(ORDER_1), 0, rig.category)

    # Act
    error = rpc_error(
        rig, "review.splits.build", {"transaction_keys": [first, "txn-0002"]}
    )

    # Assert
    assert error.code == -32002
    assert rig.sink.messages == []


def test_build_logs_flag_reasons_with_transaction_key_only(
    rigs: Callable[..., ReviewRig], caplog: pytest.LogCaptureFixture
) -> None:
    """The flag log record holds the key and the code, never the payee, item, or amount."""
    # Arrange
    rig = rigs()
    key = rig.add(example_order(ORDER_1), 0, None)
    caplog.set_level(logging.INFO)

    # Act
    rig.build()

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    assert any(key in text and "missing_category" in text for text in messages)
    assert not any(
        token in text
        for text in messages
        for token in ("Example Store", WIDGET, "42.10")
    )
