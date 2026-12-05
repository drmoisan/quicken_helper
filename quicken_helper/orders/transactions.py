"""Bank transactions as seen by order matching, and their stable keys.

``SourceTransaction`` is the matcher's view of one bank or card transaction.
``TransactionSource`` is the protocol of a transaction loader, and
``transaction_key`` derives a content key from the transaction fields plus an
occurrence ordinal, because QIF transactions carry no identifier.

This module is pure: it imports no I/O, storage, or sidecar module.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
)

__all__ = [
    "SourceTransaction",
    "TransactionLoad",
    "TransactionSource",
    "transaction_key",
]

_UNIT_SEPARATOR = "\x1f"


@dataclass(frozen=True, kw_only=True)
class SourceTransaction:
    """One loaded bank or card transaction.

    Attributes:
        key: The ``transaction_key`` of the transaction.
        account: Account name.
        account_type: Account type such as ``Bank`` or ``CCard``.
        date: Transaction date, or ``None`` for an undated transaction.
        amount: Signed amount as written in the source.
        payee: Payee text.
        check_number: Check number or action text.
        is_transfer: ``True`` when the transaction or a split is a transfer.
    """

    key: str
    account: str
    account_type: str
    date: date | None
    amount: Decimal
    payee: str
    check_number: str
    is_transfer: bool


@dataclass(frozen=True, kw_only=True)
class TransactionLoad:
    """The result of one transaction source read.

    Attributes:
        transactions: The loaded transactions in source order.
        errors: Load error messages; empty when the load had no error.
    """

    transactions: tuple[SourceTransaction, ...]
    errors: tuple[str, ...]


class TransactionSource(Protocol):
    """A loader of bank transactions for order matching."""

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TransactionLoad:
        """Load the source's transactions.

        Args:
            progress: Reporter of the load.
            cancellation: Token checked by the load; ``None`` disables it.

        Returns:
            The loaded transactions and load errors.
        """
        ...


def transaction_key(
    account: str,
    account_type: str,
    txn_date: date | None,
    amount: Decimal,
    payee: str,
    check_number: str,
    ordinal: int,
) -> str:
    """Return the content key of one transaction.

    The key is the lowercase hexadecimal SHA-256 of the UTF-8 bytes of the
    fields joined by the unit separator, in argument order. Text fields are
    stripped, the date is ISO text (empty for ``None``), and the amount is
    normalized so that ``-12.50`` and ``-12.5`` give one key.

    Args:
        account: Account name.
        account_type: Account type.
        txn_date: Transaction date or ``None``.
        amount: Signed amount.
        payee: Payee text.
        check_number: Check number text.
        ordinal: Zero-based occurrence index of the same six-field tuple in one
            load, in source order.

    Returns:
        A 64-character lowercase hexadecimal key.
    """
    parts = (
        account.strip(),
        account_type.strip(),
        "" if txn_date is None else txn_date.isoformat(),
        format(amount.normalize(), "f"),
        payee.strip(),
        check_number.strip(),
        str(ordinal),
    )
    return hashlib.sha256(_UNIT_SEPARATOR.join(parts).encode("utf-8")).hexdigest()
