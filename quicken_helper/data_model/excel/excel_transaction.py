# quicken_helper/data_model/excel/excel_transaction.py
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from quicken_helper.utilities import to_decimal

from ..interfaces import (
    EnumClearedStatus,
    IComparable,
    IEquatable,
    ISplit,
    IToDict,
    ITransaction,
)
from ..q_wrapper import QAccount, QSecurity, QTransaction
from .excel_row import ExcelRow
from .excel_split import ExcelSplit
from .excel_txn_group import ExcelTxnGroup

# region Disabled
# --------------------------- Concrete adapters ---------------------------
# @total_ordering
# @dataclass
# class ExcelTransaction:
#     """Adapter exposing an Excel group as a single ITransaction."""

#     id: str
#     date: date
#     amount: Decimal
#     account: QAccount = field(default_factory=QAccount)
#     type: QifHeader = field(default_factory=lambda: QifHeader(""))
#     payee: str = ""
#     memo: str = ""
#     # When splits exist, parent category is typically empty in QIF semantics.
#     category: str = ""
#     # Use default_factory to avoid dataclass complaints about enum defaults.
#     cleared: EnumClearedStatus = field(
#         default_factory=lambda: EnumClearedStatus.UNKNOWN
#     )
#     splits: Optional[List[ISplit]] = None
#     action: Optional[str] = None  # Usually None for Excel-originated txns

#     # Add missing attributes for protocol compliance
#     action_chk: Optional[str] = None
#     tag: str = ""
#     security: Optional[str] = None

#     # Add missing methods for protocol compliance
#     @property
#     def is_valid(self) -> bool:
#         # Implement your own validation logic as needed
#         return True

#     @property
#     def security_exists(self) -> bool:
#         return self.security is not None and self.security != ""

#     @property
#     def splits_exist(self) -> bool:
#         return bool(self.splits)

#     def emit_category(self) -> str:
#         """Emit the transaction's category for export."""
#         raise NotImplementedError("ExcelTransaction does not support QIF export")

#     def emit_qif(self) -> str:
#         """Emit the transaction in QIF format (stub implementation)."""
#         raise NotImplementedError("ExcelTransaction does not support QIF export")

#     def __lt__(self, other: object) -> bool:
#         if not isinstance(other, ITransaction):
#             return NotImplemented
#         return (self.date, self.amount, self.payee) < (other.date, other.amount, other.payee)

#     def __eq__(self, other:object) -> bool:
#         if not isinstance(other, ITransaction):
#             return NotImplemented
#         return (self.date, self.amount, self.payee) == (other.date, other.amount, other.payee)


# if TYPE_CHECKING:
#     _is_i_transaction: type[ITransaction] = ExcelTransaction


# ------------------------------ Mapper ----------------------------------
# endregion Disabled


@dataclass
class ExcelTransaction(QTransaction):
    """Excel-side transaction built from one Excel transaction group.

    Purpose:
        Represent one group of Excel rows (one ``TxnID``) as a single
        ``QTransaction`` so it can be matched against bank transactions.

    Responsibilities:
        Adds the Excel rationale text and the source group identifier to the
        QIF transaction fields. It performs no I/O; instances are built by
        ``map_group_to_excel_txn``.

    Invariants:
        Equality is the dataclass-generated field comparison, which excludes
        ``txn_id``; the explicit ``__hash__`` also excludes it, so equality and
        hashing stay consistent.

    Attributes:
        rationale: Rationale text of a single-row group; ``""`` otherwise.
        txn_id: Identifier of the source Excel group (``ExcelTxnGroup.gid``,
            the ``TxnID`` column). It is declared with ``compare=False`` so
            that value-equal transactions from different groups stay equal,
            as before the field existed, and it is not part of ``to_dict()``.
    """

    rationale: str = ""
    txn_id: str = field(default="", compare=False)

    def __hash__(self) -> int:
        """Return a hash over the compared fields, excluding ``txn_id``.

        Returns:
            int: Hash of the account, type, date, payee, amount, memo,
            category, rationale, tag, and sorted splits.
        """
        # Required if you want to use instances in sets/dicts and keep it consistent with __eq__
        return hash(
            (
                self.account,
                self.type,
                self.date,
                self.payee,
                self.amount,
                self.memo,
                self.category,
                self.rationale,
                self.tag,
                tuple(sorted(self.splits)),
            )
        )


if TYPE_CHECKING:
    _is_i_transaction: type[ITransaction] = ExcelTransaction
    _is_icomparable: type[IComparable] = ExcelTransaction
    _is_iquatable: type[IEquatable] = ExcelTransaction
    _is_idict: type[IToDict] = ExcelTransaction


_MISSING_DATE = date(1900, 1, 1)
_MISSING_SECURITY = QSecurity("", Decimal(0), Decimal(0), Decimal(0), Decimal(0))


def map_group_to_excel_txn(group: ExcelTxnGroup) -> ExcelTransaction:
    """
    Convert an ExcelTxnGroup (with one or more ExcelRow items) into a single ITransaction.

    Mapping rules:
      • txn_id  ← group.gid
      • date    ← group.date
      • amount  ← group.total_amount (coerced to Decimal)
      • payee   ← first non-empty row.item (fallback: "")
      • memo    ← unique row.rationale values joined with "; " (fallback: "")
      • splits  ← one ExcelSplit per row: {category=row.category, memo=row.item or row.rationale, amount=row.amount}
      • category (parent) left blank when splits present (typical QIF behavior).
      • cleared ← EnumClearedStatus.UNKNOWN
      • action  ← None (Excel groups generally have no investment action)
    """

    rows: Sequence[ExcelRow] = getattr(group, "rows", ()) or ()
    if not rows:
        raise ValueError("ExcelTxnGroup must contain at least one ExcelRow")
    elif len(rows) == 1:
        return build_transaction_no_splits(group, rows[0])
    else:
        return build_transaction_with_splits(group, rows)


def build_transaction_no_splits(
    group: ExcelTxnGroup, row: ExcelRow
) -> ExcelTransaction:
    """Build a transaction without splits from a single-row Excel group.

    The group supplies the amount, date, and ``txn_id``; the row supplies the
    text fields, account, cleared status, and security values that differ
    from a blank row.

    Args:
        group: The Excel transaction group; its ``gid`` becomes ``txn_id``.
        row: The group's only row.

    Returns:
        ExcelTransaction: A new transaction with no splits.

    Raises:
        ValueError: When ``row.cleared`` holds an unknown status character.
    """
    txn = ExcelTransaction()

    txn.amount = group.total_amount
    txn.date = group.date
    txn.txn_id = group.gid

    defaults: ExcelRow = ExcelRow("", _MISSING_DATE, Decimal(0), "")

    # Mapping of ExcelRow attributes to QTransaction attributes
    _MAP: dict[str, str] = {
        "category": "category",
        "action_chk": "action_chk",
        "payee": "payee",
        "memo": "memo",
        "rationale": "rationale",
        "tag": "tag",
    }

    # Copy each mapped row field onto the transaction, skipping values that
    # equal a blank row so the transaction keeps its own defaults for them.
    for kvp in _MAP.items():
        if getattr(row, kvp[0]) != getattr(defaults, kvp[0]):
            setattr(txn, kvp[1], getattr(row, kvp[0]))

    # An empty account name keeps the default account object.
    if row.account:
        txn.account = QAccount(name=row.account)

    # An empty cleared cell keeps the default (unknown) cleared status.
    if row.cleared:
        txn.cleared = EnumClearedStatus.from_char(row.cleared)

    map_security_attributes(row, txn, defaults)

    return txn


def extract_string_field_from_rows(rows: Sequence[ExcelRow], field_name: str) -> str:
    """Join the distinct non-empty values of one text field across rows.

    Args:
        rows: Rows of one Excel transaction group, in row order.
        field_name: Name of the ``ExcelRow`` text field to read.

    Returns:
        str: The distinct stripped non-empty values joined with ``" | "`` in
        first-seen row order, or ``""`` when no row has a value.
    """
    # Collect each stripped non-empty value once, keyed in first-seen row order;
    # a dict keeps insertion order, so the result does not depend on hashing.
    values = dict.fromkeys(
        val for r in rows if (val := getattr(r, field_name, "").strip())
    )
    return " | ".join(values)


def extract_decimal_max_from_rows(rows: Sequence[ExcelRow], field_name: str) -> Decimal:
    """Extract unique non-empty values of a specified field from a list of ExcelRow objects."""
    values = list(
        [val for r in rows if (val := to_decimal(getattr(r, field_name, Decimal(0))))]
    )
    return max(values, default=Decimal(0))


def build_transaction_with_splits(
    group: ExcelTxnGroup, rows: Sequence[ExcelRow]
) -> ExcelTransaction:
    """Build a transaction with one split per row from a multi-row Excel group.

    The group supplies the amount, date, and ``txn_id``; the payee and action
    are the distinct row values joined in first-seen order; each row becomes
    one split; the security values are the per-field maximum across rows.

    Args:
        group: The Excel transaction group; its ``gid`` becomes ``txn_id`` and
            its ``rows`` become the splits.
        rows: The group's rows, used for the joined text fields and the
            security values.

    Returns:
        ExcelTransaction: A new transaction holding the splits.
    """
    txn = ExcelTransaction()
    txn.amount = group.total_amount
    txn.date = group.date
    txn.txn_id = group.gid

    defaults: ExcelRow = ExcelRow("", _MISSING_DATE, Decimal(0), "")

    _MAP: dict[str, str] = {
        "action_chk": "action_chk",
        "payee": "payee",
    }

    # Join the distinct values of each mapped text field across the rows and
    # set it only when non-blank, so the transaction keeps its defaults.
    for kvp in _MAP.items():
        val = extract_string_field_from_rows(rows, kvp[0])
        if val != getattr(defaults, kvp[0]):
            setattr(txn, kvp[1], val)

    # Splits: one per row, in row order. A row's own memo is preferred over its
    # rationale for the split memo; a blank category or memo keeps the split
    # default.
    split_list: list[ISplit] = []
    for r in group.rows:
        split: ExcelSplit = ExcelSplit()
        if r.category and r.category != defaults.category:
            split.category = r.category
        if r.memo and r.memo != defaults.memo:
            split.memo = r.memo
        elif r.rationale and r.rationale != defaults.rationale:
            split.memo = r.rationale
        split.amount = r.amount
        split_list.append(split)

    txn.splits = split_list

    sec = get_security_max(rows, defaults)
    # Attach a security only when some row carried a non-default security value.
    if sec != _MISSING_SECURITY:
        txn.security = sec
    return txn


_SECURITY_MAP: dict[str, str] = {
    "price": "price",
    "quantity": "quantity",
    "commission": "commission",
    "transfer_amount": "transfer_amount",
}


def get_security_max(rows: Sequence[ExcelRow], defaults: ExcelRow):
    """Get the maximum security value from a list of ExcelRow objects."""
    if any(
        getattr(row, k) != getattr(defaults, k)
        for k in _SECURITY_MAP.keys()
        for row in rows
    ):
        sec = QSecurity()
        for kvp in _SECURITY_MAP.items():
            val = extract_decimal_max_from_rows(rows, kvp[0])
            if val != getattr(defaults, kvp[0]):
                setattr(sec, kvp[1], val)
        return sec
    return _MISSING_SECURITY


def map_security_attributes(row: ExcelRow, txn: QTransaction, defaults: ExcelRow):
    if any(getattr(row, k) != getattr(defaults, k) for k in _SECURITY_MAP.keys()):
        sec = QSecurity()
        for kvp in _SECURITY_MAP.items():
            if getattr(row, kvp[0]) != getattr(defaults, kvp[0]):
                setattr(sec, kvp[1], getattr(row, kvp[0]))
        txn.security = sec
