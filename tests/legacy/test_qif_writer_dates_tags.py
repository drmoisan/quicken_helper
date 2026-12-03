"""Unit tests for the date and tag lines written by ``qif_writer.legacy_write``.

Every test writes one legacy record into an ``io.StringIO`` through
``legacy_write(None, None, stream, record)``; no file is read or written. The
tests cover date normalization to ``MM/DD/YYYY``, the ``L<cat>/<tag>`` and
``S<cat>/<tag>`` tag lines, a write-then-parse tag check, and the record that
the Merge save builds from a transaction with an ``ExcelSplit``.
"""

from __future__ import annotations

import datetime
import io
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.data_model.excel.excel_split import ExcelSplit
from quicken_helper.data_model.interfaces import ISplit, ITransaction
from quicken_helper.data_model.q_wrapper import (
    QAccount,
    QifHeader,
    QSplit,
    QTransaction,
)
from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)
from quicken_helper.legacy import qif_writer


def _write(record: dict[str, object]) -> str:
    """Write ``record`` with ``legacy_write`` into a new in-memory stream.

    Args:
        record: The legacy record to write.

    Returns:
        str: The text written for the record.
    """
    stream = io.StringIO()
    qif_writer.legacy_write(None, None, stream, record)
    return stream.getvalue()


@pytest.mark.parametrize(
    ("date_value", "expected_line"),
    [
        pytest.param("2025-01-02", "D01/02/2025", id="iso-text"),
        pytest.param("01/02'25", "D01/02/2025", id="quicken-two-digit-year"),
        pytest.param(datetime.date(2025, 1, 2), "D01/02/2025", id="date-object"),
        pytest.param("01/02/2025", "D01/02/2025", id="us-text-control"),
        pytest.param("bad", "Dbad", id="unparseable-control"),
    ],
)
def test_legacy_write_normalizes_date(date_value: object, expected_line: str) -> None:
    """A parseable date is written as ``MM/DD/YYYY``; unparseable text is written unchanged."""
    # Arrange
    record: dict[str, object] = {"date": date_value, "amount": "1"}

    # Act
    lines = _write(record).splitlines()

    # Assert
    # Collect the date lines, which start with the D code.
    date_lines = [line for line in lines if line.startswith("D")]
    assert date_lines == [expected_line]


@pytest.mark.parametrize(
    ("date_value", "expected_line"),
    [
        pytest.param("2", "D2", id="single-digit"),
        pytest.param("99999999", "D99999999", id="eight-digits"),
        pytest.param(" 20250102 ", "D 20250102 ", id="padded-digits"),
    ],
)
def test_legacy_write_keeps_digit_only_date_text(
    date_value: str, expected_line: str
) -> None:
    """Digit-only date text is written unchanged instead of read as a serial number."""
    # Arrange
    record: dict[str, object] = {"date": date_value, "amount": "1"}

    # Act
    lines = _write(record).splitlines()

    # Assert
    # Collect the date lines, which start with the D code.
    date_lines = [line for line in lines if line.startswith("D")]
    assert date_lines == [expected_line]


@pytest.mark.parametrize(
    ("record", "expected_line"),
    [
        pytest.param(
            {"date": "01/02/2025", "amount": "1", "category": "Food", "tag": "Trip"},
            "LFood/Trip",
            id="category-and-tag",
        ),
        pytest.param(
            {"date": "01/02/2025", "amount": "1", "category": "", "tag": "Trip"},
            "L/Trip",
            id="tag-without-category",
        ),
        pytest.param(
            {
                "date": "01/02/2025",
                "amount": "-1",
                "splits": [{"category": "Food", "tag": "Trip", "amount": "-1"}],
            },
            "SFood/Trip",
            id="split-tag",
        ),
    ],
)
def test_legacy_write_writes_tags(
    record: dict[str, object], expected_line: str
) -> None:
    """A tag is written after ``/`` on the ``L`` line and on each ``S`` line."""
    # Act
    lines = _write(record).splitlines()

    # Assert
    assert expected_line in lines, f"{expected_line!r} expected in {lines!r}"


def test_legacy_write_tags_survive_reparse() -> None:
    """Tags written by ``legacy_write`` are read back by the repository parser."""
    # Arrange
    record: dict[str, object] = {
        "account": "Checking",
        "type": "Bank",
        "date": "01/02/2025",
        "amount": "-5",
        "category": "Food",
        "tag": "Trip",
        "splits": [{"category": "Food", "tag": "Trip", "amount": "-5"}],
    }
    text = _write(record)

    # Act
    transactions: list[ITransaction] = list(
        QifFileParserEmitter().parse(text).transactions
    )

    # Assert
    parsed = cast("list[QTransaction]", transactions)
    assert len(parsed) == 1, "the written record must parse as one transaction"
    splits = cast("list[QSplit]", list(parsed[0].splits))
    assert parsed[0].tag == "Trip", "the transaction tag must be read back"
    assert [s.tag for s in splits] == ["Trip"], "the split tag must be read back"


def test_legacy_write_merge_shaped_excel_split() -> None:
    """The Merge-shaped record with an ``ExcelSplit`` is written as exact QIF text."""
    # Arrange
    splits: list[ISplit] = [
        ExcelSplit(
            category="Food",
            amount=Decimal("-5"),
            memo="",
            tag="Trip",
            rationale="Matched to the grocery receipt",
        )
    ]
    txn = QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        type=QifHeader(code="!Type:Bank"),
        date=datetime.date(2025, 1, 2),
        amount=Decimal("-5"),
        category="",
        splits=splits,
    )
    expected = (
        "!Account\nNChecking\nTBank\n^\n!Type:Bank\n"
        "D01/02/2025\nT-5\nSFood/Trip\n$-5\n^\n"
    )

    # Act
    text = _write(dict(txn.to_dict()))

    # Assert
    assert text == expected
