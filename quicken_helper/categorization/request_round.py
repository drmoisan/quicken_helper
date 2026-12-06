"""The model requests of one categorization run (D4, D9).

``RequestRound`` is the resolver the service gives to the pipeline. It chunks
the pending items by ``items_per_request`` in item order and sends the chunks
one after another. It is the only writer of the decision cache and writes an
entry only for a validated result. It stops sending on a D4 failure or on
cancellation, which is checked before every request; items without an
outcome are flagged ``run_stopped`` by the pipeline. A response cut off by
``max_tokens`` is split in half once and each half is sent once; items of a
half that is cut off again are flagged ``output_truncated``.

Without a client factory (no API key) nothing is sent and the status is
``api_key_missing``.

The module logs nothing.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.llm_client import STOP_MAX_TOKENS, LlmFailure
from quicken_helper.categorization.pipeline import (
    LlmDecision,
    LlmOutcome,
    PendingItem,
    PipelineItem,
)
from quicken_helper.categorization.records import CachedDecision
from quicken_helper.categorization.request_builder import (
    ClassificationRequestBuilder,
    RequestGroup,
)
from quicken_helper.categorization.response_parser import FlagReason, parse_response

if TYPE_CHECKING:
    from quicken_helper.categories.model import CategoryDefinition
    from quicken_helper.categories.profile import FamilyProfile
    from quicken_helper.categorization.llm_client import CategorizerLlm
    from quicken_helper.categorization.repository import CategorizationRepository
    from quicken_helper.categorization.settings import CategorizationSettings

__all__ = ["ProgressCallback", "RequestRound", "RunInputs", "RunStatus"]

ProgressCallback = Callable[[int, int], None]


class RunStatus(StrEnum):
    """How a categorization run ended (D4, D8)."""

    COMPLETED = "completed"
    CANCELLED = "cancelled"
    API_KEY_MISSING = "api_key_missing"
    API_KEY_REJECTED = "api_key_rejected"
    SPEND_LIMIT_REACHED = "spend_limit_reached"
    SERVICE_UNAVAILABLE = "service_unavailable"
    REQUEST_REJECTED = "request_rejected"


@dataclass(frozen=True)
class RunInputs:
    """The session-dependent inputs of one run, supplied by the caller.

    Attributes:
        items: Every item of every matched transaction.
        definition: The active category definition.
        definition_version: The version of the active definition.
        profile: The family profile.
        income_categories: The income set; empty without a category list.
    """

    items: Sequence[PipelineItem]
    definition: CategoryDefinition
    definition_version: str
    profile: FamilyProfile
    income_categories: frozenset[str] = frozenset()


def _request_groups(chunk: Sequence[PendingItem]) -> list[RequestGroup]:
    """Return the request groups of a chunk, keeping the item order.

    Args:
        chunk: The pending items of one request.

    Returns:
        list[RequestGroup]: One group per run of consecutive items with the
        same merchant and purchase date.
    """
    groups: list[RequestGroup] = []
    # Extend the last group while merchant and purchase date stay the same.
    for need in chunk:
        last = groups[-1] if groups else None
        if (
            last is not None
            and last.merchant == need.item.merchant
            and last.purchase_date == need.purchase_date
        ):
            groups[-1] = RequestGroup(
                last.merchant, last.purchase_date, (*last.items, need.item)
            )
        else:
            groups.append(
                RequestGroup(need.item.merchant, need.purchase_date, (need.item,))
            )
    return groups


class RequestRound:
    """Sends the model requests of one run and collects usage and status.

    The service creates one instance per run and passes ``resolve`` to the
    pipeline. The instance is stateful: after ``resolve`` returns, ``status``,
    ``usage``, and ``request_count`` describe the requests that were sent.

    Attributes:
        status: ``COMPLETED`` until a failure, cancellation, or missing key.
        usage: The token counts summed over the answered requests.
        request_count: The number of requests sent.
    """

    def __init__(
        self,
        *,
        inputs: RunInputs,
        settings: CategorizationSettings,
        repository: CategorizationRepository,
        llm: Callable[[], CategorizerLlm] | None,
        is_cancelled: Callable[[], bool],
        progress: ProgressCallback,
    ) -> None:
        """Create the round.

        Args:
            inputs: The run inputs (definition, version, profile).
            settings: The categorization settings of the run.
            repository: The repository whose decision cache is written.
            llm: Builds the model client on first use; ``None`` when no API
                key is stored, in which case nothing is sent.
            is_cancelled: Returns whether the run was cancelled.
            progress: Receives (answered items, items that need a request).
        """
        self.status = (
            RunStatus.COMPLETED if llm is not None else RunStatus.API_KEY_MISSING
        )
        self.usage = TokenUsage(
            ephemeral_5m_input_tokens=0, ephemeral_1h_input_tokens=0
        )
        self.request_count = 0
        self._inputs = inputs
        self._settings = settings
        self._repository = repository
        self._llm_factory = llm
        self._llm: CategorizerLlm | None = None
        self._is_cancelled = is_cancelled
        self._progress = progress
        self._builder = ClassificationRequestBuilder(settings)

    def resolve(self, pending: Sequence[PendingItem]) -> dict[str, LlmOutcome]:
        """Return one outcome per pending item that received an answer.

        Args:
            pending: The eligible items the cache did not answer.

        Returns:
            dict[str, LlmOutcome]: A decision or a flag reason by item
            reference; items not sent because the round stopped are omitted.

        Side effects:
            Sends requests, writes the decision cache, and reports progress.
        """
        outcomes: dict[str, LlmOutcome] = {}
        size = self._settings.items_per_request
        total = len(pending)
        self._progress(0, total)
        # Send the chunks in item order until the round stops.
        for start in range(0, total, size):
            if self.status is not RunStatus.COMPLETED:
                break
            self._send(pending[start : start + size], outcomes, may_split=True)
            self._progress(len(outcomes), total)
        return outcomes

    def _client(self, factory: Callable[[], CategorizerLlm]) -> CategorizerLlm:
        """Return the model client, building it on the first request.

        Args:
            factory: Builds the client.

        Returns:
            CategorizerLlm: The client of this run.
        """
        if self._llm is None:
            self._llm = factory()
        return self._llm

    def _send(
        self,
        chunk: Sequence[PendingItem],
        outcomes: dict[str, LlmOutcome],
        *,
        may_split: bool,
    ) -> None:
        """Send one chunk and record the outcome of each of its items.

        Args:
            chunk: The items of the request.
            outcomes: Receives the outcomes by item reference.
            may_split: Whether a ``max_tokens`` stop may split the chunk.

        Side effects:
            Updates ``status``, ``usage``, and ``request_count``; writes the
            decision cache for each validated result.
        """
        factory = self._llm_factory
        if factory is None or self.status is not RunStatus.COMPLETED:
            return
        # Cancellation is checked between requests, never during one.
        if self._is_cancelled():
            self.status = RunStatus.CANCELLED
            return
        request = self._builder.build(
            self._inputs.definition, self._inputs.profile, _request_groups(chunk)
        )
        answer = self._client(factory).send(request)
        self.request_count += 1
        # A D4 failure ends the requests of the run; earlier outcomes are kept.
        if isinstance(answer, LlmFailure):
            self.status = RunStatus(answer.status.value)
            return
        self.usage = self.usage.plus(answer.usage, self._settings.cache_ttl)
        # A cut-off response is a content-size condition: split once, then flag.
        if answer.stop_reason == STOP_MAX_TOKENS:
            if may_split and len(chunk) > 1:
                middle = (len(chunk) + 1) // 2
                self._send(chunk[:middle], outcomes, may_split=False)
                self._send(chunk[middle:], outcomes, may_split=False)
            else:
                # Flag every item of the chunk that is still cut off.
                for need in chunk:
                    outcomes[need.item.item_ref] = FlagReason.OUTPUT_TRUNCATED
            return
        parsed = parse_response(
            answer,
            item_ids=request.item_ids,
            child_labels=request.child_labels,
            category_names=self._inputs.definition.category_names(),
        )
        # Cache each validated result; report every other item by its reason.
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
                self._inputs.definition_version,
                CachedDecision(
                    category=decision.category,
                    confidence=decision.confidence,
                    targeted_child=decision.targeted_child,
                    event_hosting_candidate=decision.event_hosting_candidate,
                    explanation=decision.explanation,
                    context_hash=sent.context_hash,
                    model_id=self._settings.model_id,
                ),
            )
            outcomes[sent.item.item_ref] = decision
