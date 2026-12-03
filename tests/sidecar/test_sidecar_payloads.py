"""Tests for ``quicken_helper.sidecar.payloads``.

Each param reader has one parametrized test covering accepted values,
defaulted values, and every rejected case (unknown key, missing key, wrong
type, out of range); a rejection must be ``RpcError`` -32602 naming the
param. Serializer tests cover the fixed-key transaction payload, the
sentinel date, text amounts, the Excel ``txn_id``, parse statistics, category
listings, and the SD13 category source records.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.data_model.excel import ExcelTransaction
from quicken_helper.data_model.excel.excel_split import ExcelSplit
from quicken_helper.data_model.interfaces import EnumClearedStatus, ISplit
from quicken_helper.data_model.q_wrapper import QAccount, QSplit, QTransaction
from quicken_helper.sidecar import payloads
from quicken_helper.sidecar.framing import RpcError
from quicken_helper.sidecar.payloads import (
    ConvertParams,
    HandshakeParams,
    IndexPair,
    LoadQifParams,
    SaveParams,
)

type Reader = Callable[[dict[str, Any]], object]


@dataclass(frozen=True)
class Rejected:
    """Expectation of a -32602 rejection naming ``param`` in its error data."""

    param: str


def error(param: str) -> Rejected:
    """Return the expectation of a -32602 rejection naming ``param``."""
    return Rejected(param)


def check_reader(reader: Reader, params: dict[str, Any], expected: object) -> None:
    """Assert that ``reader(params)`` returns ``expected`` or raises the expected -32602."""
    # A rejection case names the param that must appear in the error data.
    if isinstance(expected, Rejected):
        with pytest.raises(RpcError) as caught:
            reader(params)
        assert caught.value.code == -32602
        assert caught.value.message == "invalid params"
        assert caught.value.data["param"] == expected.param
        return
    assert reader(params) == expected


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, None),
        ({"extra": 1}, error("extra")),
    ],
)
def test_read_no_params(params: dict[str, Any], expected: object) -> None:
    """Methods without params accept ``{}`` and reject any key."""
    check_reader(payloads.read_no_params, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"protocol_version": "1.0"}, HandshakeParams("1.0", 1, 0, None)),
        (
            {"protocol_version": "2.15", "client_name": "shell"},
            HandshakeParams("2.15", 2, 15, "shell"),
        ),
        ({}, error("protocol_version")),
        ({"protocol_version": 1}, error("protocol_version")),
        ({"protocol_version": "1"}, error("protocol_version")),
        ({"protocol_version": "v1.0"}, error("protocol_version")),
        ({"protocol_version": "1.0", "client_name": 3}, error("client_name")),
        ({"protocol_version": "1.0", "other": True}, error("other")),
    ],
)
def test_read_handshake_params(params: dict[str, Any], expected: object) -> None:
    """Handshake accepts ``<major>.<minor>`` with an optional client name."""
    check_reader(payloads.read_handshake_params, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"path": "a.qif"}, LoadQifParams("a.qif", "utf-8")),
        ({"path": "a.qif", "encoding": "cp1252"}, LoadQifParams("a.qif", "cp1252")),
        ({}, error("path")),
        ({"path": 5}, error("path")),
        ({"path": "a.qif", "encoding": None}, error("encoding")),
        ({"path": "a.qif", "mode": "r"}, error("mode")),
    ],
)
def test_read_load_qif_params(params: dict[str, Any], expected: object) -> None:
    """``session.load_qif`` needs a path; encoding defaults to ``utf-8``."""
    check_reader(payloads.read_load_qif_params, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"path": "book.xlsx"}, "book.xlsx"),
        ({}, error("path")),
        ({"path": ["book.xlsx"]}, error("path")),
        ({"path": "book.xlsx", "sheet": 1}, error("sheet")),
    ],
)
def test_read_path_param(params: dict[str, Any], expected: object) -> None:
    """``session.load_excel`` needs exactly one string path."""
    check_reader(payloads.read_path_param, params, expected)


FULL_CONVERT: dict[str, Any] = {
    "input_path": "in.qif",
    "output_path": "out.csv",
    "output_format": "csv",
    "csv_profile": "quicken-mac",
    "explode_splits": True,
    "date_from": "2024-01-01",
    "date_to": "2024-12-31",
    "payee_queries": ["Grocer", "Coffee"],
    "payee_match_mode": "exact",
    "payee_case_sensitive": True,
    "payee_combine": "all",
    "encoding": "latin-1",
    "overwrite": True,
}


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        (
            {"input_path": "in.qif", "output_path": "out.csv"},
            ConvertParams("in.qif", "out.csv", False, {}),
        ),
        (
            FULL_CONVERT,
            ConvertParams(
                "in.qif",
                "out.csv",
                True,
                {
                    "output_format": "csv",
                    "csv_profile": "quicken-mac",
                    "date_from": "2024-01-01",
                    "date_to": "2024-12-31",
                    "payee_match_mode": "exact",
                    "payee_combine": "all",
                    "encoding": "latin-1",
                    "explode_splits": True,
                    "payee_case_sensitive": True,
                    "payee_queries": ("Grocer", "Coffee"),
                },
            ),
        ),
        ({"output_path": "out.csv"}, error("input_path")),
        ({"input_path": "in.qif"}, error("output_path")),
        ({**FULL_CONVERT, "output_format": 1}, error("output_format")),
        ({**FULL_CONVERT, "explode_splits": "yes"}, error("explode_splits")),
        ({**FULL_CONVERT, "payee_queries": "Grocer"}, error("payee_queries")),
        ({**FULL_CONVERT, "payee_queries": ["a", 2]}, error("payee_queries")),
        ({**FULL_CONVERT, "overwrite": 1}, error("overwrite")),
        ({**FULL_CONVERT, "emit": "qif"}, error("emit")),
    ],
)
def test_read_convert_params(params: dict[str, Any], expected: object) -> None:
    """``convert.run`` passes only the supplied, type-checked options on."""
    check_reader(payloads.read_convert_params, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, 50),
        ({"min_score": 0}, 0),
        ({"min_score": 100}, 100),
        ({"min_score": 101}, error("min_score")),
        ({"min_score": -1}, error("min_score")),
        ({"min_score": 50.5}, error("min_score")),
        ({"min_score": True}, error("min_score")),
        ({"score": 5}, error("score")),
    ],
)
def test_read_min_score(params: dict[str, Any], expected: object) -> None:
    """``match.transactions.run`` accepts an integer 0..100 and defaults to 50."""
    check_reader(payloads.read_min_score, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, False),
        ({"include_reasons": True}, True),
        ({"include_reasons": "true"}, error("include_reasons")),
        ({"reasons": True}, error("reasons")),
    ],
)
def test_read_include_reasons(params: dict[str, Any], expected: object) -> None:
    """``match.transactions.list`` accepts a boolean that defaults to false."""
    check_reader(payloads.read_include_reasons, params, expected)


def read_transaction_pair(params: dict[str, Any]) -> tuple[int, int]:
    """Read params as ``match.transactions.pair`` does."""
    return payloads.read_index_pair(params, "bank_index", "excel_index")


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"bank_index": 0, "excel_index": 3}, (0, 3)),
        ({"bank_index": 0}, error("excel_index")),
        ({"excel_index": 0}, error("bank_index")),
        ({"bank_index": -1, "excel_index": 0}, error("bank_index")),
        ({"bank_index": "0", "excel_index": 0}, error("bank_index")),
        ({"bank_index": 0, "excel_index": 0, "x": 0}, error("x")),
    ],
)
def test_read_index_pair(params: dict[str, Any], expected: object) -> None:
    """Pair requests need two non-negative integer indices."""
    check_reader(read_transaction_pair, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"bank_index": 2}, IndexPair(2, None)),
        ({"excel_index": 4}, IndexPair(None, 4)),
        ({"bank_index": 1, "excel_index": 4}, IndexPair(1, 4)),
        ({}, error("")),
        ({"bank_index": -3}, error("bank_index")),
        ({"excel_index": None}, error("excel_index")),
    ],
)
def test_read_transaction_unpair_params(
    params: dict[str, Any], expected: object
) -> None:
    """``match.transactions.unpair`` needs at least one index."""
    check_reader(payloads.read_transaction_unpair_params, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, 0.84),
        ({"threshold": 0}, 0.0),
        ({"threshold": 1}, 1.0),
        ({"threshold": 0.5}, 0.5),
        ({"threshold": 1.5}, error("threshold")),
        ({"threshold": -0.1}, error("threshold")),
        ({"threshold": float("nan")}, error("threshold")),
        ({"threshold": "0.5"}, error("threshold")),
        ({"threshold": False}, error("threshold")),
        ({"limit": 1}, error("limit")),
    ],
)
def test_read_threshold(params: dict[str, Any], expected: object) -> None:
    """``match.categories.run`` accepts a number 0..1 and defaults to 0.84."""
    check_reader(payloads.read_threshold, params, expected)


def read_category_unpair(params: dict[str, Any]) -> int:
    """Read params as ``match.categories.unpair`` does."""
    return payloads.read_single_index(params, "excel_index")


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"excel_index": 7}, 7),
        ({}, error("excel_index")),
        ({"excel_index": -1}, error("excel_index")),
        ({"excel_index": 0, "qif_index": 1}, error("qif_index")),
    ],
)
def test_read_single_index(params: dict[str, Any], expected: object) -> None:
    """``match.categories.unpair`` needs one non-negative index."""
    check_reader(read_category_unpair, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        (
            {"target": "merged_qif", "output_path": "m.qif"},
            SaveParams("merged_qif", "m.qif", False, False),
        ),
        (
            {
                "target": "normalized_excel",
                "output_path": "n.xlsx",
                "only_matched": True,
                "overwrite": True,
            },
            SaveParams("normalized_excel", "n.xlsx", True, True),
        ),
        ({"target": "csv", "output_path": "x"}, error("target")),
        ({"output_path": "x"}, error("target")),
        ({"target": "merged_qif"}, error("output_path")),
        (
            {"target": "merged_qif", "output_path": "x", "only_matched": 1},
            error("only_matched"),
        ),
        ({"target": "merged_qif", "output_path": "x", "z": 1}, error("z")),
    ],
)
def test_read_save_params(params: dict[str, Any], expected: object) -> None:
    """``session.save`` needs a known target and an output path."""
    check_reader(payloads.read_save_params, params, expected)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"task_id": "task-1"}, "task-1"),
        ({}, error("task_id")),
        ({"task_id": 1}, error("task_id")),
        ({"task_id": "task-1", "force": True}, error("force")),
    ],
)
def test_read_task_id(params: dict[str, Any], expected: object) -> None:
    """``task.cancel`` needs a string task identifier."""
    check_reader(payloads.read_task_id, params, expected)


def make_bank_transaction() -> QTransaction:
    """Return a bank transaction with two splits and every serialized field set."""
    splits: list[ISplit] = [
        QSplit(category="Food", amount=Decimal("-30.00"), memo="groceries"),
        QSplit(category="Home", amount=Decimal("-15.50")),
    ]
    return QTransaction(
        account=QAccount(name="Checking"),
        date=date(2024, 1, 10),
        action_chk="1042",
        amount=Decimal("-45.50"),
        cleared=EnumClearedStatus.CLEARED,
        payee="Grocer Mart",
        memo="weekly",
        category="",
        splits=splits,
    )


def test_serialize_transaction_has_fixed_keys() -> None:
    """A bank transaction serializes with every fixed key and its splits in order."""
    # Arrange
    txn = make_bank_transaction()

    # Act
    row = payloads.serialize_transaction(3, txn, paired_index=5)

    # Assert
    assert row == {
        "index": 3,
        "date": "2024-01-10",
        "amount": "-45.50",
        "payee": "Grocer Mart",
        "memo": "weekly",
        "category": "",
        "account": "Checking",
        "checknum": "1042",
        "cleared": "*",
        "splits": [
            {"category": "Food", "memo": "groceries", "amount": "-30.00"},
            {"category": "Home", "memo": "", "amount": "-15.50"},
        ],
        "split_count": 2,
        "paired_index": 5,
    }


def test_serialize_sentinel_date_is_null() -> None:
    """The 1900-01-01 sentinel date serializes as ``None``; other dates as ISO text."""
    # Arrange
    txn = QTransaction()

    # Act
    row = payloads.serialize_transaction(0, txn, paired_index=None)

    # Assert
    assert row["date"] is None
    assert payloads.serialize_date(date(1900, 1, 2)) == "1900-01-02"
    assert row["paired_index"] is None
    assert row["splits"] == [] and row["split_count"] == 0


def test_serialize_amounts_are_strings() -> None:
    """Transaction and split amounts are JSON strings, never numbers."""
    # Arrange
    txn = make_bank_transaction()

    # Act
    row = payloads.serialize_transaction(0, txn, paired_index=None)

    # Assert
    assert isinstance(row["amount"], str)
    assert all(isinstance(split["amount"], str) for split in row["splits"])


def test_serialize_excel_row_carries_txn_id() -> None:
    """An Excel row adds ``txn_id`` and ``rationale`` to the transaction payload."""
    # Arrange
    excel_splits: list[ISplit] = [ExcelSplit(category="Food", amount=Decimal("-6"))]
    txn = ExcelTransaction(
        date=date(2024, 2, 1),
        amount=Decimal("-6"),
        rationale="snack",
        splits=excel_splits,
        txn_id="G-9",
    )

    # Act
    row = payloads.serialize_excel_transaction(1, txn, paired_index=None)

    # Assert
    assert row["txn_id"] == "G-9"
    assert row["rationale"] == "snack"
    assert row["index"] == 1
    assert row["split_count"] == 1


def test_serialize_parse_stats() -> None:
    """Parse statistics serialize to the four ``parse_stats`` keys; ``None`` stays ``None``."""
    # Arrange
    stats = ParseStats(lines_read=12, transactions_parsed=3, transactions_skipped=1)
    stats.add_error("Parse error: bad date")

    # Act
    payload = payloads.serialize_parse_stats(stats)
    missing = payloads.serialize_parse_stats(None)

    # Assert
    assert payload == {
        "lines_read": 12,
        "transactions_parsed": 3,
        "transactions_skipped": 1,
        "errors": ["Parse error: bad date"],
    }
    assert missing is None


def test_serialize_category_listing_indexes_rows_and_pairs() -> None:
    """Category rows carry their index and paired index; pairs are sorted by Excel index."""
    # Arrange
    qif_names = ["Auto", "Food", "Home"]
    excel_names = ["Groceries", "Housing", "Travel"]
    mapping = {"Housing": "Home", "Groceries": "Food"}

    # Act
    listing = payloads.serialize_category_listing(qif_names, excel_names, mapping)

    # Assert
    assert listing["pairs"] == [
        {"excel_index": 0, "qif_index": 1},
        {"excel_index": 1, "qif_index": 2},
    ]
    assert listing["qif"] == [
        {"index": 0, "name": "Auto", "paired_index": None},
        {"index": 1, "name": "Food", "paired_index": 0},
        {"index": 2, "name": "Home", "paired_index": 1},
    ]
    assert listing["excel"][2] == {"index": 2, "name": "Travel", "paired_index": None}


def test_qif_category_records_keep_categories_only() -> None:
    """SD13 records hold the transaction and split categories, including for a sentinel date."""
    # Arrange
    txns = [make_bank_transaction(), QTransaction(category="Auto")]

    # Act
    records = payloads.qif_category_records(txns)

    # Assert
    assert records == [
        {"category": "", "splits": [{"category": "Food"}, {"category": "Home"}]},
        {"category": "Auto", "splits": []},
    ]
