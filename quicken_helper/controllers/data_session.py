# quicken_helper/controllers/data_session.py
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from quicken_helper.controllers import match_excel as mex
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.qif_loader import load_transactions_with_stats
from quicken_helper.data_model.excel import (
    ExcelRow,
    ExcelTransaction,
    ExcelTxnGroup,
    map_group_to_excel_txn,
)
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
)

log = logging.getLogger(__name__)


def _empty_txn_list() -> list[ITransaction]:
    return []


def _empty_excel_row_list() -> list[ExcelRow]:
    return []


def _empty_excel_group_list() -> list[ExcelTxnGroup]:
    return []


def _empty_excel_txn_list() -> list[ExcelTransaction]:
    return []


@dataclass
class DataSession:
    """
    Centralizes file loading and in-memory data for GUI tabs.

    Responsibilities:
    • Load and memoize QIF transactions once per path.
    • Load and memoize Excel rows/groups and expose Excel-side transactions.
    • Provide lightweight invalidation when file paths change.

    Progress and cancellation:
    • ``load_qif`` and ``load_excel`` accept an optional ``progress`` reporter and
      ``cancellation`` token and forward both to their loaders.
    • A cache hit (same path and a non-empty cached list) makes no reporter call,
      does not check the token, and returns the cached list.
    • Fields are committed only after a load returns; when a load raises
      (including ``OperationCancelledError``), every field keeps its value from
      before the call.

    Thread safety:
    • The session holds no locks. A caller must not call methods of the same
      session from two threads at once; a session is owned by at most one
      in-flight task (for example one ``TaskRunner`` task).
    """

    qif_path: Path | None = None
    qif_txns: list[ITransaction] = field(default_factory=_empty_txn_list)
    qif_stats: ParseStats | None = None

    excel_path: Path | None = None
    excel_rows: list[ExcelRow] = field(default_factory=_empty_excel_row_list)
    excel_groups: list[ExcelTxnGroup] = field(default_factory=_empty_excel_group_list)
    excel_txns: list[ExcelTransaction] = field(default_factory=_empty_excel_txn_list)

    def load_qif(
        self,
        path: Path,
        *,
        encoding: str = "utf-8",
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> list[ITransaction]:
        """Load the QIF transactions of ``path``, reusing the cached list on a hit.

        Args:
            path: Path to the QIF file; a ``str`` is coerced to ``Path``.
            encoding: Text encoding passed to the loader.
            progress: Reporter forwarded to ``load_transactions_with_stats``.
            cancellation: Token forwarded to ``load_transactions_with_stats``;
                ``None`` disables cancellation.

        Returns:
            list[ITransaction]: The stored transaction list.

        Raises:
            OperationCancelledError: When the load is cancelled; the session
                fields keep their previous values.

        Side effects:
            On a load, sets ``qif_txns``, ``qif_path``, and ``qif_stats`` after the
            loader returns; a parse error is committed as an empty list with its
            statistics, as before.
        """
        path = Path(path)
        # Reload when the path changed or the cached list is empty; otherwise the
        # cached list is returned without a reporter call or a token check.
        if self.qif_path != path or not self.qif_txns:
            log.info("Loading QIF: %s", path)
            txns, stats = load_transactions_with_stats(
                path, encoding=encoding, progress=progress, cancellation=cancellation
            )
            self.qif_txns = txns
            self.qif_path = path
            self.qif_stats = stats
            log.debug("Loaded %d transactions from %s", len(self.qif_txns), path)
        else:
            log.debug(
                "Reusing cached QIF transactions for %s (%d txns)",
                path,
                len(self.qif_txns),
            )
        return self.qif_txns

    def load_excel(
        self,
        path: Path,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> list[ExcelTransaction]:
        """Load the Excel transactions of ``path``, reusing the cached list on a hit.

        Args:
            path: Path to the workbook; a ``str`` is coerced to ``Path``.
            progress: Reporter forwarded to ``match_excel.load_excel_rows``.
            cancellation: Token forwarded to ``match_excel.load_excel_rows``;
                ``None`` disables cancellation.

        Returns:
            list[ExcelTransaction]: The stored Excel transaction list.

        Raises:
            OperationCancelledError: When the load is cancelled.
            ValueError: When the sheet lacks a required column.

        Side effects:
            On a load, sets ``excel_path``, ``excel_rows``, ``excel_groups``, and
            ``excel_txns`` only after rows, groups, and transactions are built;
            when any step raises, every field keeps its previous value.
        """
        path = Path(path)
        # Reload when the path changed or the cached list is empty; otherwise the
        # cached list is returned without a reporter call or a token check.
        if self.excel_path != path or not self.excel_txns:
            log.info("Loading Excel: %s", path)
            rows = mex.load_excel_rows(
                path, progress=progress, cancellation=cancellation
            )
            groups = mex.group_excel_rows(rows)
            # Map each group to its Excel-side transaction, in group order.
            txns = [map_group_to_excel_txn(g) for g in groups]
            self.excel_path = path
            self.excel_rows = rows
            self.excel_groups = groups
            self.excel_txns = txns
            log.debug(
                "Loaded %d rows → %d groups → %d txns",
                len(rows),
                len(groups),
                len(txns),
            )
        else:
            log.debug(
                "Reusing cached Excel data for %s (%d txns)", path, len(self.excel_txns)
            )
        return self.excel_txns
