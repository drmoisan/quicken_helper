"""Tests for ``quicken_helper.utilities.data_conversion.as_transaction``."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from quicken_helper.data_model.interfaces import ISplit, ITransaction
from quicken_helper.data_model.q_wrapper import QTransaction
from quicken_helper.utilities import core_util
from quicken_helper.utilities.data_conversion import as_transaction


def test_as_transaction_returns_transaction() -> None:
    """A value that already implements ``ITransaction`` is returned unchanged."""
    # Arrange
    splits: list[ISplit] = []
    txn = QTransaction(date=date(2025, 1, 2), amount=Decimal("-1"), splits=splits)

    # Act
    result = as_transaction(txn)

    # Assert
    assert result is txn


def test_as_transaction_rejects_non_transaction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without a registered implementation, a non-transaction raises ``TypeError``."""
    # Arrange
    monkeypatch.delitem(core_util.protocol_implementation, ITransaction, raising=False)

    # Act / Assert
    with pytest.raises(TypeError, match="does not implement protocol ITransaction"):
        as_transaction("not a transaction")
