"""Tests for the Quicken CSV profile writers in ``quicken_helper.utilities.csv_profiles``.

The writers receive a fake path whose ``open`` returns a non-closing
``io.StringIO``, so the CSV text is read back from memory and no file is created.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, cast

from quicken_helper.utilities import csv_profiles


class KeptOpenStringIO(io.StringIO):
    """``StringIO`` whose ``close`` is a no-op, so the text stays readable after ``with``."""

    def close(self) -> None:
        """Keep the buffer open."""


class FakePath:
    """Path stand-in whose ``open`` records its options and returns one in-memory buffer.

    Attributes:
        buffer: The stream returned by ``open``.
        open_calls: ``(mode, kwargs)`` per ``open`` call.
    """

    def __init__(self) -> None:
        """Start with an empty buffer and no calls."""
        self.buffer = KeptOpenStringIO()
        self.open_calls: list[tuple[str, dict[str, object]]] = []

    def open(self, mode: str, **kwargs: object) -> io.StringIO:
        """Record the call and return the shared buffer.

        Args:
            mode: Requested open mode.
            **kwargs: Remaining open options.

        Returns:
            io.StringIO: The shared buffer.
        """
        self.open_calls.append((mode, kwargs))
        return self.buffer


TXNS: list[dict[str, Any]] = [
    {
        "date": "01/02/2025",
        "payee": "Store",
        "amount": " -1,234.50 ",
        "category": "Food",
        "account": "Checking",
        "memo": "line one\r\nline two",
        "checknum": "101",
    },
    {"date": "01/03/2025", "payee": "Employer", "amount": "250"},
    {"payee": "Unknown", "amount": "n/a"},
]


def test_write_csv_quicken_windows_writes_header_and_rows() -> None:
    """The Windows profile writes its header and one row per transaction with a flattened memo."""
    # Arrange
    path = FakePath()

    # Act
    csv_profiles.write_csv_quicken_windows(TXNS, cast("Path", path))

    # Assert
    assert path.open_calls == [("w", {"encoding": "utf-8", "newline": ""})]
    assert path.buffer.getvalue().splitlines() == [
        "Date,Payee,FI Payee,Amount,Debit/Credit,Category,Account,Tag,Memo,Chknum",
        '01/02/2025,Store,,"-1,234.50",,Food,Checking,,line one line two,101',
        "01/03/2025,Employer,,250,,,,,,",
        ",Unknown,,n/a,,,,,,",
    ]


def test_write_csv_quicken_mac_writes_header_and_rows() -> None:
    """The Mac profile writes absolute amounts with a debit or credit type; unparseable amounts become 0.00 credits."""
    # Arrange
    path = FakePath()

    # Act
    csv_profiles.write_csv_quicken_mac(TXNS, cast("Path", path))

    # Assert
    assert path.open_calls == [("w", {"encoding": "utf-8", "newline": ""})]
    assert path.buffer.getvalue().splitlines() == [
        "Date,Description,Original Description,Amount,Transaction Type,"
        "Category,Account Name,Labels,Notes",
        "01/02/2025,Store,Store,1234.50,debit,Food,Checking,,line one line two",
        "01/03/2025,Employer,Employer,250.00,credit,,,,",
        ",Unknown,Unknown,0.00,credit,,,,",
    ]


TAGGED_TXNS: list[dict[str, Any]] = [
    {"date": "01/02/2025", "payee": "Store", "amount": "-5", "tag": "Trip"},
    {"date": "01/03/2025", "payee": "Store", "amount": "-6"},
]


def test_write_csv_quicken_windows_writes_tag_column() -> None:
    """The Windows profile writes the record's tag in the Tag column; untagged rows leave it empty."""
    # Arrange
    path = FakePath()

    # Act
    csv_profiles.write_csv_quicken_windows(TAGGED_TXNS, cast("Path", path))

    # Assert
    assert path.buffer.getvalue().splitlines() == [
        "Date,Payee,FI Payee,Amount,Debit/Credit,Category,Account,Tag,Memo,Chknum",
        "01/02/2025,Store,,-5,,,,Trip,,",
        "01/03/2025,Store,,-6,,,,,,",
    ]


def test_write_csv_quicken_mac_writes_labels_column() -> None:
    """The Mac profile writes the record's tag in the Labels column; untagged rows leave it empty."""
    # Arrange
    path = FakePath()

    # Act
    csv_profiles.write_csv_quicken_mac(TAGGED_TXNS, cast("Path", path))

    # Assert
    assert path.buffer.getvalue().splitlines() == [
        "Date,Description,Original Description,Amount,Transaction Type,"
        "Category,Account Name,Labels,Notes",
        "01/02/2025,Store,Store,5.00,debit,,,Trip,",
        "01/03/2025,Store,Store,6.00,debit,,,,",
    ]
