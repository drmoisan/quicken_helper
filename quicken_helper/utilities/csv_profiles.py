# quicken_helper/utilities/csv_profiles.py
"""Quicken CSV import profiles for Windows and Mac.

Each writer turns legacy transaction records (``dict[str, Any]`` with keys such
as ``date``, ``payee``, ``amount``, ``category``, ``account``, ``tag``, and
``memo``) into the column layout that the Quicken edition imports. The writers
open the output path themselves and overwrite any existing file.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

WIN_HEADERS = [
    "Date",
    "Payee",
    "FI Payee",
    "Amount",
    "Debit/Credit",
    "Category",
    "Account",
    "Tag",
    "Memo",
    "Chknum",
]
MAC_HEADERS = [
    "Date",
    "Description",
    "Original Description",
    "Amount",
    "Transaction Type",
    "Category",
    "Account Name",
    "Labels",
    "Notes",
]


def write_csv_quicken_windows(txns: list[dict[str, Any]], out_path: Path) -> None:
    """Write records as a Quicken for Windows CSV import file.

    The amount is written as trimmed text with its sign; the ``Tag`` column
    holds the record's ``tag`` (empty when absent), and line breaks in the memo
    are flattened to spaces.

    Args:
        txns: Legacy transaction records, written in order.
        out_path: The CSV file to write (UTF-8, overwritten).

    Returns:
        None.
    """
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(WIN_HEADERS)
        # Write one row per record in the column order of WIN_HEADERS.
        for t in txns:
            amt = str(t.get("amount", "")).strip()
            memo = str(t.get("memo", "")).replace("\r", "").replace("\n", " ")
            row = [
                t.get("date", ""),
                t.get("payee", ""),
                "",
                amt,
                "",
                t.get("category", ""),
                t.get("account", ""),
                t.get("tag", ""),
                memo,
                t.get("checknum", ""),
            ]
            w.writerow(row)


def write_csv_quicken_mac(txns: list[dict[str, Any]], out_path: Path) -> None:
    """Write records as a Quicken for Mac CSV import file.

    The amount is written as an absolute value with two decimals and a
    ``debit`` or ``credit`` transaction type; an amount that is not a number
    is written as a ``0.00`` credit. The ``Labels`` column holds the record's
    ``tag`` (empty when absent), and line breaks in the memo are flattened.

    Args:
        txns: Legacy transaction records, written in order.
        out_path: The CSV file to write (UTF-8, overwritten).

    Returns:
        None.
    """
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(MAC_HEADERS)
        # Write one row per record in the column order of MAC_HEADERS.
        for t in txns:
            amt_str = str(t.get("amount", "")).strip()
            # An amount that float() cannot read is treated as zero so the row
            # is still written; thousands separators are removed first.
            try:
                val = float(amt_str.replace(",", ""))
            except ValueError:
                val = 0.0
            txn_type = "credit" if val >= 0 else "debit"
            amt_abs = f"{abs(val):.2f}"
            notes = str(t.get("memo", "")).replace("\r", "").replace("\n", " ")
            row = [
                t.get("date", ""),
                t.get("payee", ""),
                t.get("payee", ""),
                amt_abs,
                txn_type,
                t.get("category", ""),
                t.get("account", ""),
                t.get("tag", ""),
                notes,
            ]
            w.writerow(row)
