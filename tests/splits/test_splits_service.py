"""Tests for ``quicken_helper.splits.service`` with fake upstream sources.

The review repository is real and runs on a fresh in-memory SQLite database
per test; the orders, matches, results, corrections, category list, and the
record-correction call are in-memory fakes. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from quicken_helper.categorization.records import ItemResult
from quicken_helper.orders.match_repository import MatchRow
from quicken_helper.splits.errors import ReviewStateError, ReviewValidationError
from quicken_helper.splits.flags import FlagReason, SplitMode
from quicken_helper.splits.repository import SplitReviewRepository
from quicken_helper.splits.service import ReviewService
from quicken_helper.splits.upstream import TransactionDetails
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from tests.splits.review_fakes import FakeReviewSources, SteppingClock
from tests.splits.upstream_factories import (
    match,
    ref,
    refund_key,
    result,
    source,
    two_item_order,
)

_DETAILS = TransactionDetails.from_source(source())


def _service(
    *,
    results: Sequence[ItemResult] | None = None,
    matches: Sequence[MatchRow] | None = None,
    returned: bool = False,
) -> tuple[ReviewService, FakeReviewSources]:
    """Return a service over the synthetic two-item order and its fakes."""
    fakes = FakeReviewSources(
        orders=[two_item_order(returned=returned)],
        matches=matches if matches is not None else [match("-42.10")],
        results=(
            results
            if results is not None
            else [result(ref(0), "Groceries"), result(ref(1), "Household")]
        ),
    )
    database = create_memory_database(
        build_registry(), clock=lambda: datetime(2026, 1, 1, tzinfo=UTC)
    )
    repository = SplitReviewRepository(database, clock=SteppingClock())
    return ReviewService(repository, fakes.as_sources()), fakes


_SAME_CATEGORY = [result(ref(0), "Groceries"), result(ref(1), "Groceries")]
_LOW_CONFIDENCE = [
    result(ref(0), "Groceries", flag="low_confidence"),
    result(ref(1), "Household"),
]
_MISSING = [result(ref(0), "Groceries")]


def test_build_new_unflagged_input_is_pending() -> None:
    """A new build without flags is stored ``pending`` and reported ``built``."""
    # Arrange
    service, _ = _service()

    # Act
    outcome = service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    row = service.row("txn-0001")

    # Assert
    assert outcome == "built"
    assert row.record.review_state == "pending"
    assert [split.amount for split in row.record.splits] == [
        Decimal("-30.00"),
        Decimal("-12.10"),
    ]
    assert [item.item_key for item in row.items] == [ref(0), ref(1)]
    assert row.items[0].amount == Decimal("-30.00")


def test_build_new_flagged_input_is_flagged_and_logs_key_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A new build with a flag is ``flagged``; the log holds key and code only."""
    # Arrange
    service, _ = _service(results=_LOW_CONFIDENCE)
    caplog.set_level("INFO", logger="quicken_helper.splits.service")

    # Act
    outcome = service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    row = service.row("txn-0001")

    # Assert
    assert outcome == "flagged"
    assert row.record.review_state == "flagged"
    assert row.items[0].flags == (FlagReason.ITEM_LOW_CONFIDENCE.value,)
    messages = [record.getMessage() for record in caplog.records]
    assert any(
        "txn-0001" in text and "item_low_confidence" in text for text in messages
    )
    assert not any("Example" in text or "42.10" in text for text in messages)


def test_build_unchanged_fingerprint_keeps_state() -> None:
    """A rebuild with an unchanged fingerprint reports ``unchanged`` and stays approved."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    service.approve("txn-0001")

    # Act
    outcome = service.build_transaction("txn-0001", mode=SplitMode.PER_CATEGORY_TAG)

    # Assert
    assert outcome == "unchanged"
    assert service.row("txn-0001").record.review_state == "approved"


def test_approve_pending_becomes_approved() -> None:
    """Approving a pending row makes it approved."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    row = service.approve("txn-0001")

    # Assert
    assert row.record.review_state == "approved"
    assert row.record.approved_at is not None


def test_approve_flagged_with_splits_keeps_reasons() -> None:
    """Approving a flagged row with splits approves it and keeps its reasons."""
    # Arrange
    service, _ = _service(results=_LOW_CONFIDENCE)
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    row = service.approve("txn-0001")

    # Assert
    assert row.record.review_state == "approved"
    assert row.record.flag_reasons == (FlagReason.ITEM_LOW_CONFIDENCE.value,)


def test_approve_flagged_without_splits_rejected() -> None:
    """Approving a flagged row without splits is rejected and creates no split."""
    # Arrange
    service, _ = _service(results=_MISSING)
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act / Assert
    with pytest.raises(ReviewStateError):
        service.approve("txn-0001")
    row = service.row("txn-0001")
    assert row.record.review_state == "flagged"
    assert row.record.splits == ()
    assert row.record.flag_reasons == (FlagReason.MISSING_CATEGORY.value,)


def test_approve_approved_row_returns_it_unchanged() -> None:
    """Approving an approved row changes nothing and returns the row."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    first = service.approve("txn-0001")

    # Act
    second = service.approve("txn-0001")

    # Assert
    assert second == first


def test_approve_unflagged_approves_only_pending() -> None:
    """Approve-all-unflagged approves pending rows and leaves flagged ones."""
    # Arrange
    service, _ = _service(results=_MISSING)
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    count = service.approve_unflagged()

    # Assert
    assert count == 0
    assert service.row("txn-0001").record.review_state == "flagged"


def test_approved_row_returns_to_pending_after_category_edit() -> None:
    """A category edit rebuilds an approved row, which becomes pending."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    service.approve("txn-0001")

    # Act
    row = service.set_category(
        "txn-0001", ref(1), "Garden", mode=SplitMode.PER_CATEGORY_TAG
    )

    # Assert
    assert row.record.review_state == "pending"
    assert row.record.approved_at is None


def test_approved_row_returns_to_pending_after_tag_edit() -> None:
    """A tag edit rebuilds an approved row, which becomes pending."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    service.approve("txn-0001")

    # Act
    row = service.set_tag("txn-0001", 0, "Trip", mode=SplitMode.PER_CATEGORY_TAG)

    # Assert
    assert row.record.review_state == "pending"


def test_set_category_calls_record_correction_with_four_arguments_then_rebuilds() -> (
    None
):
    """A category edit records (item, description, merchant, category), then rebuilds."""
    # Arrange
    service, fakes = _service(results=_LOW_CONFIDENCE)
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    row = service.set_category(
        "txn-0001", ref(0), "Garden", mode=SplitMode.PER_CATEGORY_TAG
    )

    # Assert
    assert fakes.recorded == [(ref(0), "Example Widget", "example", "Garden")]
    assert [split.category for split in row.record.splits] == ["Garden", "Household"]
    assert row.record.review_state == "pending"
    assert row.items[0].flags == ()


def test_set_category_rejects_unknown_category() -> None:
    """A category outside the category list is rejected with ``unknown_category``."""
    # Arrange
    service, fakes = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act / Assert
    with pytest.raises(ReviewValidationError) as caught:
        service.set_category("txn-0001", ref(0), "Unknown", mode=SplitMode.PER_ITEM)
    assert caught.value.reason == "unknown_category"
    assert fakes.recorded == []


@pytest.mark.parametrize("category", ["", "   "])
def test_set_category_rejects_empty_category(category: str) -> None:
    """An empty category is rejected with ``empty_category``."""
    # Arrange
    service, _ = _service()

    # Act / Assert
    with pytest.raises(ReviewValidationError) as caught:
        service.set_category("txn-0001", ref(0), category, mode=SplitMode.PER_ITEM)
    assert caught.value.reason == "empty_category"


def test_set_category_rejects_refund_item() -> None:
    """The returned item of a refund transaction cannot be corrected."""
    # Arrange
    service, fakes = _service(
        results=[result(refund_key(0), "Household")],
        matches=[match("12.10", key="txn-0002", kind="refund", position=0)],
        returned=True,
    )
    service.build_transaction(
        "txn-0002", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act / Assert
    with pytest.raises(ReviewValidationError) as caught:
        service.set_category(
            "txn-0002", refund_key(0), "Garden", mode=SplitMode.PER_CATEGORY_TAG
        )
    assert caught.value.reason == "refund_item"
    with pytest.raises(ReviewStateError):
        service.set_category(
            "txn-0002", ref(0), "Garden", mode=SplitMode.PER_CATEGORY_TAG
        )
    assert fakes.recorded == []
    assert [item.item_key for item in service.row("txn-0002").items] == [refund_key(0)]


def test_set_category_rejects_unknown_item_key() -> None:
    """An item key outside the transaction is an unknown-key state error."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act / Assert
    with pytest.raises(ReviewStateError):
        service.set_category("txn-0001", ref(9), "Garden", mode=SplitMode.PER_ITEM)


def test_set_tag_applies_to_group_items() -> None:
    """In ``per_category_tag`` mode a split tag edit tags every item of the group."""
    # Arrange
    service, _ = _service(results=_SAME_CATEGORY)
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    row = service.set_tag("txn-0001", 0, "Trip", mode=SplitMode.PER_CATEGORY_TAG)

    # Assert
    assert [(split.category, split.tag) for split in row.record.splits] == [
        ("Groceries", "Trip")
    ]
    assert row.record.splits[0].item_keys == (ref(0), ref(1))


def test_set_tag_per_item_mode_applies_to_item() -> None:
    """In ``per_item`` mode a split tag edit tags only that split's item."""
    # Arrange
    service, _ = _service(results=_SAME_CATEGORY)
    service.build_transaction("txn-0001", mode=SplitMode.PER_ITEM, details=_DETAILS)

    # Act
    row = service.set_tag("txn-0001", 1, "Trip", mode=SplitMode.PER_ITEM)

    # Assert
    assert [(split.item_keys, split.tag) for split in row.record.splits] == [
        ((ref(0),), ""),
        ((ref(1),), "Trip"),
    ]


def test_set_tag_creates_no_learned_rule() -> None:
    """A tag edit never calls the record-correction API."""
    # Arrange
    service, fakes = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    service.set_tag("txn-0001", 0, "Trip", mode=SplitMode.PER_CATEGORY_TAG)

    # Assert
    assert fakes.recorded == []
    assert fakes.correction_map == {}


@pytest.mark.parametrize("tag", ["Trip/2026", "Trip:2026", "Trip\x07"])
def test_tag_with_forbidden_character_rejected(tag: str) -> None:
    """A tag with ``/``, ``:``, or a control character is rejected."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act / Assert
    with pytest.raises(ReviewValidationError) as caught:
        service.set_tag("txn-0001", 0, tag, mode=SplitMode.PER_CATEGORY_TAG)
    assert caught.value.reason == "invalid_tag"


def test_set_tag_strips_surrounding_whitespace() -> None:
    """A tag is stored without its surrounding whitespace."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act
    row = service.set_tag("txn-0001", 0, "  Trip  ", mode=SplitMode.PER_CATEGORY_TAG)

    # Assert
    assert row.record.splits[0].tag == "Trip"


@pytest.mark.parametrize("tag", ["", "   "])
def test_set_tag_empty_clears_override(tag: str) -> None:
    """An empty tag clears the override, so the split tag falls back to none."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )
    service.set_tag("txn-0001", 0, "Trip", mode=SplitMode.PER_CATEGORY_TAG)

    # Act
    row = service.set_tag("txn-0001", 0, tag, mode=SplitMode.PER_CATEGORY_TAG)

    # Assert
    assert [split.tag for split in row.record.splits] == ["", ""]


def test_set_tag_rejects_unknown_position() -> None:
    """A split position the build does not hold is an unknown-position error."""
    # Arrange
    service, _ = _service()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
    )

    # Act / Assert
    with pytest.raises(ReviewStateError):
        service.set_tag("txn-0001", 7, "Trip", mode=SplitMode.PER_CATEGORY_TAG)


def test_unknown_transaction_key_rejected() -> None:
    """Every operation on an unknown transaction key is a state error."""
    # Arrange
    service, _ = _service()

    # Act / Assert
    with pytest.raises(ReviewStateError):
        service.approve("txn-9999")
    with pytest.raises(ReviewStateError):
        service.build_transaction("txn-9999", mode=SplitMode.PER_ITEM, details=_DETAILS)
    with pytest.raises(ReviewStateError):
        service.build_transaction("txn-0001", mode=SplitMode.PER_ITEM)


def test_list_rows_tolerates_a_removed_match_and_order() -> None:
    """A stored build whose match or order is gone lists without items."""
    # Arrange
    service, fakes = _service()
    inputs = service.load_inputs()
    service.build_transaction(
        "txn-0001", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS, inputs=inputs
    )
    fakes.order_list.clear()

    # Act
    rows = service.list_rows()

    # Assert
    assert inputs.transaction_keys == ("txn-0001",)
    assert [row.record.transaction_key for row in rows] == ["txn-0001"]
    assert rows[0].items == ()
    fakes.match_list.clear()
    assert service.list_rows()[0].items == ()


def test_unknown_refund_target_is_a_state_error() -> None:
    """A refund match whose refund the order no longer holds is a state error."""
    # Arrange
    service, _ = _service(
        matches=[match("12.10", key="txn-0002", kind="refund", position=4)],
        returned=True,
    )

    # Act / Assert
    with pytest.raises(ReviewStateError):
        service.build_transaction(
            "txn-0002", mode=SplitMode.PER_CATEGORY_TAG, details=_DETAILS
        )
