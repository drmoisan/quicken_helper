"""Row normalization and error-wrapping tests for ``io_service.write_csv``.

The CSV profile writers are replaced on the ``io_service`` module through
``monkeypatch`` with recording stubs, so no file is written. Transaction rows use
the default account and no splits; the full ``QTransaction.to_dict`` record
contract is asserted in ``tests/data_model/q_wrapper/test_qif_transaction_to_dict.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from quicken_helper.controllers import io_service
from quicken_helper.data_model.interfaces import ISplit
from quicken_helper.data_model.q_wrapper import QTransaction


@dataclass
class CsvRecord:
    """Plain dataclass row normalized with ``dataclasses.asdict``."""

    payee: str
    amount: str


class RecordingWriter:
    """Stand-in for a CSV profile writer that records rows or raises.

    ``error`` is raised on every call when set; otherwise each call appends
    ``(rows, path)`` to ``calls``.
    """

    def __init__(self, error: Exception | None = None) -> None:
        """Configure the writer.

        Args:
            error: Exception raised on each call, or ``None``.
        """
        self.error = error
        self.calls: list[tuple[list[dict[str, Any]], Path]] = []

    def __call__(self, rows: list[dict[str, Any]], path: Path) -> None:
        """Record the call, or raise the configured error.

        Args:
            rows: Normalized row dictionaries.
            path: Destination path.

        Raises:
            Exception: The configured error, when set.
        """
        if self.error is not None:
            raise self.error
        self.calls.append((rows, path))


def make_txn() -> QTransaction:
    """Build a valid transaction with the default account and explicit splits.

    Returns:
        QTransaction: A transaction whose ``to_dict`` succeeds.
    """
    splits: list[ISplit] = []
    return QTransaction(
        date=date(2025, 6, 7),
        amount=Decimal("-9.99"),
        payee="Cafe",
        category="Food",
        splits=splits,
    )


@pytest.mark.parametrize(
    ("profile", "writer_name"),
    [
        ("quicken-windows", "write_csv_quicken_windows"),
        ("quicken-mac", "write_csv_quicken_mac"),
    ],
)
def test_write_csv_normalizes_transaction_and_dataclass_rows(
    monkeypatch: pytest.MonkeyPatch, profile: str, writer_name: str
) -> None:
    """Transactions and dataclass rows are normalized to dictionaries for the profile writer."""
    # Arrange
    writer = RecordingWriter()
    monkeypatch.setattr(io_service, writer_name, writer)
    rows: list[object] = [make_txn(), CsvRecord(payee="Shop", amount="-1.00")]

    # Act
    io_service.write_csv(rows, Path("out.csv"), profile)

    # Assert
    assert len(writer.calls) == 1
    written, path = writer.calls[0]
    assert path == Path("out.csv")
    assert written[0]["date"] == "2025-06-07"
    assert written[0]["amount"] == "-9.99"
    assert written[0]["payee"] == "Cafe"
    assert written[0]["category"] == "Food"
    assert written[1] == {"payee": "Shop", "amount": "-1.00"}


def test_write_csv_wraps_generic_failure_in_oserror(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A writer failure other than ``ValueError`` is re-raised as ``OSError``."""
    # Arrange
    writer = RecordingWriter(RuntimeError("disk unavailable"))
    monkeypatch.setattr(io_service, "write_csv_quicken_windows", writer)

    # Act / Assert
    with pytest.raises(OSError, match="Failed to write CSV file: disk unavailable"):
        io_service.write_csv([{"payee": "x"}], Path("out.csv"))
