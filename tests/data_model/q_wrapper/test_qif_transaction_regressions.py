"""Regression tests for ``QTransaction`` emission and validation defects (issue #34).

The tests cover F1 (a transaction built without ``splits`` emits its category line
and no split block, and default instances do not share one ``splits`` list),
N1 (the ``C`` line carries the cleared-status value ``*`` or ``R``), and N2 (a
transaction with a blank category is valid when its splits exist).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.data_model.interfaces import EnumClearedStatus, ISplit
from quicken_helper.data_model.q_wrapper.q_split import QSplit
from quicken_helper.data_model.q_wrapper.q_transaction import QTransaction

SPLIT_LINE_PREFIXES = ("S", "E", "$")


def test_emit_qif_without_splits_writes_category_line() -> None:
    """A transaction without a ``splits`` argument emits ``LFood`` and no split lines."""
    # Arrange
    txn = QTransaction(date=date(2025, 1, 2), amount=Decimal("-1"), category="Food")
    tagged = QTransaction(
        date=date(2025, 1, 2), amount=Decimal("-1"), category="Food", tag="Trip"
    )

    # Act
    lines = txn.emit_qif().split("\n")
    category_line = txn.emit_category()
    tagged_line = tagged.emit_category()

    # Assert
    assert "LFood" in lines
    assert "L--Split--" not in lines
    # Collect any emitted line that belongs to a split block.
    split_lines = [line for line in lines if line.startswith(SPLIT_LINE_PREFIXES)]
    assert split_lines == []
    assert category_line == "LFood"
    assert tagged_line == "LFood/Trip"


def test_default_instances_do_not_share_splits() -> None:
    """Two default transactions hold distinct, empty ``splits`` lists (identity only)."""
    # Arrange
    first = QTransaction()
    second = QTransaction()

    # Act
    shared = first.splits is second.splits

    # Assert
    assert shared is False
    assert first.splits == []


@pytest.mark.parametrize(
    ("cleared", "expected_line"),
    [
        (EnumClearedStatus.CLEARED, "C*"),
        (EnumClearedStatus.RECONCILED, "CR"),
        (EnumClearedStatus.NOT_CLEARED, None),
        (EnumClearedStatus.UNKNOWN, None),
    ],
)
def test_emit_qif_writes_cleared_status_value(
    cleared: EnumClearedStatus, expected_line: str | None
) -> None:
    """The ``C`` line carries the status value; not-cleared and unknown write no ``C`` line."""
    # Arrange
    txn = QTransaction(
        date=date(2025, 1, 2), amount=Decimal("-1"), category="Food", cleared=cleared
    )

    # Act
    lines = txn.emit_qif().split("\n")

    # Assert
    # Collect the cleared-status lines and any line that leaks the enum repr.
    cleared_lines = [line for line in lines if line.startswith("C")]
    enum_lines = [line for line in lines if "EnumClearedStatus" in line]
    expected = [] if expected_line is None else [expected_line]
    assert cleared_lines == expected
    assert enum_lines == []


@pytest.mark.parametrize(
    ("txn_date", "amount", "with_split", "expected"),
    [
        (date(2025, 1, 2), Decimal("-5"), True, True),
        (date(2025, 1, 2), Decimal("-5"), False, True),
        (date(1900, 1, 1), Decimal("-5"), True, False),
        (date(2025, 1, 2), Decimal("0"), True, True),
    ],
    ids=[
        "blank-category-with-split",
        "blank-category-without-splits",
        "missing-date",
        "zero-amount",
    ],
)
def test_is_valid_accepts_blank_category_with_splits(
    txn_date: date, amount: Decimal, with_split: bool, expected: bool
) -> None:
    """Only the date decides validity: a blank category or zero amount is valid, the sentinel date is not."""
    # Arrange
    splits: list[ISplit] = [QSplit("Food", amount)] if with_split else []
    txn = QTransaction(date=txn_date, amount=amount, category="", splits=splits)

    # Act
    result = txn.is_valid()

    # Assert
    assert result is expected


def test_to_dict_accepts_uncategorized_zero_amount() -> None:
    """``to_dict`` of a dated transaction with no category and a zero amount does not raise."""
    # Arrange
    txn = QTransaction(date=date(2025, 1, 2))

    # Act
    record = txn.to_dict()

    # Assert
    assert record["category"] == "", "the blank category must be written as is"
    assert record["amount"] == "0", "the zero amount must be written as is"
