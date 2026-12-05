"""``CategorizationService``: one categorization run from selection to result.

Flow of ``run``: select the items, start the run record, read the API key,
resolve every item through the pipeline, store the item results, and finish
the run record with the summed usage and cost.

Model requests are made by ``RequestRound`` of
``quicken_helper.categorization.request_round``, the resolver the service
gives to the pipeline: chunking, the ``max_tokens`` split, the stop on a D4
failure or on cancellation, and the decision-cache writes are stated there.
``RunInputs`` and ``RunStatus`` are defined there and re-exported here.

A missing API key (or an unreachable credential store) gives the status
``api_key_missing``: no client is built, nothing is sent, and the steps that
need no request still run. No exception from a provider failure leaves ``run``.

Determinism: ``clock`` and ``id_factory`` are passed to the repository the
service builds, so run identifiers and timestamps come from them.

Logging (logger ``quicken_helper.categorization.service``): INFO at run start,
and at run finish with the run identifier, the status, and counts; the finish
record is a WARNING when a D4 provider failure stopped the requests. No record
holds request content, an item description, profile data, or the API key.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from quicken_helper.categorization.costing import TokenUsage, compute_cost
from quicken_helper.categorization.exclusion import ExclusionReason
from quicken_helper.categorization.pipeline import (
    DecisionSource,
    PipelineContext,
    PipelineItem,
    Resolution,
    resolve_items,
)
from quicken_helper.categorization.records import ItemResult
from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.categorization.request_round import (
    ProgressCallback,
    RequestRound,
    RunInputs,
    RunStatus,
)
from quicken_helper.credentials.store import (
    CLAUDE_API_KEY,
    CredentialStoreUnavailableError,
)

if TYPE_CHECKING:
    from decimal import Decimal

    from quicken_helper.categorization.llm_client import CategorizerLlm
    from quicken_helper.categorization.settings import CategorizationSettings
    from quicken_helper.credentials.store import CredentialStore
    from quicken_helper.storage.database import Database

__all__ = [
    "CategorizationService",
    "LlmFactory",
    "RunInputs",
    "RunResult",
    "RunStatus",
]

logger = logging.getLogger(__name__)

LlmFactory = Callable[[str, "CategorizationSettings"], "CategorizerLlm"]
_COUNTED_SOURCES = (
    DecisionSource.MANUAL,
    DecisionSource.RULE,
    DecisionSource.DATE_RULE,
    DecisionSource.CACHE,
    DecisionSource.LLM,
)
# The D4 statuses that end the requests of a run after a provider failure.
_STOPPING_STATUSES = frozenset(
    {
        RunStatus.API_KEY_REJECTED,
        RunStatus.SPEND_LIMIT_REACHED,
        RunStatus.SERVICE_UNAVAILABLE,
        RunStatus.REQUEST_REJECTED,
    }
)


@dataclass(frozen=True)
class RunResult:
    """The finished result of one run (D12).

    Attributes:
        run_id: The run identifier.
        status: How the run ended.
        items_total: The number of selected items.
        decided: The number of decided items per source (``manual``, ``rule``,
            ``date_rule``, ``cache``, ``llm``).
        flagged: The number of items with a flag reason.
        excluded: The number of items per reason (``transfer``, ``income``,
            ``refund_inherited``).
        usage: The token counts summed over the requests of the run.
        cost: The exact cost, or ``None`` for an unpriced run.
        resolutions: The result of every selected item, in selection order.
    """

    run_id: str
    status: RunStatus
    items_total: int
    decided: dict[str, int]
    flagged: int
    excluded: dict[str, int]
    usage: TokenUsage
    cost: Decimal | None
    resolutions: tuple[Resolution, ...] = field(default=(), repr=False)


def _utc_now() -> datetime:
    """Return the current UTC time (the production clock)."""
    return datetime.now(UTC)


def _new_id() -> str:
    """Return a random identifier (the production id factory)."""
    return uuid4().hex


def _never_cancelled() -> bool:
    """Return ``False`` (the default cancellation check)."""
    return False


def _no_progress(done: int, total: int) -> None:
    """Ignore a progress report (the default progress callback).

    Args:
        done: The number of items answered so far.
        total: The number of items that need a request.
    """
    del done, total


class CategorizationService:
    """Runs the categorizer over the items of matched transactions.

    Usage: construct once with lazy collaborators; the sidecar handler calls
    ``run`` with the session-dependent ``RunInputs`` and reads or writes
    corrections, rules, results, and costs through ``repository``. Construction
    opens no database connection, reads no credential, and builds no model
    client.

    Side effects of ``run``: reads the API key, sends model requests, and
    writes the run record, the decision cache, and the item results.
    """

    def __init__(
        self,
        *,
        database: Callable[[], Database],
        credentials: Callable[[], CredentialStore],
        settings: Callable[[], CategorizationSettings],
        llm_factory: LlmFactory,
        clock: Callable[[], datetime] = _utc_now,
        id_factory: Callable[[], str] = _new_id,
    ) -> None:
        """Create the service.

        Args:
            database: Returns the storage database; called on first use.
            credentials: Returns the credential store; called per run.
            settings: Returns the categorization settings; called per run.
            llm_factory: Builds the model client from the API key and the
                settings; called at most once per run, before the first request.
            clock: Returns the current time for every stored timestamp.
            id_factory: Returns a new identifier for a run, rule, or correction.
        """
        self._database = database
        self._credentials = credentials
        self._settings = settings
        self._llm_factory = llm_factory
        self._clock = clock
        self._id_factory = id_factory
        self._repository: CategorizationRepository | None = None

    @property
    def repository(self) -> CategorizationRepository:
        """Return the repository, opening the database on first use."""
        if self._repository is None:
            self._repository = CategorizationRepository(
                self._database(), clock=self._clock, id_factory=self._id_factory
            )
        return self._repository

    def _api_key(self) -> str | None:
        """Return the stored API key, or ``None`` when none can be read.

        Returns:
            str | None: The key; ``None`` for an absent or empty key and for
            an unreachable credential store.
        """
        try:
            key = self._credentials().get(CLAUDE_API_KEY)
        except CredentialStoreUnavailableError:
            return None
        return key or None

    def _select(
        self, inputs: RunInputs, transaction_ids: Sequence[str] | None
    ) -> list[PipelineItem]:
        """Return the items of the run in input order.

        Args:
            inputs: The run inputs.
            transaction_ids: The transactions to evaluate again, or ``None``.

        Returns:
            list[PipelineItem]: Every item of the listed transactions, or,
            without a list, the items with no stored result for the active
            definition version.
        """
        if transaction_ids is not None:
            wanted = frozenset(transaction_ids)
            # Keep every item of a listed transaction, stored result or not.
            return [item for item in inputs.items if item.transaction_id in wanted]
        # Collect the references in input order for the stored-result query.
        refs = [item.candidate.item_ref for item in inputs.items]
        missing = frozenset(
            self.repository.item_refs_without_result(refs, inputs.definition_version)
        )
        # Keep only the items that have no result for the active version.
        return [item for item in inputs.items if item.candidate.item_ref in missing]

    def _context(
        self, inputs: RunInputs, settings: CategorizationSettings
    ) -> PipelineContext:
        """Return the pipeline context of a run from the stored state.

        Args:
            inputs: The run inputs.
            settings: The categorization settings of the run.

        Returns:
            PipelineContext: The definition, profile, threshold, corrections,
            learned rules, and stored categories.
        """
        repository = self.repository
        # Index the learned rules by their normalized keys.
        rules = {
            (rule.description_key, rule.merchant_key): rule.category
            for rule in repository.list_rules()
        }
        # Index the stored categories for refunds of items outside the run.
        stored = {
            result.item_ref: result.category
            for result in repository.item_results(inputs.definition_version)
        }
        return PipelineContext(
            definition=inputs.definition,
            definition_version=inputs.definition_version,
            profile=inputs.profile,
            confidence_threshold=settings.confidence_threshold,
            income_categories=inputs.income_categories,
            corrections=repository.corrections(),
            rules=rules,
            stored_categories=stored,
        )

    def run(
        self,
        inputs: RunInputs,
        *,
        transaction_ids: Sequence[str] | None = None,
        progress: ProgressCallback = _no_progress,
        is_cancelled: Callable[[], bool] = _never_cancelled,
    ) -> RunResult:
        """Run the categorizer once and return its finished result.

        Args:
            inputs: The session-dependent inputs.
            transaction_ids: When given, every item of these transactions is
                evaluated again; otherwise only items without a stored result
                for the active definition version are evaluated.
            progress: Receives (answered items, items that need a request).
            is_cancelled: Returns whether the run was cancelled; it is checked
                before every model request.

        Returns:
            RunResult: The status, counts, usage, and cost of the run.

        Raises:
            DataBoundaryViolation: When a built request leaves the data
                boundary, which indicates a defect; nothing is sent.
        """
        settings = self._settings()
        repository = self.repository
        selected = self._select(inputs, transaction_ids)
        run_id = repository.start_run(settings.model_id)
        logger.info(
            "Categorization run %s started with %d items.", run_id, len(selected)
        )
        api_key = self._api_key()
        llm: Callable[[], CategorizerLlm] | None = None
        if api_key is not None:
            key = api_key

            def build_llm() -> CategorizerLlm:
                """Build the model client of this run."""
                return self._llm_factory(key, settings)

            llm = build_llm
        requests = RequestRound(
            inputs=inputs,
            settings=settings,
            repository=repository,
            llm=llm,
            is_cancelled=is_cancelled,
            progress=progress,
        )
        resolutions = resolve_items(
            selected,
            self._context(inputs, settings),
            cache_lookup=repository.get_cached,
            resolver=requests.resolve,
        )
        # Store one result per selected item, flagged or not.
        repository.save_item_results(
            [
                ItemResult(
                    item_ref=resolution.item_ref,
                    definition_version=inputs.definition_version,
                    run_id=run_id,
                    transaction_id=resolution.transaction_id,
                    category=resolution.category,
                    source=(
                        None if resolution.source is None else resolution.source.value
                    ),
                    confidence=resolution.confidence,
                    flag_reason=(
                        None
                        if resolution.flag_reason is None
                        else resolution.flag_reason.value
                    ),
                    explanation=resolution.explanation,
                    excluded_reason=resolution.excluded_reason,
                )
                for resolution in resolutions
            ]
        )
        cost = compute_cost(
            requests.usage, settings.price_table, settings.model_id, settings.cache_ttl
        )
        repository.finish_run(
            run_id,
            status=requests.status.value,
            usage=requests.usage,
            request_count=requests.request_count,
            cost=cost,
            cache_ttl=settings.cache_ttl,
        )
        result = _summarize(run_id, requests, resolutions, cost)
        # A provider failure that stopped the requests is reported at WARNING;
        # every other finish is a routine summary at INFO.
        level = logging.WARNING if result.status in _STOPPING_STATUSES else logging.INFO
        logger.log(
            level,
            "Categorization run %s finished with status %s: %d items, decided %s, "
            "%d flagged, excluded %s, %d requests.",
            run_id,
            result.status.value,
            result.items_total,
            result.decided,
            result.flagged,
            result.excluded,
            requests.request_count,
        )
        return result


def _summarize(
    run_id: str,
    requests: RequestRound,
    resolutions: tuple[Resolution, ...],
    cost: Decimal | None,
) -> RunResult:
    """Build the finished result of a run from its item results.

    Args:
        run_id: The run identifier.
        requests: The request round with its status and usage.
        resolutions: The result of every selected item.
        cost: The cost of the run, or ``None`` when unpriced.

    Returns:
        RunResult: The counts per source, the flag count, and the counts per
        excluded reason, where a refund that inherited a category is counted
        under ``refund_inherited``.
    """
    # Start every counter at zero so each key is always present.
    decided = {source.value: 0 for source in _COUNTED_SOURCES}
    excluded = {reason.value: 0 for reason in ExclusionReason}
    excluded[DecisionSource.REFUND_INHERITED.value] = 0
    flagged = 0
    # Count each item once by its excluded reason or by its source.
    for resolution in resolutions:
        if resolution.flag_reason is not None:
            flagged += 1
        if resolution.excluded_reason is not None:
            excluded[resolution.excluded_reason] += 1
        elif resolution.source is DecisionSource.REFUND_INHERITED:
            excluded[DecisionSource.REFUND_INHERITED.value] += 1
        elif resolution.source is not None:
            decided[resolution.source.value] += 1
    return RunResult(
        run_id=run_id,
        status=requests.status,
        items_total=len(resolutions),
        decided=decided,
        flagged=flagged,
        excluded=excluded,
        usage=requests.usage,
        cost=cost,
        resolutions=resolutions,
    )
