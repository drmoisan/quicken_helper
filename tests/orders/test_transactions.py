"""Tests of ``quicken_helper.orders.transactions.transaction_key``."""

from __future__ import annotations

import hashlib
import re
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from quicken_helper.orders.transactions import transaction_key

BASE: dict[str, Any] = {
    "account": "Checking",
    "account_type": "Bank",
    "txn_date": date(2025, 3, 4),
    "amount": Decimal("-12.50"),
    "payee": "Synthetic Store",
    "check_number": "ABC",
    "ordinal": 0,
}

CHANGES: dict[str, Any] = {
    "account": "Card",
    "account_type": "CCard",
    "txn_date": date(2025, 3, 5),
    "amount": Decimal("-12.51"),
    "payee": "Synthetic Shop",
    "check_number": "DEF",
    "ordinal": 1,
}


def _key(**changes: Any) -> str:
    """Return ``transaction_key`` of the base fields with ``changes`` applied."""
    values: dict[str, Any] = {**BASE, **changes}
    return transaction_key(**values)


def test_key_equal_for_trailing_zero_amounts() -> None:
    """Amounts -12.50 and -12.5 give one key."""
    # Act
    first = _key()
    second = _key(**{"amount": Decimal("-12.5")})

    # Assert
    assert first == second


@pytest.mark.parametrize("field", list(CHANGES))
def test_key_differs_per_field(field: str) -> None:
    """Changing any one input changes the key."""
    # Act
    changed = _key(**{field: CHANGES[field]})

    # Assert
    assert changed != _key()


def test_ordinal_distinguishes_identical_tuples() -> None:
    """Equal fields with ordinals 0 and 1 give different keys."""
    # Act / Assert
    assert _key() != _key(**{"ordinal": 1})


def test_key_is_64_lowercase_hex() -> None:
    """The key is 64 lowercase hexadecimal characters."""
    # Act
    key = _key()

    # Assert
    assert re.fullmatch(r"[0-9a-f]{64}", key)


def test_key_strips_text_fields() -> None:
    """Surrounding spaces of the text fields do not change the key."""
    # Arrange
    padded = {
        **BASE,
        "account": " Checking ",
        "account_type": " Bank ",
        "payee": " Synthetic Store ",
        "check_number": " ABC ",
    }

    # Act / Assert
    assert _key(**padded) == _key()


@pytest.mark.parametrize("txn_date", [date(2025, 3, 4), None])
def test_key_equals_sha256_of_unit_separated_fields(txn_date: date | None) -> None:
    """The key is the SHA-256 of the seven fields joined by the unit separator."""
    # Arrange
    date_text = "" if txn_date is None else txn_date.isoformat()
    joined = "\x1f".join(
        ["Checking", "Bank", date_text, "-12.5", "Synthetic Store", "ABC", "0"]
    )
    expected = hashlib.sha256(joined.encode("utf-8")).hexdigest()

    # Act
    key = _key(**{"txn_date": txn_date})

    # Assert
    assert key == expected
