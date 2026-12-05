"""Tests for ``quicken_helper.categorization.costing``."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from hypothesis import given, strategies as st

from quicken_helper.categorization.costing import (
    TokenUsage,
    compute_cost,
    cost_terms,
)

SYNTHETIC_MODEL = "synthetic-model-1"


@dataclass(frozen=True)
class Prices:
    """Synthetic prices of one model in USD per million tokens."""

    input: Decimal
    cache_write_5m: Decimal
    cache_write_1h: Decimal
    cache_read: Decimal
    output: Decimal


PRICES = Prices(
    input=Decimal("8"),
    cache_write_5m=Decimal("10"),
    cache_write_1h=Decimal("16"),
    cache_read=Decimal("0.20"),
    output=Decimal("40"),
)
TABLE = {SYNTHETIC_MODEL: PRICES}
TOKEN_COUNTS = st.integers(min_value=0, max_value=10_000_000)


def test_compute_cost_is_the_exact_decimal_formula() -> None:
    """A usage with a reported split is priced term by term, exactly."""
    # Arrange
    usage = TokenUsage(
        input_tokens=1000,
        output_tokens=500,
        cache_creation_input_tokens=3000,
        cache_read_input_tokens=7000,
        ephemeral_5m_input_tokens=2000,
        ephemeral_1h_input_tokens=1000,
    )

    # Act
    cost = compute_cost(usage, TABLE, SYNTHETIC_MODEL, "5m")

    # Assert
    # 8000 + 20000 + 16000 + 1400 + 20000 = 65400 per million tokens.
    assert cost == Decimal("0.0654")
    assert isinstance(cost, Decimal)


def test_compute_cost_charges_unsplit_writes_at_the_ttl_price() -> None:
    """Without a split, every cache-write token takes the price of the request TTL."""
    # Arrange
    usage = TokenUsage(cache_creation_input_tokens=1_000_000)

    # Act
    five_minute = compute_cost(usage, TABLE, SYNTHETIC_MODEL, "5m")
    one_hour = compute_cost(usage, TABLE, SYNTHETIC_MODEL, "1h")

    # Assert
    assert five_minute == Decimal("10")
    assert one_hour == Decimal("16")


def test_compute_cost_is_none_for_a_model_absent_from_the_table() -> None:
    """An unpriced model has no cost; its tokens stay on the usage."""
    # Arrange
    usage = TokenUsage(input_tokens=10, output_tokens=5)

    # Act
    cost = compute_cost(usage, TABLE, "synthetic-unknown-model", "5m")

    # Assert
    assert cost is None
    assert (usage.input_tokens, usage.output_tokens) == (10, 5)


def test_write_split_keeps_a_partial_split() -> None:
    """A split that reports only one part counts the other part as zero."""
    # Arrange
    usage = TokenUsage(cache_creation_input_tokens=9, ephemeral_1h_input_tokens=9)

    # Act
    split = usage.write_split("5m")

    # Assert
    assert split == (0, 9)


def test_plus_sums_every_count_and_resolves_the_split() -> None:
    """The sum of two usages adds each count and assigns unsplit writes by TTL."""
    # Arrange
    first = TokenUsage(1, 2, 3, 4)
    second = TokenUsage(10, 20, 30, 40, 10, 20)

    # Act
    total = first.plus(second, "1h")

    # Assert
    assert total == TokenUsage(11, 22, 33, 44, 10, 23)


@given(
    TOKEN_COUNTS,
    TOKEN_COUNTS,
    TOKEN_COUNTS,
    TOKEN_COUNTS,
    TOKEN_COUNTS,
    st.sampled_from(["5m", "1h"]),
)
def test_cost_equals_the_sum_of_its_terms(
    input_tokens: int,
    output_tokens: int,
    five: int,
    hour: int,
    cache_read: int,
    cache_ttl: str,
) -> None:
    """The cost equals the sum of the five per-category terms."""
    # Arrange
    usage = TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_creation_input_tokens=five + hour,
        cache_read_input_tokens=cache_read,
        ephemeral_5m_input_tokens=five,
        ephemeral_1h_input_tokens=hour,
    )

    # Act
    cost = compute_cost(usage, TABLE, SYNTHETIC_MODEL, cache_ttl)
    terms = cost_terms(usage, PRICES, cache_ttl)

    # Assert
    assert cost == sum(terms, Decimal(0))
