# quicken_helper/controllers/qif_loader.py
from __future__ import annotations

from collections.abc import Mapping

# --- ADD near the top of the file (after existing imports) ---
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.data_model import IQuickenFile

# Protocols (structural typing) and enums
from quicken_helper.data_model.interfaces import (
    IAccount,
    IHeader,
    ITransaction,
)
from quicken_helper.data_model.qif_parsers_emitters.qif_file_parser_emitter import (
    QifFileParserEmitter,
)

# Re-use your established transaction parser (handles splits etc.)
from quicken_helper.utilities.core_util import open_for_read
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    OperationCancelledError,
    ProgressReporter,
)


@dataclass
class UnifiedQifProtocol:
    transactions: list[ITransaction]
    accounts: list[IAccount]
    headers: list[IHeader]
    other_sections: Mapping[str, Any]  # keep whatever structure you already use


# --------------------------
# Unified, robust QIF loader
# --------------------------
def parse_qif_unified_protocol(
    path: Path,
    encoding: str = "utf-8",
    *,
    progress: ProgressReporter = NULL_PROGRESS,
    cancellation: CancellationToken | None = None,
) -> IQuickenFile:
    """
    Unified QIF loader.
    - Transactions: delegated to parse_qif (your current canonical parser).
    - Lists (Accounts, Categories, Memorized, Securities, Class/Business, Payees): parsed here,
      tolerant to format variants; unknown sections are preserved in other_sections.

    Args:
        path: Path to the QIF file.
        encoding: Text encoding (default UTF-8).
        progress: Reporter passed to the parser; it receives ``start`` with the
            transaction entry count, one ``advance`` per entry, and ``finish``.
        cancellation: Token passed to the parser and checked before each
            transaction entry; ``None`` disables cancellation. The file read
            itself is not interruptible.

    Returns:
        IQuickenFile: The parsed file.

    Raises:
        OperationCancelledError: When ``cancellation`` is set at a check point.
    """
    with open_for_read(
        path=path, binary=False, encoding=encoding, errors="replace"
    ) as f:
        text = f.read()
    parser = QifFileParserEmitter(progress=progress, cancellation=cancellation)
    quicken_file = parser.parse(text)
    return quicken_file


def load_transactions_protocol(
    path: Path, encoding: str = "utf-8"
) -> list[ITransaction]:
    """
    Return transactions adapted to the ITransaction/ISplit interfaces.
    Delegates parsing to parse_qif(...) and adapts each dict record.
    """
    transactions = parse_qif_unified_protocol(path, encoding=encoding).transactions
    return transactions
    # raw = open_and_parse_qif(path, encoding=encoding)
    # return [_adapt_txn(rec) for rec in raw]


def load_transactions_with_stats(
    path: Path,
    encoding: str = "utf-8",
    *,
    progress: ProgressReporter = NULL_PROGRESS,
    cancellation: CancellationToken | None = None,
) -> tuple[list[ITransaction], ParseStats]:
    """
    Load transactions and return parse statistics.

    This function loads transactions from a QIF file and provides detailed
    statistics about the parsing operation, useful for diagnostics and
    error reporting.

    Args:
        path: Path to QIF file
        encoding: Text encoding (default UTF-8)
        progress: Reporter forwarded to ``parse_qif_unified_protocol``.
        cancellation: Token forwarded to ``parse_qif_unified_protocol``;
            ``None`` disables cancellation.

    Raises:
        OperationCancelledError: Re-raised when the parse observes a cancelled
            token; it is not converted into a ``ParseStats`` error. Every other
            exception, including one raised by ``progress``, is converted into
            a ``ParseStats`` error with an empty transaction list.

    Returns:
        Tuple of (transactions, stats) where:
        - transactions: List of parsed ITransaction objects
        - stats: ParseStats with the following fields:
            - lines_read: Number of lines in the input file
            - transactions_parsed: Number of transactions successfully parsed
            - transactions_skipped: Number of transactions skipped (not implemented yet)
            - errors: List of error messages (up to 5), empty if no errors
            - has_errors: Boolean property indicating if errors occurred
            - success_rate: Float percentage of successful parses
    """
    stats = ParseStats()

    try:
        # Read file and count lines
        with open_for_read(
            path=path, binary=False, encoding=encoding, errors="replace"
        ) as f:
            text = f.read()
            stats.lines_read = len(text.splitlines())

        # Parse the file using the same method as load_transactions_protocol
        quicken_file = parse_qif_unified_protocol(
            path, encoding=encoding, progress=progress, cancellation=cancellation
        )
        transactions = quicken_file.transactions

        # Update stats
        stats.transactions_parsed = len(transactions)

    # A cancellation is a caller request, not a parse failure, so it propagates;
    # it must be matched before the broad handler that records parse errors.
    except OperationCancelledError:
        raise
    except Exception as e:
        stats.add_error(f"Parse error: {e}")
        transactions = []

    return transactions, stats


# --------------------------------------
# Internal helpers for non-transactional
# --------------------------------------
# Known section headers (seen in the wild, plus tolerant synonyms)
_SECTION_NORMALIZE = {
    "!account": "Account",
    "!type:cat": "Category",
    "!type:category": "Category",
    "!type:memorized": "Memorized",
    "!type:memorized payee": "Memorized",
    "!type:security": "Security",
    "!type:class": "Class",  # business/class list
    "!type:payee": "Payee",
}

# A minimal single-char → key map per section family.
# Unrecognized letters are placed under 'raw'.
_FIELD_MAP = {
    "Account": {
        "N": "name",
        "D": "description",
        "T": "type",
        "L": "limit",  # not standard everywhere; store if present
    },
    "Category": {
        "N": "name",
        "D": "description",
        # Flags: lines that appear without values (e.g., E, I) become booleans.
        "E": ("flag", "expense"),
        "I": ("flag", "income"),
        "T": "tax_line",  # sometimes used for tax line info
        "B": "budget",  # if present, keep the value as-is
    },
    "Memorized": {
        "N": "name",
        "M": "memo",
        "T": "type",  # type of txn (payment, deposit, etc.)
        "A": "address",  # can repeat; we’ll join lines
        "L": "category",
    },
    "Security": {
        "N": "name",
        "S": "symbol",
        "T": "type",
        "D": "description",
    },
    "Class": {
        "N": "name",
        "D": "description",
    },
    "Payee": {
        "N": "name",
        "A": "address",
        "M": "memo",
    },
}
