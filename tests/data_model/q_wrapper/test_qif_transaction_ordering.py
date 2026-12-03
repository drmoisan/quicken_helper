"""Ordering, equality, emission, and serialization tests for ``QTransaction``.

These tests cover the validity checks, the ``__eq__``/``__hash__`` contract, the
``__lt__`` tie-break chain, the security block of ``emit_qif``, and ``to_dict``.

Transactions are built with explicit ``splits``; a transaction built without
``splits`` holds its own empty list through the per-instance default factory.
``to_dict`` is exercised here with the default account and returns the flat legacy
record (header code without ``!Type:``, ``checknum``, cleared value, and security
name and values as text); the full record contract, including a named account and
``splits`` as a list of mappings, is asserted in ``test_qif_transaction_to_dict.py``.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.data_model.interfaces import EnumClearedStatus, ISplit
from quicken_helper.data_model.q_wrapper import qif_codes
from quicken_helper.data_model.q_wrapper.q_security import QSecurity
from quicken_helper.data_model.q_wrapper.q_split import QSplit
from quicken_helper.data_model.q_wrapper.q_transaction import QTransaction
from quicken_helper.data_model.q_wrapper.qif_header import QifHeader


def make_txn(
    *,
    txn_date: date = date(2025, 3, 4),
    amount: Decimal = Decimal("-20.00"),
    payee: str = "Grocer",
    memo: str = "weekly",
    category: str = "Food",
    tag: str = "",
    splits: list[ISplit] | None = None,
) -> QTransaction:
    """Build a transaction with explicit splits and the default account.

    Args:
        txn_date: Transaction date.
        amount: Transaction amount.
        payee: Payee text.
        memo: Memo text.
        category: Category text.
        tag: Tag text.
        splits: Explicit split list; ``None`` means an explicit empty list.

    Returns:
        QTransaction: A transaction whose split list is passed explicitly rather
        than taken from the per-instance default.
    """
    explicit_splits: list[ISplit] = [] if splits is None else splits
    return QTransaction(
        type=QifHeader(code="!Type:Bank"),
        date=txn_date,
        amount=amount,
        payee=payee,
        memo=memo,
        category=category,
        tag=tag,
        splits=explicit_splits,
    )


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({}, True),
        ({"txn_date": date(1900, 1, 1)}, False),
        ({"amount": Decimal(0)}, True),
        ({"category": ""}, True),
    ],
)
def test_is_valid_reports_required_fields(
    overrides: dict[str, object], expected: bool
) -> None:
    """``is_valid`` requires only a real date; amount and category are data, not validity."""
    # Arrange
    base = make_txn()
    field_names = {"txn_date": "date", "amount": "amount", "category": "category"}
    # Map helper argument names onto dataclass field names for ``replace``.
    changes = {field_names[key]: value for key, value in overrides.items()}
    txn = replace(base, **changes)

    # Act
    result = txn.is_valid()

    # Assert
    assert result is expected


def test_splits_exist_distinguishes_explicit_splits() -> None:
    """``splits_exist`` is False for the per-instance default and an empty list, True otherwise."""
    # Arrange
    default_txn = QTransaction()
    empty_txn = make_txn(splits=[])
    split_txn = make_txn(splits=[QSplit(category="Food", amount=Decimal("-5"))])

    # Act
    results = (
        default_txn.splits_exist(),
        empty_txn.splits_exist(),
        split_txn.splits_exist(),
    )

    # Assert
    assert results == (False, False, True)


def test_eq_returns_notimplemented_for_non_transaction() -> None:
    """``__eq__`` and ``__lt__`` defer to Python for a non-transaction operand."""
    # Arrange
    txn = make_txn()

    # Act
    eq_result = txn.__eq__("not a transaction")
    lt_result = txn.__lt__("not a transaction")

    # Assert
    assert eq_result is NotImplemented
    assert lt_result is NotImplemented
    assert (txn == "not a transaction") is False


def test_eq_and_hash_agree_for_equal_transactions() -> None:
    """Equal transactions compare equal and share a hash; a changed field breaks equality."""
    # Arrange
    split = QSplit(category="Food", amount=Decimal("-5"))
    first = make_txn(splits=[split])
    second = make_txn(splits=[QSplit(category="Food", amount=Decimal("-5"))])
    different = make_txn(payee="Other", splits=[split])

    # Act
    same = first == second
    differs = first == different

    # Assert
    assert same is True
    assert hash(first) == hash(second)
    assert differs is False


@pytest.mark.parametrize(
    ("field_name", "low", "high"),
    [
        ("date", date(2025, 1, 1), date(2025, 1, 2)),
        ("payee", "Alpha", "Beta"),
        ("amount", Decimal("1.00"), Decimal("2.00")),
        ("category", "Auto", "Bills"),
        ("tag", "a", "b"),
        ("memo", "first", "second"),
        (
            "splits",
            [QSplit(category="A", amount=Decimal("1"))],
            [QSplit(category="B", amount=Decimal("1"))],
        ),
    ],
)
def test_lt_tie_break_chain(field_name: str, low: object, high: object) -> None:
    """Each tie-break field decides ordering when all earlier fields are equal."""
    # Arrange
    base = make_txn()
    lower = replace(base, **{field_name: low})
    higher = replace(base, **{field_name: high})

    # Act
    forward = lower < higher
    backward = higher < lower

    # Assert
    assert forward is True
    assert backward is False


def test_lt_equal_transactions_are_not_less() -> None:
    """Fully equal transactions fall through to the split comparison and are not less."""
    # Arrange
    first = make_txn()
    second = make_txn()

    # Act
    result = first < second

    # Assert
    assert result is False


def test_emit_qif_writes_security_block() -> None:
    """``emit_qif`` writes every non-empty security field when a security is set."""
    # Arrange
    security = QSecurity(
        name="ACME",
        price=Decimal("10.5"),
        quantity=Decimal("3"),
        commission=Decimal("1.25"),
        transfer_amount=Decimal("32.75"),
    )
    txn = replace(make_txn(), security=security)

    # Act
    lines = txn.emit_qif().split("\n")

    # Assert
    assert f"{qif_codes.name_security().code}ACME" in lines
    assert f"{qif_codes.price_investment().code}10.5" in lines
    assert f"{qif_codes.quantity_shares().code}3" in lines
    assert f"{qif_codes.commission_cost().code}1.25" in lines
    assert f"{qif_codes.amount_transfered().code}32.75" in lines
    assert lines[-1] == "^"


def test_emit_qif_omits_empty_security_fields() -> None:
    """A security with only a name emits the name line and no zero-valued field."""
    # Arrange
    txn = replace(make_txn(), security=QSecurity(name="ACME"))

    # Act
    lines = txn.emit_qif().split("\n")

    # Assert
    assert f"{qif_codes.name_security().code}ACME" in lines
    # Collect any line that starts with a numeric security field code.
    numeric_codes = {
        qif_codes.price_investment().code,
        qif_codes.quantity_shares().code,
        qif_codes.commission_cost().code,
    }
    assert [line for line in lines if line[:1] in numeric_codes] == []


def test_to_dict_with_default_account_serializes_fields() -> None:
    """``to_dict`` serializes required and non-default fields of a valid transaction."""
    # Arrange
    txn = replace(
        make_txn(tag="trip"),
        action_chk="101",
        cleared=EnumClearedStatus.CLEARED,
        security=QSecurity(name="ACME", price=Decimal("2")),
    )

    # Act
    result = txn.to_dict()

    # Assert
    assert result["date"] == "2025-03-04"
    assert result["amount"] == "-20.00"
    assert result["category"] == "Food"
    assert result["type"] == "Bank"
    assert result["checknum"] == "101"
    assert "action_chk" not in result
    assert result["cleared"] == "*"
    assert result["payee"] == "Grocer"
    assert result["memo"] == "weekly"
    assert result["tag"] == "trip"
    assert result["security"] == "ACME"
    assert result["price"] == "2"
    assert "account" not in result


def test_to_dict_rejects_invalid_transaction() -> None:
    """``to_dict`` raises ``ValueError`` for a transaction with the sentinel date 1900-01-01."""
    # Arrange
    txn = make_txn(txn_date=date(1900, 1, 1))

    # Act / Assert
    with pytest.raises(ValueError, match="Must have a date"):
        txn.to_dict()
