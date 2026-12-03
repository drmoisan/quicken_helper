"""Mapping tests for ``quicken_helper.data_model.excel.excel_transaction``.

Covers ``ExcelTransaction.__hash__``, ``map_group_to_excel_txn`` for empty,
single-row, and multi-row groups, the row aggregation helpers, and the security
attribute mapping. ``extract_string_field_from_rows`` is asserted with one distinct
value and with several, which are joined in first-seen row order.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.data_model.excel.excel_row import ExcelRow
from quicken_helper.data_model.excel.excel_transaction import (
    ExcelTransaction,
    build_transaction_no_splits,
    extract_decimal_max_from_rows,
    extract_string_field_from_rows,
    get_security_max,
    map_group_to_excel_txn,
    map_security_attributes,
)
from quicken_helper.data_model.excel.excel_txn_group import ExcelTxnGroup
from quicken_helper.data_model.interfaces import EnumClearedStatus, ISplit
from quicken_helper.data_model.q_wrapper import QAccount, QSecurity, QTransaction

TXN_DATE = date(2025, 4, 5)
DEFAULT_ROW = ExcelRow("", date(1900, 1, 1), Decimal(0), "")


def make_row(**fields: object) -> ExcelRow:
    """Build an ``ExcelRow`` with test defaults overridden by ``fields``.

    Args:
        **fields: ``ExcelRow`` field values to override.

    Returns:
        ExcelRow: A row dated ``TXN_DATE`` in transaction ``T1``.
    """
    base = ExcelRow("T1", TXN_DATE, Decimal("-10"), "Food")
    return replace(base, **fields)


def make_group(rows: tuple[ExcelRow, ...], total: Decimal) -> ExcelTxnGroup:
    """Build a group of rows dated ``TXN_DATE``.

    Args:
        rows: Rows of the group.
        total: Group total amount.

    Returns:
        ExcelTxnGroup: Group ``T1``.
    """
    return ExcelTxnGroup(gid="T1", date=TXN_DATE, total_amount=total, rows=rows)


def test_excel_transaction_hash_is_stable() -> None:
    """Identical Excel transactions hash equally; a different rationale changes the hash."""
    # Arrange
    splits: list[ISplit] = []
    first = ExcelTransaction(date=TXN_DATE, payee="Store", splits=splits, rationale="r")
    second = ExcelTransaction(date=TXN_DATE, payee="Store", splits=[], rationale="r")
    other = ExcelTransaction(date=TXN_DATE, payee="Store", splits=[], rationale="x")

    # Act
    hashes = (hash(first), hash(second), hash(other))

    # Assert
    assert hashes[0] == hashes[1]
    assert hashes[0] != hashes[2]


def test_map_group_to_excel_txn_rejects_empty_group() -> None:
    """A group without rows raises ``ValueError``."""
    # Arrange
    group = make_group((), Decimal(0))

    # Act / Assert
    with pytest.raises(ValueError, match="at least one ExcelRow"):
        map_group_to_excel_txn(group)


def test_build_transaction_no_splits_maps_single_row() -> None:
    """A single-row group maps row fields, account, cleared status, and security."""
    # Arrange
    row = make_row(
        account="Brokerage",
        action_chk="Buy",
        cleared="*",
        payee="Broker",
        memo="purchase",
        rationale="rebalance",
        tag="ira",
        price=Decimal("10"),
        quantity=Decimal("2"),
    )
    group = make_group((row,), Decimal("-20"))

    # Act
    txn = map_group_to_excel_txn(group)

    # Assert
    assert txn.amount == Decimal("-20")
    assert txn.date == TXN_DATE
    assert txn.category == "Food"
    assert txn.action_chk == "Buy"
    assert txn.payee == "Broker"
    assert txn.memo == "purchase"
    assert txn.rationale == "rebalance"
    assert txn.tag == "ira"
    assert txn.account == QAccount(name="Brokerage")
    assert txn.cleared is EnumClearedStatus.CLEARED
    assert txn.security == QSecurity(price=Decimal("10"), quantity=Decimal("2"))


def test_build_transaction_no_splits_keeps_defaults_for_blank_row() -> None:
    """A row with only required fields leaves account, cleared, and security at defaults."""
    # Arrange
    row = make_row()
    group = make_group((row,), Decimal("-10"))

    # Act
    txn = build_transaction_no_splits(group, row)

    # Assert
    assert txn.account == QAccount()
    assert txn.cleared is EnumClearedStatus.UNKNOWN
    assert txn.security_exists() is False
    assert txn.payee == ""


def test_extract_decimal_max_from_rows_returns_max() -> None:
    """The largest non-zero value wins; all-zero values give ``Decimal(0)``."""
    # Arrange
    rows = [
        make_row(price=Decimal("3")),
        make_row(price=Decimal("7.5")),
        make_row(),
    ]

    # Act
    price_max = extract_decimal_max_from_rows(rows, "price")
    zero_max = extract_decimal_max_from_rows(rows, "commission")

    # Assert
    assert price_max == Decimal("7.5")
    assert zero_max == Decimal(0)


def test_extract_string_field_from_rows_single_distinct_value() -> None:
    """One distinct non-empty value is returned as is; blank values give an empty string."""
    # Arrange
    rows = [make_row(payee=" Store "), make_row(payee="Store"), make_row()]

    # Act
    payee = extract_string_field_from_rows(rows, "payee")
    blank = extract_string_field_from_rows(rows, "tag")

    # Assert
    assert payee == "Store"
    assert blank == ""


def test_extract_string_field_from_rows_keeps_first_seen_order() -> None:
    """Distinct values are joined in the order of their first row."""
    # Arrange
    rows = [
        make_row(payee="Zeta"),
        make_row(payee="Alpha"),
        make_row(payee="Mid"),
        make_row(payee="Alpha"),
    ]

    # Act
    payee = extract_string_field_from_rows(rows, "payee")

    # Assert
    assert payee == "Zeta | Alpha | Mid"


def test_build_transaction_with_splits_maps_memo_and_rationale() -> None:
    """Each row becomes a split; memo wins over rationale, and rationale fills an empty memo."""
    # Arrange
    rows = (
        make_row(payee="Store", memo="groceries", amount=Decimal("-6")),
        make_row(
            payee="Store", category="Home", rationale="soap", amount=Decimal("-4")
        ),
        make_row(payee="Store", category="", amount=Decimal("-1")),
    )
    group = make_group(rows, Decimal("-11"))

    # Act
    txn = map_group_to_excel_txn(group)

    # Assert
    assert txn.payee == "Store"
    assert txn.action_chk == ""
    # Collect the per-split fields in row order for one comparison.
    summary = [(s.category, s.memo, s.amount) for s in txn.splits]
    assert summary == [
        ("Food", "groceries", Decimal("-6")),
        ("Home", "soap", Decimal("-4")),
        ("", "", Decimal("-1")),
    ]
    assert txn.security_exists() is False


def test_get_security_max_and_map_security_attributes() -> None:
    """Security fields aggregate by maximum across rows and copy from a single row."""
    # Arrange
    rows = (
        make_row(price=Decimal("5"), commission=Decimal("1")),
        make_row(price=Decimal("9"), transfer_amount=Decimal("90")),
    )
    group = make_group(rows, Decimal("-20"))
    single = make_row(quantity=Decimal("4"), transfer_amount=Decimal("8"))
    target = QTransaction()

    # Act
    split_txn = map_group_to_excel_txn(group)
    no_security = get_security_max([make_row()], DEFAULT_ROW)
    map_security_attributes(single, target, DEFAULT_ROW)

    # Assert
    assert split_txn.security == QSecurity(
        price=Decimal("9"), commission=Decimal("1"), transfer_amount=Decimal("90")
    )
    assert no_security == QSecurity()
    assert target.security == QSecurity(
        quantity=Decimal("4"), transfer_amount=Decimal("8")
    )


def test_map_group_to_excel_txn_sets_txn_id_single_row() -> None:
    """A single-row group maps its ``gid`` to ``txn_id`` (no-splits builder)."""
    # Arrange
    row = make_row(txn_id="G-17")
    group = ExcelTxnGroup(
        gid="G-17", date=TXN_DATE, total_amount=Decimal("-10"), rows=(row,)
    )

    # Act
    txn = map_group_to_excel_txn(group)

    # Assert
    assert txn.splits_exist() is False, "a single-row group must not build splits"
    assert txn.txn_id == "G-17"


def test_map_group_to_excel_txn_sets_txn_id_split_rows() -> None:
    """A multi-row group maps its ``gid`` to ``txn_id`` (with-splits builder)."""
    # Arrange
    rows = (
        make_row(txn_id="G-42", amount=Decimal("-6")),
        make_row(txn_id="G-42", category="Home", amount=Decimal("-4")),
    )
    group = ExcelTxnGroup(
        gid="G-42", date=TXN_DATE, total_amount=Decimal("-10"), rows=rows
    )

    # Act
    txn = map_group_to_excel_txn(group)

    # Assert
    assert len(txn.splits) == 2, "a two-row group must build two splits"
    assert txn.txn_id == "G-42"


def test_excel_transactions_differing_only_in_txn_id_are_equal_and_hash_equal() -> None:
    """``txn_id`` takes no part in equality or hashing (``compare=False``)."""
    # Arrange
    first = ExcelTransaction(
        date=TXN_DATE, payee="Store", splits=[], rationale="r", txn_id="A"
    )
    second = ExcelTransaction(
        date=TXN_DATE, payee="Store", splits=[], rationale="r", txn_id="B"
    )

    # Act
    equal = first == second
    hashes = (hash(first), hash(second))

    # Assert
    assert first.txn_id != second.txn_id
    assert equal is True, "transactions differing only in txn_id must compare equal"
    assert hashes[0] == hashes[1]
