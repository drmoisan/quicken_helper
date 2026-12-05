"""Token usage and exact request cost (D1).

Cost is computed with ``Decimal`` only::

    cost = (input_tokens * input
            + ephemeral_5m_input_tokens * cache_write_5m
            + ephemeral_1h_input_tokens * cache_write_1h
            + cache_read_input_tokens * cache_read
            + output_tokens * output) / 1000000

Prices are USD per million tokens and come from the price table of the
settings. A model absent from the table has no cost (``None``); its tokens are
still recorded. The module performs no I/O.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

__all__ = ["PricePoint", "TokenUsage", "compute_cost", "cost_terms"]

_PER_MILLION = Decimal(1000000)
_ONE_HOUR_TTL = "1h"


class PricePoint(Protocol):
    """The five prices of one model, in USD per million tokens.

    ``quicken_helper.categorization.settings.PriceEntry`` is the production
    implementation; the protocol keeps this module free of a settings import.
    """

    @property
    def input(self) -> Decimal:
        """Return the price of uncached input tokens."""
        ...

    @property
    def cache_write_5m(self) -> Decimal:
        """Return the price of 5-minute cache-write tokens."""
        ...

    @property
    def cache_write_1h(self) -> Decimal:
        """Return the price of 1-hour cache-write tokens."""
        ...

    @property
    def cache_read(self) -> Decimal:
        """Return the price of cache-read tokens."""
        ...

    @property
    def output(self) -> Decimal:
        """Return the price of output tokens."""
        ...


@dataclass(frozen=True)
class TokenUsage:
    """Token counts of one request, or the sum over several requests.

    Attributes:
        input_tokens: Uncached input tokens.
        output_tokens: Output tokens.
        cache_creation_input_tokens: Tokens written to the prompt cache.
        cache_read_input_tokens: Tokens read from the prompt cache.
        ephemeral_5m_input_tokens: The 5-minute part of the cache writes, or
            ``None`` when the provider reported no split.
        ephemeral_1h_input_tokens: The 1-hour part of the cache writes, or
            ``None`` when the provider reported no split.
    """

    input_tokens: int = 0
    output_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0
    ephemeral_5m_input_tokens: int | None = None
    ephemeral_1h_input_tokens: int | None = None

    def write_split(self, cache_ttl: str) -> tuple[int, int]:
        """Return the (5-minute, 1-hour) cache-write token counts.

        Args:
            cache_ttl: The cache TTL the request used (``5m`` or ``1h``).

        Returns:
            tuple[int, int]: The reported split; when no split was reported,
            every cache-write token is assigned to the TTL of the request.
        """
        five = self.ephemeral_5m_input_tokens
        hour = self.ephemeral_1h_input_tokens
        # Without a reported split the request TTL decides the write price.
        if five is None and hour is None:
            if cache_ttl == _ONE_HOUR_TTL:
                return 0, self.cache_creation_input_tokens
            return self.cache_creation_input_tokens, 0
        return five or 0, hour or 0

    def plus(self, other: TokenUsage, cache_ttl: str) -> TokenUsage:
        """Return the sum of this usage and ``other`` with an explicit split.

        Args:
            other: The usage to add.
            cache_ttl: The cache TTL of the requests, used for a missing split.

        Returns:
            TokenUsage: The field-wise sum; its split fields are never ``None``.
        """
        five, hour = self.write_split(cache_ttl)
        other_five, other_hour = other.write_split(cache_ttl)
        return TokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_creation_input_tokens=(
                self.cache_creation_input_tokens + other.cache_creation_input_tokens
            ),
            cache_read_input_tokens=(
                self.cache_read_input_tokens + other.cache_read_input_tokens
            ),
            ephemeral_5m_input_tokens=five + other_five,
            ephemeral_1h_input_tokens=hour + other_hour,
        )


def cost_terms(
    usage: TokenUsage, prices: PricePoint, cache_ttl: str
) -> tuple[Decimal, Decimal, Decimal, Decimal, Decimal]:
    """Return the five cost terms of ``usage`` in USD.

    Args:
        usage: The token counts.
        prices: The prices of the model.
        cache_ttl: The cache TTL the request used.

    Returns:
        tuple: The input, 5-minute write, 1-hour write, cache-read, and output
        terms, each already divided by one million.
    """
    five, hour = usage.write_split(cache_ttl)
    return (
        usage.input_tokens * prices.input / _PER_MILLION,
        five * prices.cache_write_5m / _PER_MILLION,
        hour * prices.cache_write_1h / _PER_MILLION,
        usage.cache_read_input_tokens * prices.cache_read / _PER_MILLION,
        usage.output_tokens * prices.output / _PER_MILLION,
    )


def compute_cost(
    usage: TokenUsage,
    price_table: Mapping[str, PricePoint],
    model_id: str,
    cache_ttl: str,
) -> Decimal | None:
    """Return the exact cost of ``usage`` for ``model_id``.

    Args:
        usage: The token counts.
        price_table: The prices per model ID.
        model_id: The model that served the request.
        cache_ttl: The cache TTL the request used (``5m`` or ``1h``).

    Returns:
        Decimal | None: The cost in USD, or ``None`` when the model has no
        entry in the price table (an unpriced run).
    """
    prices = price_table.get(model_id)
    if prices is None:
        return None
    five, hour = usage.write_split(cache_ttl)
    # One division keeps the result exact for every integer token count.
    total = (
        usage.input_tokens * prices.input
        + five * prices.cache_write_5m
        + hour * prices.cache_write_1h
        + usage.cache_read_input_tokens * prices.cache_read
        + usage.output_tokens * prices.output
    )
    return total / _PER_MILLION
