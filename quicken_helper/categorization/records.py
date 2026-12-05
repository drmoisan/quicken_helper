"""Record types of the categorization storage and their row converters.

The frozen dataclasses are the values ``CategorizationRepository`` returns
and accepts. The ``*_from_row`` functions build them from stored rows; they
perform no I/O. Decimals that are not money (confidence) are stored as
positional text, and timestamps as ISO 8601 UTC text.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from quicken_helper.categorization.costing import TokenUsage

if TYPE_CHECKING:
    from sqlalchemy import RowMapping

__all__ = [
    "CachedDecision",
    "CorrectionRecord",
    "CostSummary",
    "ItemResult",
    "LearnedRule",
    "RunRecord",
    "cached_from_row",
    "decimal_text",
    "result_from_row",
    "rule_from_row",
    "usage_from_row",
]


@dataclass(frozen=True)
class CachedDecision:
    """A validated model decision of the decision cache.

    Attributes:
        category: The canonical category name.
        confidence: The confidence from 0 to 1.
        targeted_child: The label of the targeted child, or ``None``.
        event_hosting_candidate: Whether the item is for hosting an event.
        explanation: The explanation of the model.
        context_hash: The children-context hash of the request group.
        model_id: The model that produced the decision.
    """

    category: str
    confidence: Decimal
    targeted_child: str | None
    event_hosting_candidate: bool
    explanation: str
    context_hash: str
    model_id: str


@dataclass(frozen=True)
class LearnedRule:
    """A learned rule keyed by normalized description and merchant.

    Attributes:
        rule_id: The generated rule identifier.
        description_key: The normalized description.
        merchant_key: The normalized merchant.
        category: The category the rule assigns.
        source_correction_id: The correction that created the rule.
        created_at: When the rule was created (UTC).
    """

    rule_id: str
    description_key: str
    merchant_key: str
    category: str
    source_correction_id: str
    created_at: datetime


@dataclass(frozen=True)
class CorrectionRecord:
    """A recorded manual correction and the rule it created.

    Attributes:
        correction_id: The generated correction identifier.
        rule_id: The identifier of the created or replaced rule.
        item_ref: The corrected item.
        category: The category of the correction.
        recorded_at: When the correction was recorded (UTC).
    """

    correction_id: str
    rule_id: str
    item_ref: str
    category: str
    recorded_at: datetime


@dataclass(frozen=True)
class RunRecord:
    """One finished run with its usage and cost.

    Attributes:
        run_id: The generated run identifier.
        started_at: When the run started (UTC).
        finished_at: When the run finished (UTC).
        status: The run status.
        model_id: The model of the run.
        usage: The token counts summed over the requests of the run.
        request_count: The number of model requests of the run.
        cost: The exact cost in USD, or ``None`` for an unpriced run.
    """

    run_id: str
    started_at: datetime
    finished_at: datetime
    status: str
    model_id: str
    usage: TokenUsage
    request_count: int
    cost: Decimal | None


@dataclass(frozen=True)
class CostSummary:
    """The latest runs and the totals over every finished run.

    Attributes:
        runs: The latest finished runs, newest first.
        total_usage: The token counts summed over every finished run.
        total_cost: The exact sum of the cost of every priced run.
        unpriced_run_count: The number of finished runs without a cost.
    """

    runs: tuple[RunRecord, ...]
    total_usage: TokenUsage
    total_cost: Decimal
    unpriced_run_count: int


@dataclass(frozen=True)
class ItemResult:
    """The latest result of one item for one definition version.

    Attributes:
        item_ref: The item reference.
        definition_version: The category-definition version of the result.
        run_id: The run that produced the result.
        transaction_id: The matched transaction of the item.
        category: The category, or ``None`` for an undecided or excluded item.
        source: The decision source, or ``None``.
        confidence: The model confidence, or ``None``.
        flag_reason: The review-flag reason, or ``None``.
        explanation: The explanation; empty when there is none.
        excluded_reason: ``transfer`` or ``income``, or ``None``.
    """

    item_ref: str
    definition_version: str
    run_id: str
    transaction_id: str
    category: str | None = None
    source: str | None = None
    confidence: Decimal | None = None
    flag_reason: str | None = None
    explanation: str = ""
    excluded_reason: str | None = None


def decimal_text(value: Decimal | None) -> str | None:
    """Return positional decimal text, or ``None``.

    Args:
        value: A decimal that is not money, or ``None``.

    Returns:
        str | None: The text without an exponent.
    """
    return None if value is None else format(value, "f")


def _optional_decimal(value: object) -> Decimal | None:
    """Return stored decimal text as ``Decimal``, or ``None``.

    Args:
        value: The stored text, or ``None``.

    Returns:
        Decimal | None: The exact value.
    """
    return None if value is None else Decimal(str(value))


def _optional_text(value: object) -> str | None:
    """Return a stored value as text, or ``None``.

    Args:
        value: The stored value.

    Returns:
        str | None: The text.
    """
    return None if value is None else str(value)


def cached_from_row(row: RowMapping) -> CachedDecision:
    """Build a ``CachedDecision`` from its stored row.

    Args:
        row: A row of the decision-cache table.

    Returns:
        CachedDecision: The decision, with its confidence as ``Decimal``.
    """
    return CachedDecision(
        category=str(row["category"]),
        confidence=Decimal(str(row["confidence"])),
        targeted_child=_optional_text(row["targeted_child"]),
        event_hosting_candidate=bool(row["event_hosting_candidate"]),
        explanation=str(row["explanation"]),
        context_hash=str(row["context_hash"]),
        model_id=str(row["model_id"]),
    )


def rule_from_row(row: RowMapping) -> LearnedRule:
    """Build a ``LearnedRule`` from its stored row.

    Args:
        row: A row of the learned-rules table.

    Returns:
        LearnedRule: The rule.
    """
    return LearnedRule(
        rule_id=str(row["rule_id"]),
        description_key=str(row["description_key"]),
        merchant_key=str(row["merchant_key"]),
        category=str(row["category"]),
        source_correction_id=str(row["source_correction_id"]),
        created_at=datetime.fromisoformat(str(row["created_at"])),
    )


def usage_from_row(row: RowMapping) -> TokenUsage:
    """Build the token counts of a stored run row.

    Args:
        row: A row of the runs table.

    Returns:
        TokenUsage: The counts, with an explicit cache-write split.
    """
    return TokenUsage(
        input_tokens=int(row["input_tokens"]),
        output_tokens=int(row["output_tokens"]),
        cache_creation_input_tokens=int(row["cache_creation_input_tokens"]),
        cache_read_input_tokens=int(row["cache_read_input_tokens"]),
        ephemeral_5m_input_tokens=int(row["ephemeral_5m_input_tokens"]),
        ephemeral_1h_input_tokens=int(row["ephemeral_1h_input_tokens"]),
    )


def result_from_row(row: RowMapping) -> ItemResult:
    """Build an ``ItemResult`` from its stored row.

    Args:
        row: A row of the item-results table.

    Returns:
        ItemResult: The result.
    """
    return ItemResult(
        item_ref=str(row["item_ref"]),
        definition_version=str(row["definition_version"]),
        run_id=str(row["run_id"]),
        transaction_id=str(row["transaction_id"]),
        category=_optional_text(row["category"]),
        source=_optional_text(row["source"]),
        confidence=_optional_decimal(row["confidence"]),
        flag_reason=_optional_text(row["flag_reason"]),
        explanation=str(row["explanation"]),
        excluded_reason=_optional_text(row["excluded_reason"]),
    )
