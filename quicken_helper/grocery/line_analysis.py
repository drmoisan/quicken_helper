"""Per-order classification and line building of the grocery analysis.

``OrderAnalyzer`` turns the items of one order into stored lines: it reuses a
stored line of the current list version or classifies the item (deposit
pattern, then list, then judgment), resolves deposits, prices a necessary
item through the baseline chain, and partitions the line total. A stored line
is not reused when it belongs to another transaction key, when it is a
low-confidence judgment, or when it is a deposit whose order has a
non-deposit item that is analyzed again. It is pure
application logic over injected ports and was split from ``analysis.py`` to
keep both modules small.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from quicken_helper.grocery.baseline import (
    BaselineResolver,
    baseline_query,
    necessary_buckets,
)
from quicken_helper.grocery.buckets import (
    ResolvedClass,
    SequenceItem,
    deposit_line,
    discretionary_line,
    estimated_line,
    inherit_deposit_classes,
)
from quicken_helper.grocery.lists import map_generic_name, match_description
from quicken_helper.grocery.model import (
    FLAG_LOW_CONFIDENCE,
    FLAG_ORPHAN_DEPOSIT,
    REASON_SIZE_UNPARSED,
    REVIEW_FLAG,
    BaselinePrice,
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryItem,
    GroceryLine,
    GroceryLists,
    JudgmentRequest,
    ListEntry,
)
from quicken_helper.grocery.normalize import is_deposit, normalize_description
from quicken_helper.grocery.ports import GroceryJudge, GroceryRepository
from quicken_helper.grocery.units import pack_in_baseline_units

__all__ = ["OrderAnalyzer", "orders_of"]


@dataclass(frozen=True, kw_only=True)
class _Candidate:
    """One item on its way to a line.

    Attributes:
        item: The source item.
        actual: Its line total.
        normalized: Its normalized description.
        stored: The reused stored line, or ``None`` for an item analyzed now.
        is_deposit: ``True`` for a deposit line.
        classification: Own class of a non-deposit item.
        class_source: Own source tag of a non-deposit item.
        entry: The matched list entry, if any.
        low_confidence: ``True`` when the judgment needs review.
    """

    item: GroceryItem
    actual: Decimal
    normalized: str = ""
    stored: GroceryLine | None = None
    is_deposit: bool = False
    classification: GroceryClass | None = None
    class_source: ClassSource | None = None
    entry: ListEntry | None = None
    low_confidence: bool = False


class OrderAnalyzer:
    """Builds the lines of one order.

    Purpose: the per-item part of the analysis, FR-13 to FR-15, FR-18, and
    FR-22.

    Usage: construct once per service with the judge, the repository (for
    the judgment cache), and the baseline resolver; call ``analyze_order``
    once per order with the items in item sequence.

    Invariants: a low-confidence judgment line is never reused, so an item
    that received the fallback is judged again by the next run; a reused
    deposit line always follows reused non-deposit lines of its order.

    Side effects: judgment requests, judgment cache reads and writes, and
    price lookups. It stores no line.
    """

    def __init__(
        self,
        *,
        judge: GroceryJudge,
        repository: GroceryRepository,
        resolver: BaselineResolver,
    ) -> None:
        """Store the collaborators.

        Args:
            judge: Classifies an item that matches no list entry.
            repository: Holds the judgment cache.
            resolver: Resolves baseline prices in precedence order.

        Returns:
            None
        """
        self._judge = judge
        self._repository = repository
        self._resolver = resolver

    def analyze_order(
        self,
        items: Sequence[tuple[GroceryItem, Decimal]],
        lists: GroceryLists,
        version: str,
        stored: Mapping[tuple[str, int], GroceryLine],
    ) -> list[tuple[GroceryItem, GroceryLine, bool]]:
        """Return the lines of one order.

        Args:
            items: The items of the order with their line totals, in item
                sequence.
            lists: The active lists.
            version: Version of ``lists``.
            stored: Stored lines of the current list version by order key and
                item sequence; ``_reusable_lines`` decides which are reused.

        Returns:
            list[tuple[GroceryItem, GroceryLine, bool]]: Per item, the item,
            its line, and whether the line was computed in this run.

        Side effects:
            Judgment requests, judgment cache reads and writes, and price
            lookups for the items that are not reused.
        """
        reusable = self._reusable_lines(items, lists, stored)
        candidates: list[_Candidate] = []
        # Reuse the stored line of an item, or classify the item now.
        for (item, actual), reused in zip(items, reusable, strict=True):
            if reused is not None:
                candidates.append(_Candidate(item=item, actual=actual, stored=reused))
            else:
                candidates.append(self._classify(item, actual, lists, version))
        # A reused line feeds inheritance with its stored class, so a new
        # deposit that follows it inherits the same class as before.
        resolved = inherit_deposit_classes(
            [
                (
                    SequenceItem(
                        is_deposit=c.is_deposit,
                        classification=c.classification,
                        class_source=c.class_source,
                    )
                    if c.stored is None
                    else SequenceItem(
                        is_deposit=c.stored.is_deposit,
                        classification=c.stored.classification,
                        class_source=c.stored.class_source,
                    )
                )
                for c in candidates
            ]
        )
        result: list[tuple[GroceryItem, GroceryLine, bool]] = []
        # Build a line for each new item; a reused line is passed through.
        for candidate, outcome in zip(candidates, resolved, strict=True):
            if candidate.stored is not None:
                result.append((candidate.item, candidate.stored, False))
            else:
                line = self._build_line(candidate, outcome, version)
                result.append((candidate.item, line, True))
        return result

    def _reusable_lines(
        self,
        items: Sequence[tuple[GroceryItem, Decimal]],
        lists: GroceryLists,
        stored: Mapping[tuple[str, int], GroceryLine],
    ) -> list[GroceryLine | None]:
        """Return, per item of one order, the stored line that is reused.

        Args:
            items: The items of the order with their line totals.
            lists: The active lists; their deposit patterns tell whether an
                item without a reusable line is a deposit.
            stored: Stored lines of the current list version by order key
                and item sequence.

        Returns:
            list[GroceryLine | None]: Aligned with ``items``: the reused
            line, or ``None`` for an item that is analyzed in this run.
        """
        reusable: list[GroceryLine | None] = []
        every_purchase_reused = True
        # First pass: decide the reuse of each item on its own, and note
        # whether a non-deposit item of the order is analyzed again.
        for item, _ in items:
            line = stored.get((item.order_key, item.item_sequence))
            # Three stored lines are not reused. A line of another
            # transaction key belongs to an earlier pairing of the order and
            # must move to the current transaction. A ``Judgment`` line with
            # the low-confidence flag is the fallback or an unsure model
            # answer; ``_classify`` keeps both out of the judgment cache so
            # that a later run asks again, and the stored line must not
            # answer in its place.
            if line is not None and (
                line.transaction_key != item.transaction_key
                or (
                    line.class_source is ClassSource.JUDGMENT
                    and FLAG_LOW_CONFIDENCE in line.flags
                )
            ):
                line = None
            reusable.append(line)
            is_deposit_item = (
                is_deposit(item.description, lists.deposit_patterns)
                if line is None
                else line.is_deposit
            )
            if line is None and not is_deposit_item:
                every_purchase_reused = False
        if every_purchase_reused:
            return reusable
        # Second pass: a deposit inherits the class of the preceding item of
        # its order. When one of those items is analyzed again, its class
        # can change, so every stored deposit line of the order is computed
        # again from the classes of this run.
        return [
            None if line is not None and line.is_deposit else line for line in reusable
        ]

    def _classify(
        self, item: GroceryItem, actual: Decimal, lists: GroceryLists, version: str
    ) -> _Candidate:
        """Classify one item: deposit pattern, then list, then judgment.

        Args:
            item: The item.
            actual: Its line total.
            lists: The active lists.
            version: Version of ``lists``; part of the judgment cache key.

        Returns:
            _Candidate: The item with its class, source tag, and list entry;
            a deposit carries no class of its own.

        Side effects:
            At most one judgment request and one judgment cache write.
        """
        normalized = normalize_description(
            item.description,
            modifiers=lists.modifiers,
            premium_brands=lists.premium_brands,
        )
        # Precedence (FR-13): a deposit pattern wins over a list alias in the
        # same text, and a list match wins over a judgment, so that a listed
        # item never causes a request.
        if is_deposit(item.description, lists.deposit_patterns):
            return _Candidate(
                item=item, actual=actual, normalized=normalized, is_deposit=True
            )
        match = match_description(lists, normalized)
        if match is not None:
            return _Candidate(
                item=item,
                actual=actual,
                normalized=normalized,
                classification=match.classification,
                class_source=ClassSource.LIST,
                entry=match.entry,
            )
        judgment = self._repository.get_judgment(normalized, item.merchant, version)
        if judgment is None:
            request = JudgmentRequest(
                description=item.description, merchant=item.merchant
            )
            judgment = self._judge.judge(request, item.eligibility)
            # A low-confidence answer (the fallback or an unsure model answer)
            # is not cached, and ``_reusable_lines`` does not reuse its
            # stored line, so a later run asks again.
            if not judgment.low_confidence:
                self._repository.put_judgment(
                    normalized, item.merchant, version, judgment
                )
        mapped = (
            None
            if judgment.generic_name is None
            else map_generic_name(lists, judgment.generic_name)
        )
        # A generic name that maps to a list entry takes the class of that
        # entry; the tag stays ``Judgment`` because a judgment named it.
        return _Candidate(
            item=item,
            actual=actual,
            normalized=normalized,
            classification=(
                judgment.classification if mapped is None else mapped.classification
            ),
            class_source=ClassSource.JUDGMENT,
            entry=None if mapped is None else mapped.entry,
            low_confidence=judgment.low_confidence,
        )

    def _build_line(
        self, candidate: _Candidate, outcome: ResolvedClass, version: str
    ) -> GroceryLine:
        """Build the stored line of one classified item.

        Args:
            candidate: The classified item.
            outcome: Its class after deposit inheritance.
            version: Version of the active lists.

        Returns:
            GroceryLine: The line with its buckets, baseline, and flags.

        Side effects:
            Price lookups for a necessary non-deposit item.
        """
        item = candidate.item
        actual = candidate.actual
        flags: list[str] = []
        price: BaselinePrice | None = None
        pack_size: Decimal | None = None
        pack_unit: str | None = None
        # Routing: a deposit is valued at price paid in its inherited class;
        # a discretionary item needs no baseline; a necessary item is priced
        # through the baseline chain.
        if outcome.is_deposit:
            buckets = deposit_line(actual, outcome.classification)
            if outcome.classification is GroceryClass.NECESSARY:
                price = BaselinePrice(source=BaselineSource.ESTIMATED)
            if outcome.orphan:
                flags += [REVIEW_FLAG, FLAG_ORPHAN_DEPOSIT]
        elif outcome.classification is GroceryClass.DISCRETIONARY:
            buckets = discretionary_line(actual)
        else:
            query = baseline_query(
                candidate.entry, candidate.normalized, item.purchase_date
            )
            estimated = BaselinePrice(source=BaselineSource.ESTIMATED)
            price = self._resolver.resolve(outcome.classification, query) or estimated
            buckets = estimated_line(actual)
            if price.unit_price is not None and price.unit is not None:
                pack = pack_in_baseline_units(
                    item.description, item.quantity, price.unit
                )
                pack_unit = pack.pack_unit
                # Without a pack size in baseline units the price cannot be
                # applied (FR-22): the line is estimated and flagged with the
                # reason. Otherwise the baseline partition applies.
                if pack.pack_size is None:
                    price = estimated
                    flags += [REVIEW_FLAG, pack.reason or REASON_SIZE_UNPARSED]
                else:
                    pack_size = pack.pack_size
                    buckets = necessary_buckets(
                        price, actual, quantity=item.quantity, pack_size=pack_size
                    )
            else:
                price = estimated
        if candidate.low_confidence and not outcome.is_deposit:
            flags += [REVIEW_FLAG, FLAG_LOW_CONFIDENCE]
        return GroceryLine(
            order_key=item.order_key,
            item_sequence=item.item_sequence,
            transaction_key=item.transaction_key,
            description=item.description,
            normalized_description=candidate.normalized,
            canonical=None if candidate.entry is None else candidate.entry.canonical,
            classification=outcome.classification,
            class_source=outcome.class_source,
            is_deposit=outcome.is_deposit,
            baseline_source=None if price is None else price.source,
            baseline_unit_price=None if price is None else price.unit_price,
            baseline_unit=None if price is None else price.unit,
            baseline_period=None if price is None else price.period,
            quantity=item.quantity,
            pack_size=pack_size,
            pack_unit=pack_unit,
            buckets=buckets,
            flags=tuple(dict.fromkeys(flags)),
            list_version=version,
        )


def orders_of(
    items: Sequence[GroceryItem],
) -> tuple[list[list[tuple[GroceryItem, Decimal]]], int]:
    """Group the analyzable items by order, in item sequence.

    Args:
        items: The items as the source yielded them.

    Returns:
        tuple: The orders, each a list of (item, line total) in item
        sequence, ordered by order key; and the number of items left out
        because they have no line total. Returned items are left out and are
        not counted.
    """
    orders: dict[str, list[tuple[GroceryItem, Decimal]]] = {}
    missing = 0
    # Sort first, so every order is walked in stored item sequence (FR-10).
    for item in sorted(items, key=lambda row: (row.order_key, row.item_sequence)):
        if item.returned:
            continue
        # Bucket arithmetic needs the line total; an item without one is
        # counted for the result flags and takes no further part (D-R04).
        if item.line_total is None:
            missing += 1
            continue
        orders.setdefault(item.order_key, []).append((item, item.line_total))
    return list(orders.values()), missing
