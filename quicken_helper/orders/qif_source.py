"""The QIF implementation of ``TransactionSource``.

``QifTransactionSource.from_path`` loads a QIF file through the existing QIF
loader; ``from_transactions`` wraps transactions that are already loaded (the
sidecar path). Both map each ``ITransaction`` to a ``SourceTransaction`` with an
occurrence ordinal per identical field tuple. The QIF parser is not changed: a
text that yields no transaction because it has no ``!Account`` block is reported
as the ``no_account_block`` error.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

from quicken_helper.controllers import qif_loader
from quicken_helper.controllers.transfer_guard import holds_transfer
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.orders.transactions import (
    SourceTransaction,
    TransactionLoad,
    transaction_key,
)
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
)

__all__ = ["NO_ACCOUNT_BLOCK_ERROR", "QifTransactionSource"]

NO_ACCOUNT_BLOCK_ERROR = (
    "no_account_block: the QIF text holds no !Account block before its !Type register"
)
_SENTINEL_DATE = date(1900, 1, 1)

# A loader returns the raw transactions, the number of lines read, and the load errors.
type _RawLoad = tuple[Sequence[ITransaction], int, tuple[str, ...]]
type _Loader = Callable[[ProgressReporter, CancellationToken | None], _RawLoad]


class QifTransactionSource:
    """A ``TransactionSource`` over QIF transactions.

    Construct it through ``from_path`` (reads a file on each ``read``) or
    ``from_transactions`` (wraps loaded transactions). ``read`` maps every
    transaction, in source order, to a ``SourceTransaction``.

    Attributes:
        _loader: The callable that produces the raw transactions for ``read``.
    """

    def __init__(self, loader: _Loader) -> None:
        """Create a source over a raw-load callable.

        Args:
            loader: Returns the raw transactions, lines read, and errors.
        """
        self._loader = loader

    @classmethod
    def from_path(cls, path: Path, encoding: str = "utf-8") -> QifTransactionSource:
        """Return a source that loads ``path`` with ``load_transactions_with_stats``.

        Args:
            path: The QIF file path.
            encoding: The text encoding of the file.

        Returns:
            The source; the file is read on each ``read``.
        """

        def load(
            progress: ProgressReporter, cancellation: CancellationToken | None
        ) -> _RawLoad:
            """Load the file and return its transactions, line count, and errors."""
            txns, stats = qif_loader.load_transactions_with_stats(
                path, encoding, progress=progress, cancellation=cancellation
            )
            return txns, stats.lines_read, tuple(stats.errors)

        return cls(load)

    @classmethod
    def from_transactions(
        cls, txns: Sequence[ITransaction], *, lines_read: int
    ) -> QifTransactionSource:
        """Return a source over already-loaded transactions.

        Args:
            txns: The loaded transactions in source order.
            lines_read: The number of lines of the loaded QIF text.

        Returns:
            The source.
        """
        loaded = tuple(txns)

        def load(
            progress: ProgressReporter, cancellation: CancellationToken | None
        ) -> _RawLoad:
            """Return the wrapped transactions; no I/O and no progress calls."""
            return loaded, lines_read, ()

        return cls(load)

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> TransactionLoad:
        """Load and map the transactions.

        Args:
            progress: Reporter forwarded to the file loader.
            cancellation: Token forwarded to the file loader.

        Returns:
            The mapped transactions and errors; ``errors`` also carries
            ``NO_ACCOUNT_BLOCK_ERROR`` when lines were read and no transaction
            was produced.
        """
        raw, lines_read, errors = self._loader(progress, cancellation)
        transactions = _map_transactions(raw)
        # A non-empty text that produced nothing lacks the account block the
        # parser needs; an empty text is simply empty.
        if lines_read > 0 and not transactions:
            errors = (*errors, NO_ACCOUNT_BLOCK_ERROR)
        return TransactionLoad(transactions=transactions, errors=errors)


def _map_transactions(txns: Sequence[ITransaction]) -> tuple[SourceTransaction, ...]:
    """Map raw transactions to ``SourceTransaction`` values with ordinals.

    Args:
        txns: Raw transactions in source order.

    Returns:
        The mapped transactions in the same order.
    """
    seen: dict[tuple[str, str, date | None, Decimal, str, str], int] = {}
    mapped: list[SourceTransaction] = []
    # Assign each identical six-field tuple its occurrence ordinal in source order.
    for txn in txns:
        txn_date = None if txn.date == _SENTINEL_DATE else txn.date
        fields = (
            txn.account.name,
            txn.account.type,
            txn_date,
            txn.amount,
            txn.payee,
            txn.action_chk,
        )
        identity = (
            fields[0].strip(),
            fields[1].strip(),
            txn_date,
            txn.amount.normalize(),
            fields[4].strip(),
            fields[5].strip(),
        )
        ordinal = seen.get(identity, 0)
        seen[identity] = ordinal + 1
        mapped.append(
            SourceTransaction(
                key=transaction_key(*fields, ordinal),
                account=txn.account.name,
                account_type=txn.account.type,
                date=txn_date,
                amount=txn.amount,
                payee=txn.payee,
                check_number=txn.action_chk,
                is_transfer=holds_transfer(txn),
            )
        )
    return tuple(mapped)
