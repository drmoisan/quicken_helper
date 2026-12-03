# quicken_helper/match_session.py
"""
MatchSession — protocol-only matching between two transaction streams.

Key points:
• No excel_rows anywhere. The Excel side must be represented as transactions.
• Both sides are coerced to the ITransaction protocol at construction via core_util.convert_value.
• Matching uses quicken_helper.matching.txn_compare.compare_txn (amount gate, date proximity, payee sim).
• Provides greedy one-to-one auto-match, manual match/unmatch, and "why not matched?" explanations.
• Keeps pairing state only in a CrossReferenceRegistry[int, int] that maps a bank index
  (position in bank_txns) to an Excel index (position in excel_txns); every view is
  derived from it on demand.

Public surface (stable):
    class MatchSession:
        def __init__(self, txns, excel_txns, *, min_score_default: int = 50) -> None
        def auto_match(self, min_score: int | None = None, *, progress: ProgressReporter = NULL_PROGRESS,
                       cancellation: CancellationToken | None = None) -> list[tuple[ITransaction, ITransaction]]
        def manual_match(self, bank_index: int, excel_index: int) -> None
        def manual_unmatch(self, bank_index: int | None = None, excel_index: int | None = None) -> None
        def nonmatch_reason(self, bank_index: int, top_n: int = 3) -> str

        # Accessors to support GUI layers:
        @property def bank_txns(self) -> list[ITransaction]
        @property def excel_txns(self) -> list[ITransaction]
        @property def pairs(self) -> list[tuple[ITransaction, ITransaction]]
        @property def unmatched_bank(self) -> list[ITransaction]
        @property def unmatched_excel(self) -> list[ITransaction]

        # Read-only, plain-data accessors (index based, JSON ready):
        def excel_index_for(self, bank_index: int) -> int | None
        def bank_index_for(self, excel_index: int) -> int | None
        def pair_indices(self) -> list[tuple[int, int]]
        def pairing_snapshot(self) -> list[dict[str, int]]

Migration notes:
• If upstream code previously passed excel_groups, adapt them to ITransaction before constructing
  this class (e.g., using an ExcelTransaction adapter). Alternatively, pass the raw objects and rely
  on core_util.convert_value(ITransaction, x) (requires _PROTOCOL_IMPLEMENTATION mapping).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import (
    Any,
    Literal,
    TypeGuard,
    cast,
)

from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.utilities.core_util import (
    convert_value as _core_convert_value,
)
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

from .cross_reference_registry import CrossReferenceRegistry
from .transaction_compare import MatchScore, compare_txn

log = logging.getLogger(__name__)

# ---------- helpers ----------


def _is_transaction(obj: Any) -> TypeGuard[ITransaction]:
    """Structural check for ITransaction."""
    # Only presence is required for Protocol narrowing; values can be None.
    required_attrs = (
        "account",
        "type",
        "date",
        "action_chk",
        "amount",
        "cleared",
        "payee",
    )
    for name in required_attrs:
        if not hasattr(obj, name):
            return False
    return True


def _coerce_txns(txns: Iterable[object]) -> list[ITransaction]:
    """Ensure all items conform to ITransaction, converting when possible."""

    out: list[ITransaction] = []
    for item in txns:
        txn = _ensure_transaction(item)
        out.append(txn)
    return out


def _ensure_transaction(item: object) -> ITransaction:
    """
    Convert ``item`` to ``ITransaction`` via ``convert_value`` and structural validation.

    Raises ``TypeError`` if the object cannot satisfy the protocol.
    """

    candidate: object | None
    try:
        candidate = convert_value(ITransaction, item)
    except Exception:
        candidate = None

    if candidate is not None and _is_transaction(candidate):
        return candidate

    if _is_transaction(item):
        return item

    raise TypeError(
        f"Expected ITransaction; got {type(item).__name__} lacking required attributes."
    )


def _sort_key_for_match(ms: MatchScore) -> tuple[float, float, float]:
    # 1) Higher score wins → negate
    score_component = -float(ms.score)

    # 2) Smaller date delta wins; None → +inf
    dd_raw = ms.features.get("date_days")
    if dd_raw is None:
        date_component = float("inf")
    elif isinstance(dd_raw, int | float):
        date_component = float(dd_raw)
    elif isinstance(dd_raw, str):
        try:
            date_component = float(int(dd_raw))
        except ValueError:
            date_component = float("inf")
    else:
        date_component = float("inf")

    # 3) Higher payee similarity wins → negate
    ps_raw = ms.features.get("payee_sim", 0.0)
    if isinstance(ps_raw, int | float):
        payee_component = -float(ps_raw)
    elif isinstance(ps_raw, str):
        try:
            payee_component = -float(ps_raw)
        except ValueError:
            payee_component = -0.0
    else:
        payee_component = -0.0

    return (score_component, date_component, payee_component)


# Legacy alias retained for tests/monkeypatching.
convert_value = _core_convert_value


# ---------- core class ----------


class MatchSession:
    """
    Manages matching between two transaction sequences (bank vs excel), both as ITransaction.

    All state is kept in terms of protocol objects and index-based selections suitable for GUI use.

    Thread safety:
        The session holds no locks. A caller must not call methods of the same
        session from two threads at once; a session is owned by at most one
        in-flight task (for example one ``TaskRunner`` task). ``auto_match``
        calls its progress reporter on the thread that runs it.
    """

    # --- construction ---

    def __init__(
        self,
        txns: Iterable[object],
        excel_txns: Iterable[object],
        *,
        min_score_default: int = 50,
    ) -> None:
        """
        Initialize the session with two sources of transactions (any runtime type).
        Both sequences will be coerced to the ITransaction protocol using convert_value.

        Args:
            txns: Bank/QIF side transactions or objects convertible to ITransaction.
            excel_txns: Excel side transactions or objects convertible to ITransaction.
            min_score_default: default threshold used by auto_match if not overridden.
        """
        log.debug(
            "Initializing MatchSession with min_score_default=%d", min_score_default
        )
        self._bank_txns: list[ITransaction] = _coerce_txns(txns)
        self._excel_txns: list[ITransaction] = _coerce_txns(excel_txns)
        log.debug(
            "Coerced %d bank and %d Excel transactions",
            len(self._bank_txns),
            len(self._excel_txns),
        )

        # The only pairing state: bank index (left) to Excel index (right). List
        # positions are used because value-equal transactions are legal.
        self._links: CrossReferenceRegistry[int, int] = CrossReferenceRegistry()

        # Default threshold for acceptance
        self._min_score_default: int = int(min_score_default)

    # --- public properties ---

    @property
    def bank_txns(self) -> list[ITransaction]:
        return self._bank_txns

    @property
    def excel_txns(self) -> list[ITransaction]:
        return self._excel_txns

    @property
    def pairs(self) -> list[tuple[ITransaction, ITransaction]]:
        """Return current pairs in bank index order.

        Returns:
            list[tuple[ITransaction, ITransaction]]: A new list of
            ``(bank_txn, excel_txn)`` tuples derived from the registry.
        """
        # Materialize each index pair as its two transactions, in bank order.
        return [
            (self._bank_txns[bi], self._excel_txns[ei])
            for bi, ei in self.pair_indices()
        ]

    @property
    def unmatched_bank(self) -> list[ITransaction]:
        """Return the bank transactions that hold no pair, in list order.

        Returns:
            list[ITransaction]: A new list of unpaired bank transactions.
        """
        # Keep each bank transaction whose index is not linked in the registry.
        return [t for i, t in enumerate(self._bank_txns) if not self._links.has_left(i)]

    @property
    def unmatched_excel(self) -> list[ITransaction]:
        """Return the Excel transactions that hold no pair, in list order.

        Returns:
            list[ITransaction]: A new list of unpaired Excel transactions.
        """
        # Keep each Excel transaction whose index is not linked in the registry.
        return [
            t for j, t in enumerate(self._excel_txns) if not self._links.has_right(j)
        ]

    # --- plain-data accessors ---

    def excel_index_for(self, bank_index: int) -> int | None:
        """Return the Excel index paired with ``bank_index``.

        Args:
            bank_index: Position in ``bank_txns``.

        Returns:
            int | None: The paired Excel index, or ``None`` when unpaired.

        Raises:
            IndexError: When ``bank_index`` is outside ``range(len(bank_txns))``.
        """
        self._assert_index(bank_index, side="bank")
        return self._links.right_of(bank_index)

    def bank_index_for(self, excel_index: int) -> int | None:
        """Return the bank index paired with ``excel_index``.

        Args:
            excel_index: Position in ``excel_txns``.

        Returns:
            int | None: The paired bank index, or ``None`` when unpaired.

        Raises:
            IndexError: When ``excel_index`` is outside ``range(len(excel_txns))``.
        """
        self._assert_index(excel_index, side="excel")
        return self._links.left_of(excel_index)

    def pair_indices(self) -> list[tuple[int, int]]:
        """Return the current pairs as index tuples sorted by bank index.

        Returns:
            list[tuple[int, int]]: A new list of ``(bank_index, excel_index)``
            tuples; mutating it does not change the session.
        """
        return sorted(self._links.snapshot())

    def pairing_snapshot(self) -> list[dict[str, int]]:
        """Return the current pairs as JSON-ready dictionaries sorted by bank index.

        Returns:
            list[dict[str, int]]: A new list of dictionaries with exactly the keys
            ``"bank_index"`` and ``"excel_index"``; mutating it does not change the
            session.
        """
        # Convert each index pair to the plain-data form used by a sidecar API.
        return [{"bank_index": bi, "excel_index": ei} for bi, ei in self.pair_indices()]

    # --- matching ---

    def auto_match(
        self,
        min_score: int | None = None,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> list[tuple[ITransaction, ITransaction]]:
        """
        Greedy one-to-one matching between bank and excel transactions using compare_txn.

        Amount equality is enforced inside compare_txn (legacy gate). Among equal-amount candidates,
        we pick the highest score, breaking ties by (closest date, highest payee similarity).

        Side effects:
            • Computes the links into a local registry, then replaces the pairing
              registry with them once, after the loop completes (manual pairs are
              discarded on success).
            • When the call raises (cancellation, a reporter error, or any other
              error), the pairing registry is unchanged, including manual pairs.

        Args:
            min_score: Optional threshold to accept a pair. Defaults to self._min_score_default.
            progress: Reporter that receives ``start`` with the bank transaction
                count, one ``advance`` per bank transaction (including one with no
                candidate or a score below the threshold), and ``finish`` exactly
                once on every exit path after ``start``.
            cancellation: Token checked after ``start`` and before each bank
                transaction; ``None`` disables cancellation.

        Returns:
            A new list of accepted (bank_txn, excel_txn) pairs in bank index order,
            equal to ``pairs`` after the call.

        Raises:
            OperationCancelledError: When ``cancellation`` is set at a check point.
        """
        threshold: int = (
            self._min_score_default if min_score is None else int(min_score)
        )
        log.info("Starting auto_match with threshold=%d", threshold)

        # Pre-index excel candidates by amount for quick filtering
        by_amount: dict[str, list[int]] = {}  # str(amount) -> list of excel indices
        for j, et in enumerate(self._excel_txns):
            by_amount.setdefault(str(et.amount), []).append(j)

        # Links are computed into a local registry and committed once after the
        # loop, so an interrupted call leaves the session's pairs unchanged.
        proposed: CrossReferenceRegistry[int, int] = CrossReferenceRegistry()
        progress.start(len(self._bank_txns), label="Matching bank transactions")
        try:
            # Walk bank transactions in order and greedily link each to its best
            # equal-amount Excel candidate that this run has not linked yet;
            # check for cancellation before each and report it afterwards.
            for bi, bt in enumerate(self._bank_txns):
                check_cancelled(cancellation)
                best_j = self._best_candidate(
                    bt, by_amount.get(str(bt.amount), []), proposed, threshold
                )
                # A bank transaction without an acceptable candidate stays unpaired.
                if best_j is not None:
                    proposed.link(bi, best_j)
                progress.advance(1)
        finally:
            progress.finish()

        self._links.replace_all(proposed.snapshot())
        log.info("Auto-match complete: %d pairs matched", len(self._links))
        return self.pairs

    def _best_candidate(
        self,
        bank_txn: ITransaction,
        candidate_ix: list[int],
        proposed: CrossReferenceRegistry[int, int],
        threshold: int,
    ) -> int | None:
        """Return the best equal-amount Excel index for ``bank_txn``, or ``None``.

        Only candidates not yet linked in ``proposed`` (the registry of the
        current ``auto_match`` run) are scored; the session registry is not
        consulted, because its prior pairs are discarded when the run succeeds.

        Args:
            bank_txn: The bank transaction to match.
            candidate_ix: Excel indices whose amount equals the bank amount.
            proposed: Links accepted so far in the current run.
            threshold: Minimum score for acceptance.

        Returns:
            int | None: The Excel index of the best candidate, or ``None`` when no
            free candidate exists or the best score is below ``threshold``.
        """
        # Keep only the candidates that this run has not linked yet.
        free_ix = [j for j in candidate_ix if not proposed.has_right(j)]
        if not free_ix:
            return None

        scored: list[tuple[MatchScore, int]] = []
        # Score each free candidate against the bank transaction.
        for j in free_ix:
            ms = compare_txn(bank_txn, self._excel_txns[j])
            scored.append((ms, j))

        # Choose best via deterministic tie-breaking
        scored.sort(key=lambda t: _sort_key_for_match(t[0]))
        best_ms, best_j = scored[0]

        # Reject the best candidate when it does not reach the acceptance threshold.
        if best_ms.score < threshold:
            return None
        return best_j

    # --- manual operations ---

    def manual_match(self, bank_index: int, excel_index: int) -> None:
        """
        Manually pair a single bank transaction with a single excel transaction.
        Overrides any existing pairing involving either index to keep one-to-one constraint.
        """
        log.debug("Manual match: bank[%d] with excel[%d]", bank_index, excel_index)
        self._assert_index(bank_index, side="bank")
        self._assert_index(excel_index, side="excel")

        # The registry evicts any pair holding either index before linking.
        self._links.link(bank_index, excel_index)

    def manual_unmatch(
        self, bank_index: int | None = None, excel_index: int | None = None
    ) -> None:
        """
        Remove an existing pairing by bank index OR excel index.

        Args:
            bank_index: bank side index to unpair (if provided)
            excel_index: excel side index to unpair (if provided)

        If both are None, this is a no-op. If both are provided, both are honored.
        """
        log.debug(
            "Manual unmatch: bank_index=%s, excel_index=%s", bank_index, excel_index
        )
        # Each supplied index is validated and unlinked independently, so both are
        # honored when both are given and neither given is a no-op.
        if bank_index is not None:
            self._assert_index(bank_index, side="bank")
            self._links.unlink_left(bank_index)

        if excel_index is not None:
            self._assert_index(excel_index, side="excel")
            self._links.unlink_right(excel_index)

    # --- explanations ---

    def nonmatch_reason(self, bank_index: int, top_n: int = 3) -> str:
        """
        Provide an explanation for why the specified bank transaction is not matched
        (or why a different excel candidate might be preferred).

        Strategy:
            • Score all currently-unmatched excel candidates with compare_txn.
            • If no equal-amount candidates, report that immediately.
            • Otherwise, present the best candidate's reasons and summarize key deltas.

        Returns:
            Human-readable explanation string.
        """
        self._assert_index(bank_index, side="bank")
        bt = self._bank_txns[bank_index]

        candidates: list[tuple[MatchScore, int]] = []
        # Score every Excel transaction that is not already paired.
        for j, et in enumerate(self._excel_txns):
            if self._links.has_right(j):
                continue
            ms = compare_txn(bt, et)
            candidates.append((ms, j))

        # Filter to equal-amount only (compare_txn returns -1000 for amount mismatch)
        equal_amount = [t for t in candidates if t[0].score > -1000]

        if not equal_amount:
            return f"No equal-amount candidates for ${bt.amount}."

        equal_amount.sort(key=lambda t: _sort_key_for_match(t[0]))
        best_ms, best_j = equal_amount[0]

        feat = best_ms.features
        parts: list[str] = []
        parts.append(f"Best candidate index {best_j} (score {best_ms.score}).")
        if feat.get("date_days") is not None:
            parts.append(f"Date Δ = {feat['date_days']} day(s)")
        payee_sim_val = cast("float", feat.get("payee_sim", 0.0))
        parts.append(f"Payee sim = {payee_sim_val:.2f}")
        parts.extend(best_ms.reasons)

        return "; ".join(parts)

    # --- safety ---

    def _assert_index(self, idx: int, *, side: Literal["bank", "excel"]) -> None:
        """Validate that ``idx`` is a position in the list named by ``side``.

        Args:
            idx: Index to validate.
            side: ``"bank"`` for ``bank_txns`` or ``"excel"`` for ``excel_txns``;
                it also selects the message prefix.

        Returns:
            None.

        Raises:
            IndexError: ``<side>_index out of range: <idx>`` when ``idx`` is outside
                ``range(len(<list>))``.
        """
        size = len(self._bank_txns) if side == "bank" else len(self._excel_txns)
        if not (0 <= idx < size):
            raise IndexError(f"{side}_index out of range: {idx}")
