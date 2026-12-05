"""The precedence pipeline of the categorizer (D5, D6, D9, D11).

``resolve_items`` is pure: it reads its inputs, calls the two injected
callables, and returns one ``Resolution`` per input item in input order. It
performs no storage write and no model request of its own.

Order of evaluation for each item:

1. Exclusion (``classify_item``): an excluded item gets its excluded reason; a
   refund is resolved last from its returned item.
2. Manual correction of the exact item, source ``manual``.
3. Learned rule with the item's normalized description and merchant, source
   ``rule``.
4. LLM attributes and category from the decision cache when the stored
   children-context hash equals the hash of the item's purchase date
   (source ``cache``); otherwise from the injected resolver (source ``llm``).
5. Date rules over the LLM attributes: a category outcome replaces the LLM
   category (source ``date_rule``); a review outcome keeps the LLM category and
   flags ``date_rule_review``; no decision keeps the LLM category.

A correction or rule whose category is absent from the active definition is
skipped with a warning. ``low_confidence`` is set only for a ``cache`` or
``llm`` decision whose confidence is strictly below the threshold, never for
a date-rule category and never together with ``date_rule_review``.

Collaborators: the service supplies ``cache_lookup`` (the repository cache
read) and ``resolver`` (chunked model requests, which also writes the cache).

Logging (logger ``quicken_helper.categorization.pipeline``): one WARNING per
skipped correction or rule. No record holds a description, a merchant, an
item reference, or a category name.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from quicken_helper.categories.date_rules import (
    CategoryDecision,
    ItemAttributes,
    ReviewFlag,
    evaluate_date_rules,
)
from quicken_helper.categories.profile import project_for_llm
from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    Excluded,
    RefundItem,
    classify_item,
)
from quicken_helper.categorization.normalize import normalize_key
from quicken_helper.categorization.request_builder import children_context_hash
from quicken_helper.categorization.response_parser import FlagReason

if TYPE_CHECKING:
    from quicken_helper.categories.model import CategoryDefinition
    from quicken_helper.categories.profile import FamilyProfile
    from quicken_helper.categorization.records import CachedDecision
    from quicken_helper.data_model.interfaces import ITransaction

__all__ = [
    "CacheLookup",
    "DecisionSource",
    "LlmDecision",
    "LlmOutcome",
    "LlmResolver",
    "PendingItem",
    "PipelineContext",
    "PipelineItem",
    "Resolution",
    "resolve_items",
]

logger = logging.getLogger(__name__)


class DecisionSource(StrEnum):
    """Which step decided the category of an item."""

    MANUAL = "manual"
    RULE = "rule"
    DATE_RULE = "date_rule"
    CACHE = "cache"
    LLM = "llm"
    REFUND_INHERITED = "refund_inherited"


@dataclass(frozen=True)
class PipelineItem:
    """One selected item with its matched transaction.

    Attributes:
        candidate: The item before exclusion.
        transaction: The matched QIF transaction; it is not modified.
        transaction_id: The identifier of the matched transaction.
        purchase_date: The order date, at which ages are measured.
    """

    candidate: CandidateItem
    transaction: ITransaction
    transaction_id: str
    purchase_date: date


@dataclass(frozen=True)
class PipelineContext:
    """The run-wide inputs of the pipeline.

    Attributes:
        definition: The active category definition.
        definition_version: The version of the active definition.
        profile: The family profile.
        confidence_threshold: Decisions strictly below it are flagged.
        income_categories: The income set; empty without a category list.
        corrections: The manual-correction category by item reference.
        rules: The learned-rule category by (description key, merchant key).
        stored_categories: The stored category by item reference, used for a
            refund whose returned item is not part of this call.
    """

    definition: CategoryDefinition
    definition_version: str
    profile: FamilyProfile
    confidence_threshold: Decimal
    income_categories: frozenset[str] = frozenset()
    corrections: Mapping[str, str] = field(default_factory=dict[str, str])
    rules: Mapping[tuple[str, str], str] = field(
        default_factory=dict[tuple[str, str], str]
    )
    stored_categories: Mapping[str, str | None] = field(
        default_factory=dict[str, str | None]
    )


@dataclass(frozen=True)
class PendingItem:
    """An eligible item that needs a model decision.

    Attributes:
        item: The eligible item.
        purchase_date: The order date of the item.
        context_hash: The children-context hash at the purchase date.
    """

    item: EligibleItem
    purchase_date: date
    context_hash: str


@dataclass(frozen=True)
class LlmDecision:
    """A validated model decision, from a request or from the cache.

    Attributes:
        category: The canonical category name.
        confidence: The confidence from 0 to 1.
        targeted_child: The label of the targeted child, or ``None``.
        event_hosting_candidate: Whether the item is for hosting an event.
        explanation: The explanation of the model.
    """

    category: str
    confidence: Decimal
    targeted_child: str | None
    event_hosting_candidate: bool
    explanation: str


LlmOutcome = LlmDecision | FlagReason
CacheLookup = Callable[[str, str, str], "CachedDecision | None"]
LlmResolver = Callable[[Sequence[PendingItem]], Mapping[str, LlmOutcome]]


@dataclass(frozen=True)
class Resolution:
    """The result of one item.

    Attributes:
        item_ref: The item reference.
        transaction_id: The matched transaction of the item.
        category: The category, or ``None`` when undecided or excluded.
        source: The deciding step, or ``None`` when undecided or excluded.
        confidence: The model confidence, or ``None`` without a model decision.
        flag_reason: The review-flag reason, or ``None``.
        explanation: The explanation of the model; empty when there is none.
        excluded_reason: ``transfer`` or ``income``, or ``None``.
    """

    item_ref: str
    transaction_id: str
    category: str | None = None
    source: DecisionSource | None = None
    confidence: Decimal | None = None
    flag_reason: FlagReason | None = None
    explanation: str = ""
    excluded_reason: str | None = None


def _deterministic(item: EligibleItem, context: PipelineContext) -> Resolution | None:
    """Return the manual or learned-rule decision of an item, when one applies.

    Args:
        item: The eligible item.
        context: The run-wide inputs.

    Returns:
        Resolution | None: The decision without its transaction identifier
        filled in by the caller, or ``None`` when neither step applies.
    """
    names = context.definition.category_names()
    manual = context.corrections.get(item.item_ref)
    # A manual correction wins when its category still exists (step 3.1).
    if manual is not None:
        if manual in names:
            return Resolution(item.item_ref, "", manual, DecisionSource.MANUAL)
        logger.warning(
            "A manual correction names a category that is absent from the "
            "active definition; the correction was not applied."
        )
    key = (normalize_key(item.description), normalize_key(item.merchant))
    learned = context.rules.get(key)
    # A learned rule is next, under the same existence condition (step 3.2).
    if learned is not None:
        if learned in names:
            return Resolution(item.item_ref, "", learned, DecisionSource.RULE)
        logger.warning(
            "A learned rule names a category that is absent from the active "
            "definition; the rule was not applied."
        )
    return None


def _from_cache(
    pending: PendingItem, context: PipelineContext, cache_lookup: CacheLookup
) -> LlmDecision | None:
    """Return the reusable cached decision of an item, or ``None``.

    Args:
        pending: The item with its children-context hash.
        context: The run-wide inputs.
        cache_lookup: The cache read, keyed by description, merchant, and
            definition version.

    Returns:
        LlmDecision | None: The cached decision when an entry of the active
        version exists and its stored hash equals the hash of the item.
    """
    cached = cache_lookup(
        pending.item.description, pending.item.merchant, context.definition_version
    )
    # A hash mismatch means the children context changed: request again (D9).
    if cached is None or cached.context_hash != pending.context_hash:
        return None
    return LlmDecision(
        cached.category,
        cached.confidence,
        cached.targeted_child,
        cached.event_hosting_candidate,
        cached.explanation,
    )


def _apply_date_rules(
    entry: PipelineItem,
    decision: LlmDecision,
    source: DecisionSource,
    context: PipelineContext,
) -> Resolution:
    """Combine a model decision with the date-rule outcome of the item.

    Args:
        entry: The item.
        decision: The model decision, from the cache or a request.
        source: ``CACHE`` or ``LLM``.
        context: The run-wide inputs.

    Returns:
        Resolution: The final result of the item.
    """
    item_ref = entry.candidate.item_ref
    attributes = ItemAttributes(
        decision.targeted_child, decision.event_hosting_candidate
    )
    outcome = evaluate_date_rules(entry.purchase_date, context.profile, attributes)
    # A date-rule category replaces the model category and is never flagged
    # for low confidence (D11).
    if isinstance(outcome, CategoryDecision):
        return Resolution(
            item_ref,
            entry.transaction_id,
            outcome.category,
            DecisionSource.DATE_RULE,
            decision.confidence,
            None,
            decision.explanation,
        )
    # A review outcome keeps the model category; otherwise the only possible
    # flag is a confidence strictly below the threshold.
    flag: FlagReason | None = None
    if isinstance(outcome, ReviewFlag):
        flag = FlagReason.DATE_RULE_REVIEW
    elif decision.confidence < context.confidence_threshold:
        flag = FlagReason.LOW_CONFIDENCE
    return Resolution(
        item_ref,
        entry.transaction_id,
        decision.category,
        source,
        decision.confidence,
        flag,
        decision.explanation,
    )


def _refund(
    entry: PipelineItem,
    refund: RefundItem,
    resolved: Mapping[str, Resolution],
    context: PipelineContext,
) -> Resolution:
    """Resolve a refund from the category of its returned item.

    Args:
        entry: The refund item.
        refund: The refund classification with the returned item reference.
        resolved: The results of this call by item reference.
        context: The run-wide inputs, holding the stored categories.

    Returns:
        Resolution: Source ``refund_inherited`` with the inherited category,
        or the flag ``refund_unresolved`` when the returned item has none.
    """
    returned = resolved.get(refund.returned_item_ref)
    # A result of this call is newer than a stored one, so it is used first.
    if returned is not None:
        category = returned.category
    else:
        category = context.stored_categories.get(refund.returned_item_ref)
    if category is None:
        return Resolution(
            refund.item_ref,
            entry.transaction_id,
            flag_reason=FlagReason.REFUND_UNRESOLVED,
        )
    return Resolution(
        refund.item_ref,
        entry.transaction_id,
        category,
        DecisionSource.REFUND_INHERITED,
    )


def resolve_items(
    items: Sequence[PipelineItem],
    context: PipelineContext,
    *,
    cache_lookup: CacheLookup,
    resolver: LlmResolver,
) -> tuple[Resolution, ...]:
    """Resolve every item by exclusion and precedence.

    Args:
        items: The selected items.
        context: The run-wide inputs.
        cache_lookup: The decision-cache read.
        resolver: Returns a model decision or a flag reason per item
            reference for the items the cache does not answer; it is called
            once, and only when at least one item needs it. An item it omits
            is flagged ``run_stopped``.

    Returns:
        tuple[Resolution, ...]: One result per item, in input order.
    """
    resolved: dict[str, Resolution] = {}
    cached: dict[str, LlmDecision] = {}
    pending: list[PendingItem] = []
    refunds: list[tuple[PipelineItem, RefundItem]] = []
    # Index the items by reference for the later lookups of decided items.
    by_ref = {entry.candidate.item_ref: entry for entry in items}
    # First pass: exclusion, then the steps that need no model decision.
    for entry in items:
        item_class = classify_item(
            entry.candidate, entry.transaction, context.income_categories
        )
        if isinstance(item_class, Excluded):
            resolved[item_class.item_ref] = Resolution(
                item_class.item_ref,
                entry.transaction_id,
                excluded_reason=item_class.reason.value,
            )
            continue
        if isinstance(item_class, RefundItem):
            refunds.append((entry, item_class))
            continue
        decided = _deterministic(item_class, context)
        if decided is not None:
            resolved[decided.item_ref] = Resolution(
                decided.item_ref, entry.transaction_id, decided.category, decided.source
            )
            continue
        children = project_for_llm(context.profile, entry.purchase_date)
        need = PendingItem(
            item_class, entry.purchase_date, children_context_hash(children)
        )
        hit = _from_cache(need, context, cache_lookup)
        if hit is None:
            pending.append(need)
        else:
            cached[item_class.item_ref] = hit
    # Second pass: one resolver call for every cache miss.
    outcomes: Mapping[str, LlmOutcome] = resolver(pending) if pending else {}
    # Apply the date rules to the cached decisions.
    for item_ref, decision in cached.items():
        resolved[item_ref] = _apply_date_rules(
            by_ref[item_ref], decision, DecisionSource.CACHE, context
        )
    # Apply the date rules to the requested decisions; a flag reason or a
    # missing outcome leaves the item undecided and flagged.
    for need in pending:
        item_ref = need.item.item_ref
        entry = by_ref[item_ref]
        outcome = outcomes.get(item_ref, FlagReason.RUN_STOPPED)
        if isinstance(outcome, LlmDecision):
            resolved[item_ref] = _apply_date_rules(
                entry, outcome, DecisionSource.LLM, context
            )
        else:
            resolved[item_ref] = Resolution(
                item_ref, entry.transaction_id, flag_reason=outcome
            )
    # Refunds are last because they read the result of their returned item.
    for entry, refund in refunds:
        resolved[refund.item_ref] = _refund(entry, refund, resolved, context)
    # Return the results in input order.
    return tuple(resolved[entry.candidate.item_ref] for entry in items)
