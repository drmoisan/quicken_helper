"""Param readers and payload serializers of the ``categorize.*`` methods.

Both halves are pure and perform no I/O. Readers use ``ParamReader``, so an
unknown key, a missing key, or a wrong JSON type is -32602 with
``data = {"param", "reason"}``. Serializers produce the D12 shapes:

- cost values are ``format(value, "f")`` strings, so no exponent text and no
  binary floating-point value is produced, and an unpriced cost is ``null``;
- token counts are integers;
- ``confidence`` is a JSON number from 0 to 1 or ``null`` (it is not money);
- timestamps are ISO 8601 UTC strings.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from quicken_helper.sidecar.framing import JsonObject
from quicken_helper.sidecar.payloads import ParamReader, invalid_param, read_no_params

if TYPE_CHECKING:
    from decimal import Decimal

    from quicken_helper.categorization.costing import TokenUsage
    from quicken_helper.categorization.records import (
        CorrectionRecord,
        CostSummary,
        ItemResult,
        LearnedRule,
        RunRecord,
    )
    from quicken_helper.categorization.service import RunResult

__all__ = [
    "DEFAULT_SUMMARY_LIMIT",
    "MAX_SUMMARY_LIMIT",
    "read_correction_params",
    "read_cost_summary_params",
    "read_results_list_params",
    "read_rule_delete_params",
    "read_rules_list_params",
    "read_run_params",
    "serialize_correction",
    "serialize_cost",
    "serialize_cost_summary",
    "serialize_item_result",
    "serialize_rule",
    "serialize_run_result",
]

DEFAULT_SUMMARY_LIMIT = 20
MAX_SUMMARY_LIMIT = 100


def read_run_params(params: JsonObject) -> tuple[str, ...] | None:
    """Read ``categorize.run`` params: the optional ``transaction_ids`` list.

    Returns:
        tuple[str, ...] | None: The listed transaction identifiers, or
        ``None`` when the key is omitted.

    Raises:
        RpcError: -32602 for an unknown key or a value that is not a list of
            strings.
    """
    reader = ParamReader(params, ("transaction_ids",))
    if not reader.has("transaction_ids"):
        return None
    return reader.text_list("transaction_ids")


def read_results_list_params(params: JsonObject) -> str:
    """Read ``categorize.results.list`` params: ``transaction_id``.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key.
    """
    return ParamReader(params, ("transaction_id",)).text("transaction_id")


def read_correction_params(params: JsonObject) -> tuple[str, str]:
    """Read ``categorize.correction.record`` params: ``(item_ref, category)``.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key.
    """
    reader = ParamReader(params, ("item_ref", "category"))
    return reader.text("item_ref"), reader.text("category")


def read_rules_list_params(params: JsonObject) -> None:
    """Read ``categorize.rules.list`` params (none); -32602 for any key."""
    read_no_params(params)


def read_rule_delete_params(params: JsonObject) -> str:
    """Read ``categorize.rules.delete`` params: ``rule_id``.

    Raises:
        RpcError: -32602 for an unknown, missing, or non-string key.
    """
    return ParamReader(params, ("rule_id",)).text("rule_id")


def read_cost_summary_params(params: JsonObject) -> int:
    """Read ``categorize.cost.summary`` params: the optional ``limit``.

    Returns:
        int: The limit from 1 to 100; 20 when the key is omitted.

    Raises:
        RpcError: -32602 for an unknown key, a non-integer, or a value outside
            1 to 100.
    """
    reader = ParamReader(params, ("limit",))
    if not reader.has("limit"):
        return DEFAULT_SUMMARY_LIMIT
    limit = reader.integer("limit", maximum=MAX_SUMMARY_LIMIT)
    # The reader accepts zero; the limit starts at one.
    if limit < 1:
        raise invalid_param("limit", "out of range")
    return limit


def serialize_cost(value: Decimal | None) -> str | None:
    """Return the positional decimal text of a cost, or ``None`` when unpriced.

    Args:
        value: The exact cost, or ``None``.

    Returns:
        str | None: ``format(value, "f")``, which holds no exponent.
    """
    return None if value is None else format(value, "f")


def _usage_fields(usage: TokenUsage) -> JsonObject:
    """Return the four token counts of a usage object."""
    return {
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cache_creation_input_tokens": usage.cache_creation_input_tokens,
        "cache_read_input_tokens": usage.cache_read_input_tokens,
    }


def serialize_run_result(result: RunResult) -> JsonObject:
    """Return the ``finished_result`` object of ``categorize.run``.

    Args:
        result: The finished result of the run.

    Returns:
        JsonObject: The run identifier, status, counts, and usage with cost.
    """
    return {
        "run_id": result.run_id,
        "status": result.status.value,
        "items_total": result.items_total,
        "decided": dict(result.decided),
        "flagged": result.flagged,
        "excluded": dict(result.excluded),
        "usage": {**_usage_fields(result.usage), "cost": serialize_cost(result.cost)},
    }


def serialize_item_result(result: ItemResult, description: str) -> JsonObject:
    """Return one item of a ``categorize.results.list`` result.

    Args:
        result: The stored result of the item.
        description: The item description from its order.

    Returns:
        JsonObject: The nine item fields; ``flagged`` is true when a flag
        reason is stored.
    """
    confidence = result.confidence
    return {
        "item_ref": result.item_ref,
        "description": description,
        "category": result.category,
        "source": result.source,
        # Confidence is a model score, not money, so a JSON number is used.
        "confidence": None if confidence is None else float(confidence),
        "flagged": result.flag_reason is not None,
        "flag_reason": result.flag_reason,
        "explanation": result.explanation,
        "excluded_reason": result.excluded_reason,
    }


def serialize_correction(record: CorrectionRecord) -> JsonObject:
    """Return the ``categorize.correction.record`` result."""
    return {
        "correction_id": record.correction_id,
        "rule_id": record.rule_id,
        "category": record.category,
    }


def serialize_rule(rule: LearnedRule) -> JsonObject:
    """Return one rule of a ``categorize.rules.list`` result."""
    return {
        "rule_id": rule.rule_id,
        "description_key": rule.description_key,
        "merchant_key": rule.merchant_key,
        "category": rule.category,
        "created_at": rule.created_at.isoformat(),
    }


def _serialize_run(run: RunRecord) -> JsonObject:
    """Return one run row of a ``categorize.cost.summary`` result."""
    return {
        "run_id": run.run_id,
        "started_at": run.started_at.isoformat(),
        "finished_at": run.finished_at.isoformat(),
        "status": run.status,
        "model_id": run.model_id,
        "usage": _usage_fields(run.usage),
        "cost": serialize_cost(run.cost),
    }


def serialize_cost_summary(summary: CostSummary) -> JsonObject:
    """Return the ``categorize.cost.summary`` result.

    Args:
        summary: The latest runs and the totals over every finished run.

    Returns:
        JsonObject: ``runs`` (newest first) and ``total`` with the exact cost
        sum of the priced runs and the number of unpriced runs.
    """
    return {
        # One row per listed run, newest first.
        "runs": [_serialize_run(run) for run in summary.runs],
        "total": {
            **_usage_fields(summary.total_usage),
            "cost": serialize_cost(summary.total_cost),
            "unpriced_run_count": summary.unpriced_run_count,
        },
    }
