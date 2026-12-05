"""Pipeline test helpers: synthetic pipeline items and a one-request resolver.

``OneRequestResolver`` stands in for the service in the pipeline tests: it
sends every pending item in one request through the scripted model client,
validates the response with the production parser, writes each valid result
to the decision cache, and returns one outcome per item. Every value is
synthetic.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from categorization_storage_support import VERSION_ONE, make_repository
from fakes import PURCHASE_DATE, FakeCategorizerLlm, definition, profile, txn

from quicken_helper.categories.model import CategoryDefinition
from quicken_helper.categories.profile import FamilyProfile, project_for_llm
from quicken_helper.categorization.exclusion import CandidateItem, EligibleItem
from quicken_helper.categorization.llm_client import LlmFailure
from quicken_helper.categorization.pipeline import (
    LlmDecision,
    LlmOutcome,
    PendingItem,
    PipelineContext,
    PipelineItem,
    Resolution,
    resolve_items,
)
from quicken_helper.categorization.records import CachedDecision
from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.categorization.request_builder import (
    ClassificationRequestBuilder,
    RequestGroup,
    children_context_hash,
)
from quicken_helper.categorization.response_parser import FlagReason, parse_response
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.data_model.interfaces import ITransaction

MODEL_ID = "synthetic-model"


def pipeline_item(
    candidate: CandidateItem,
    *,
    transaction: ITransaction | None = None,
    purchase_date: date = PURCHASE_DATE,
    transaction_id: str = "txn-1",
) -> PipelineItem:
    """Return a pipeline item of the synthetic order.

    Args:
        candidate: The item before exclusion.
        transaction: The matched transaction; an outflow by default.
        purchase_date: The order date.
        transaction_id: The identifier of the matched transaction.

    Returns:
        PipelineItem: The item.
    """
    matched = txn() if transaction is None else transaction
    return PipelineItem(candidate, matched, transaction_id, purchase_date)


def cached_decision(
    category: str,
    context_hash: str,
    *,
    confidence: str = "0.9",
    targeted_child: str | None = None,
    event_hosting_candidate: bool = False,
) -> CachedDecision:
    """Return a synthetic cache entry.

    Args:
        category: The cached category.
        context_hash: The stored children-context hash.
        confidence: The confidence as decimal text.
        targeted_child: The targeted child label, or ``None``.
        event_hosting_candidate: The event-hosting attribute.

    Returns:
        CachedDecision: The entry.
    """
    return CachedDecision(
        category=category,
        confidence=Decimal(confidence),
        targeted_child=targeted_child,
        event_hosting_candidate=event_hosting_candidate,
        explanation="Cached explanation",
        context_hash=context_hash,
        model_id=MODEL_ID,
    )


class OneRequestResolver:
    """An ``LlmResolver`` that sends all pending items in one request.

    Attributes:
        pending_calls: The pending items of every call, in call order.
    """

    def __init__(
        self,
        llm: FakeCategorizerLlm,
        repository: CategorizationRepository,
        definition: CategoryDefinition,
        profile: FamilyProfile,
        definition_version: str,
    ) -> None:
        """Create the resolver.

        Args:
            llm: The scripted model client.
            repository: The repository whose decision cache is written.
            definition: The active category definition.
            profile: The family profile.
            definition_version: The version under which results are cached.
        """
        self.pending_calls: list[tuple[PendingItem, ...]] = []
        self._llm = llm
        self._repository = repository
        self._definition = definition
        self._profile = profile
        self._version = definition_version
        self._builder = ClassificationRequestBuilder(CategorizationSettings())

    def __call__(self, pending: Sequence[PendingItem]) -> dict[str, LlmOutcome]:
        """Send ``pending`` in one request and return one outcome per item.

        Args:
            pending: The items the cache did not answer.

        Returns:
            dict[str, LlmOutcome]: A decision for each valid result, the flag
            reason for each invalid one, and ``run_stopped`` for every item
            after a failure.
        """
        self.pending_calls.append(tuple(pending))
        grouped: dict[tuple[str, date], list[EligibleItem]] = {}
        # One request group per merchant and purchase date, in first-seen order.
        for need in pending:
            key = (need.item.merchant, need.purchase_date)
            grouped.setdefault(key, []).append(need.item)
        # Build the groups in the order their first item appeared.
        groups = [
            RequestGroup(merchant, purchase_date, tuple(items))
            for (merchant, purchase_date), items in grouped.items()
        ]
        request = self._builder.build(self._definition, self._profile, groups)
        answer = self._llm.send(request)
        if isinstance(answer, LlmFailure):
            # A failure leaves every pending item undecided.
            return {need.item.item_ref: FlagReason.RUN_STOPPED for need in pending}
        parsed = parse_response(
            answer,
            item_ids=request.item_ids,
            child_labels=request.child_labels,
            category_names=self._definition.category_names(),
        )
        outcomes: dict[str, LlmOutcome] = {}
        # Cache each valid result and report each invalid one by its reason.
        for sent in request.items:
            result = parsed[sent.item_id]
            if result.category is None or result.confidence is None:
                outcomes[sent.item.item_ref] = (
                    result.flag_reason or FlagReason.INVALID_RESPONSE
                )
                continue
            decision = LlmDecision(
                result.category,
                result.confidence,
                result.targeted_child,
                result.event_hosting_candidate,
                result.explanation,
            )
            self._repository.put_cached(
                sent.item.description,
                sent.item.merchant,
                self._version,
                CachedDecision(
                    category=decision.category,
                    confidence=decision.confidence,
                    targeted_child=decision.targeted_child,
                    event_hosting_candidate=decision.event_hosting_candidate,
                    explanation=decision.explanation,
                    context_hash=sent.context_hash,
                    model_id=MODEL_ID,
                ),
            )
            outcomes[sent.item.item_ref] = decision
        return outcomes


def make_context(
    *,
    version: str = VERSION_ONE,
    threshold: str = "0.7",
    corrections: Mapping[str, str] | None = None,
    rules: Mapping[tuple[str, str], str] | None = None,
    income: frozenset[str] = frozenset(),
    stored: Mapping[str, str | None] | None = None,
) -> PipelineContext:
    """Return a pipeline context over the synthetic definition and profile.

    Args:
        version: The active definition version.
        threshold: The confidence threshold as decimal text.
        corrections: The manual corrections by item reference.
        rules: The learned rules by normalized keys.
        income: The income set.
        stored: The stored categories by item reference.

    Returns:
        PipelineContext: The context.
    """
    return PipelineContext(
        definition=definition(),
        definition_version=version,
        profile=profile(),
        confidence_threshold=Decimal(threshold),
        income_categories=income,
        corrections=corrections or {},
        rules=rules or {},
        stored_categories=stored or {},
    )


def resolve(
    items: Sequence[PipelineItem],
    llm: FakeCategorizerLlm,
    context: PipelineContext,
    repository: CategorizationRepository | None = None,
) -> tuple[Resolution, ...]:
    """Run the pipeline with the repository cache and the one-request resolver.

    Args:
        items: The selected items.
        llm: The scripted model client.
        context: The run-wide inputs.
        repository: The repository; a new in-memory one when omitted.

    Returns:
        tuple[Resolution, ...]: The results.
    """
    store = repository if repository is not None else make_repository()[0]
    resolver = OneRequestResolver(
        llm, store, context.definition, context.profile, context.definition_version
    )
    return resolve_items(
        items, context, cache_lookup=store.get_cached, resolver=resolver
    )


def context_hash(purchase_date: date) -> str:
    """Return the children-context hash of the synthetic profile at a date."""
    return children_context_hash(project_for_llm(profile(), purchase_date))
