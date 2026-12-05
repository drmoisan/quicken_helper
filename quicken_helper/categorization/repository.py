"""``CategorizationRepository``: the only access to the categorization tables.

The repository stores the decision cache, manual corrections, learned rules,
runs with usage and cost, and the latest result per item (D13). Each method
runs in its own transaction.

Keys: the decision-cache keys and the learned-rule keys are both derived here
with ``normalize_key`` from the raw description and merchant, so a caller
cannot store a key in another form (D9).

Determinism: every timestamp comes from the injected ``clock`` and every
generated identifier (``rule_id``, ``correction_id``, ``run_id``) from the
injected ``id_factory``. Timestamps are stored as ISO 8601 UTC text.

The record types live in ``quicken_helper.categorization.records`` and are
re-exported here.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import MetaData, delete, insert, select, update

from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.migrations import TABLE_NAMES, build_tables_v1
from quicken_helper.categorization.normalize import normalize_key
from quicken_helper.categorization.records import (
    CachedDecision,
    CorrectionRecord,
    CostSummary,
    ItemResult,
    LearnedRule,
    RunRecord,
    cached_from_row,
    decimal_text,
    result_from_row,
    rule_from_row,
    usage_from_row,
)
from quicken_helper.storage.upsert import upsert

if TYPE_CHECKING:
    from quicken_helper.storage.database import Database

__all__ = [
    "CachedDecision",
    "CategorizationRepository",
    "CorrectionRecord",
    "CostSummary",
    "ItemResult",
    "LearnedRule",
    "RunRecord",
]

_TABLES = build_tables_v1(MetaData())
_CACHE, _RULES, _CORRECTIONS, _RUNS, _RESULTS = (_TABLES[name] for name in TABLE_NAMES)
_CACHE_KEY = ("description_key", "merchant_key", "definition_version")
_RESULT_KEY = ("item_ref", "definition_version")


def _utc_now() -> datetime:
    """Return the current UTC time (the production clock)."""
    return datetime.now(UTC)


def _new_id() -> str:
    """Return a random identifier (the production id factory)."""
    return uuid.uuid4().hex


class CategorizationRepository:
    """Stores and reads the categorization state.

    Usage: construct over the storage ``Database``; the service records runs,
    cache entries, and item results, and the sidecar handlers record
    corrections and read rules, results, and the cost summary. The repository
    holds no state besides its collaborators.

    Side effects: every method reads or writes the database in one transaction.
    """

    def __init__(
        self,
        database: Database,
        *,
        clock: Callable[[], datetime] = _utc_now,
        id_factory: Callable[[], str] = _new_id,
    ) -> None:
        """Create the repository.

        Args:
            database: The storage database (connection provider).
            clock: Returns the current time for every stored timestamp.
            id_factory: Returns a new identifier for a rule, correction, or run.
        """
        self._database = database
        self._clock = clock
        self._id_factory = id_factory

    def _now(self) -> datetime:
        """Return the clock time in UTC."""
        return self._clock().astimezone(UTC)

    def get_cached(
        self, description: str, merchant: str, definition_version: str
    ) -> CachedDecision | None:
        """Return the cached decision of a description and merchant.

        Args:
            description: The raw item description.
            merchant: The raw merchant name.
            definition_version: The active category-definition version.

        Returns:
            CachedDecision | None: The entry, or ``None`` on a miss; an entry
            of another definition version is a miss.
        """
        statement = select(_CACHE).where(
            _CACHE.c.description_key == normalize_key(description),
            _CACHE.c.merchant_key == normalize_key(merchant),
            _CACHE.c.definition_version == definition_version,
        )
        with self._database.transaction() as connection:
            row = connection.execute(statement).mappings().first()
        if row is None:
            return None
        return cached_from_row(row)

    def put_cached(
        self,
        description: str,
        merchant: str,
        definition_version: str,
        decision: CachedDecision,
    ) -> None:
        """Store or replace the cached decision of a description and merchant.

        Args:
            description: The raw item description.
            merchant: The raw merchant name.
            definition_version: The active category-definition version.
            decision: The validated model decision.
        """
        row: dict[str, object] = {
            "description_key": normalize_key(description),
            "merchant_key": normalize_key(merchant),
            "definition_version": definition_version,
            "category": decision.category,
            "confidence": format(decision.confidence, "f"),
            "targeted_child": decision.targeted_child,
            "event_hosting_candidate": decision.event_hosting_candidate,
            "explanation": decision.explanation,
            "context_hash": decision.context_hash,
            "model_id": decision.model_id,
            "created_at": self._now().isoformat(),
        }
        with self._database.transaction() as connection:
            upsert(connection, _CACHE, [row], key_columns=_CACHE_KEY)

    def record_correction(
        self, item_ref: str, description: str, merchant: str, category: str
    ) -> CorrectionRecord:
        """Record a manual correction and create or replace its learned rule.

        Args:
            item_ref: The corrected item.
            description: The raw description of the item.
            merchant: The raw merchant name of the item.
            category: The category chosen by the owner.

        Returns:
            CorrectionRecord: The new correction and rule identifiers.

        Side effects:
            One transaction: replaces the correction of ``item_ref`` and the
            rule with the same normalized keys.
        """
        correction_id = self._id_factory()
        rule_id = self._id_factory()
        recorded_at = self._now()
        description_key = normalize_key(description)
        merchant_key = normalize_key(merchant)
        with self._database.transaction() as connection:
            connection.execute(
                delete(_CORRECTIONS).where(_CORRECTIONS.c.item_ref == item_ref)
            )
            connection.execute(
                insert(_CORRECTIONS).values(
                    correction_id=correction_id,
                    item_ref=item_ref,
                    category=category,
                    recorded_at=recorded_at.isoformat(),
                )
            )
            connection.execute(
                delete(_RULES).where(
                    _RULES.c.description_key == description_key,
                    _RULES.c.merchant_key == merchant_key,
                )
            )
            connection.execute(
                insert(_RULES).values(
                    rule_id=rule_id,
                    description_key=description_key,
                    merchant_key=merchant_key,
                    category=category,
                    source_correction_id=correction_id,
                    created_at=recorded_at.isoformat(),
                )
            )
        return CorrectionRecord(correction_id, rule_id, item_ref, category, recorded_at)

    def corrections(self) -> dict[str, str]:
        """Return the category of every manual correction by item reference."""
        statement = select(_CORRECTIONS.c.item_ref, _CORRECTIONS.c.category)
        with self._database.transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Map each corrected item to its category.
        return {str(row["item_ref"]): str(row["category"]) for row in rows}

    def list_rules(self) -> tuple[LearnedRule, ...]:
        """Return every learned rule in creation order."""
        statement = select(_RULES).order_by(_RULES.c.id)
        with self._database.transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Build one rule per stored row.
        return tuple(rule_from_row(row) for row in rows)

    def delete_rule(self, rule_id: str) -> bool:
        """Delete one learned rule; its source correction is kept.

        Args:
            rule_id: The rule identifier.

        Returns:
            bool: ``True`` when a rule was deleted, ``False`` when none exists.
        """
        with self._database.transaction() as connection:
            result = connection.execute(
                delete(_RULES).where(_RULES.c.rule_id == rule_id)
            )
            return result.rowcount > 0

    def start_run(self, model_id: str) -> str:
        """Record the start of a run.

        Args:
            model_id: The model of the run.

        Returns:
            str: The generated run identifier.
        """
        run_id = self._id_factory()
        with self._database.transaction() as connection:
            connection.execute(
                insert(_RUNS).values(
                    run_id=run_id,
                    started_at=self._now().isoformat(),
                    model_id=model_id,
                    input_tokens=0,
                    output_tokens=0,
                    cache_creation_input_tokens=0,
                    cache_read_input_tokens=0,
                    ephemeral_5m_input_tokens=0,
                    ephemeral_1h_input_tokens=0,
                    request_count=0,
                )
            )
        return run_id

    def finish_run(
        self,
        run_id: str,
        *,
        status: str,
        usage: TokenUsage,
        request_count: int,
        cost: Decimal | None,
        cache_ttl: str,
    ) -> None:
        """Record the finish, usage, and cost of a run.

        Args:
            run_id: The run identifier.
            status: The run status.
            usage: The token counts summed over the requests of the run.
            request_count: The number of model requests.
            cost: The exact cost, or ``None`` for an unpriced run.
            cache_ttl: The cache TTL of the run, which assigns cache-write
                tokens without a reported split.
        """
        five, hour = usage.write_split(cache_ttl)
        with self._database.transaction() as connection:
            connection.execute(
                update(_RUNS)
                .where(_RUNS.c.run_id == run_id)
                .values(
                    finished_at=self._now().isoformat(),
                    status=status,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    cache_creation_input_tokens=usage.cache_creation_input_tokens,
                    cache_read_input_tokens=usage.cache_read_input_tokens,
                    ephemeral_5m_input_tokens=five,
                    ephemeral_1h_input_tokens=hour,
                    request_count=request_count,
                    cost=cost,
                )
            )

    def cost_summary(self, limit: int) -> CostSummary:
        """Return the latest finished runs and the totals over all of them.

        Args:
            limit: The number of latest runs to list.

        Returns:
            CostSummary: The ``limit`` newest finished runs, the token totals
            and the exact cost total over every finished run, and the number
            of finished runs without a cost.
        """
        statement = (
            select(_RUNS)
            .where(_RUNS.c.finished_at.is_not(None))
            .order_by(_RUNS.c.id.desc())
        )
        with self._database.transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        records: list[RunRecord] = []
        total_usage = TokenUsage(
            ephemeral_5m_input_tokens=0, ephemeral_1h_input_tokens=0
        )
        total_cost = Decimal(0)
        unpriced = 0
        # Sum every finished run; an unpriced run adds tokens but no cost.
        for row in rows:
            usage = usage_from_row(row)
            cost: Decimal | None = row["cost"]
            total_usage = total_usage.plus(usage, "5m")
            if cost is None:
                unpriced += 1
            else:
                total_cost += cost
            records.append(
                RunRecord(
                    run_id=str(row["run_id"]),
                    started_at=datetime.fromisoformat(str(row["started_at"])),
                    finished_at=datetime.fromisoformat(str(row["finished_at"])),
                    status=str(row["status"]),
                    model_id=str(row["model_id"]),
                    usage=usage,
                    request_count=int(row["request_count"]),
                    cost=cost,
                )
            )
        return CostSummary(tuple(records[:limit]), total_usage, total_cost, unpriced)

    def save_item_results(self, results: Sequence[ItemResult]) -> None:
        """Store the latest result of each item for its definition version.

        Args:
            results: The results; a stored result with the same item
                reference and definition version is replaced.
        """
        # One row per result; decimals that are not money are stored as text.
        rows: list[dict[str, object]] = [
            {
                "item_ref": result.item_ref,
                "definition_version": result.definition_version,
                "run_id": result.run_id,
                "transaction_id": result.transaction_id,
                "category": result.category,
                "source": result.source,
                "confidence": decimal_text(result.confidence),
                "flag_reason": result.flag_reason,
                "explanation": result.explanation,
                "excluded_reason": result.excluded_reason,
            }
            for result in results
        ]
        with self._database.transaction() as connection:
            upsert(connection, _RESULTS, rows, key_columns=_RESULT_KEY)

    def item_results(
        self, definition_version: str, *, transaction_id: str | None = None
    ) -> tuple[ItemResult, ...]:
        """Return the stored results of one definition version.

        Args:
            definition_version: The category-definition version.
            transaction_id: Limits the results to one transaction when given.

        Returns:
            tuple[ItemResult, ...]: The results sorted by item reference.
        """
        statement = (
            select(_RESULTS)
            .where(_RESULTS.c.definition_version == definition_version)
            .order_by(_RESULTS.c.item_ref)
        )
        if transaction_id is not None:
            statement = statement.where(_RESULTS.c.transaction_id == transaction_id)
        with self._database.transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Build one result per stored row.
        return tuple(result_from_row(row) for row in rows)

    def item_refs_without_result(
        self, item_refs: Sequence[str], definition_version: str
    ) -> tuple[str, ...]:
        """Return the item references that have no stored result.

        Args:
            item_refs: The candidate item references.
            definition_version: The category-definition version.

        Returns:
            tuple[str, ...]: The references without a result for that
            version, in input order.
        """
        # Collect the references that already have a result for this version.
        stored = {result.item_ref for result in self.item_results(definition_version)}
        # Keep the input order of the references that are not stored.
        return tuple(item_ref for item_ref in item_refs if item_ref not in stored)
