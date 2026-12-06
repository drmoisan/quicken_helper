"""Closed unit table, size parsing, and conversion for baseline pricing.

Every factor and every parsed number is a ``decimal.Decimal``. A unit is
stored as an exact ratio to the base unit of its dimension (``lb``, ``gal``,
or ``each``), so a conversion multiplies and divides exact decimals in a
context of 34 digits and never passes through ``float``. Mass and volume are
never converted into each other.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Context, Decimal

from quicken_helper.grocery.model import (
    REASON_SIZE_UNPARSED,
    REASON_UNIT_MISMATCH,
    REASON_WEIGHT_UNIT_UNKNOWN,
)

__all__ = [
    "PackResolution",
    "ParsedSize",
    "convert",
    "dimension",
    "pack_in_baseline_units",
    "parse_size",
    "strip_size_tokens",
]

MASS = "mass"
VOLUME = "volume"
COUNT = "count"

# Intermediate conversion precision; at least the 28 digits FR-23 requires.
_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)

_ONE = Decimal("1")
_GRAMS_PER_LB = Decimal("453.59237")
_ML_PER_GAL = Decimal("3785.411784")


@dataclass(frozen=True)
class _Unit:
    """One row of the unit table.

    Attributes:
        dimension: ``mass``, ``volume``, or ``count``.
        numerator: Numerator of the factor to the base unit of the dimension.
        denominator: Denominator of that factor.
    """

    dimension: str
    numerator: Decimal
    denominator: Decimal


# The closed unit table of PD-UNIT. One unit equals numerator / denominator
# base units (lb for mass, gal for volume, each for count).
_UNITS: dict[str, _Unit] = {
    "oz": _Unit(MASS, _ONE, Decimal("16")),
    "lb": _Unit(MASS, _ONE, _ONE),
    "lbs": _Unit(MASS, _ONE, _ONE),
    "g": _Unit(MASS, _ONE, _GRAMS_PER_LB),
    "kg": _Unit(MASS, Decimal("1000"), _GRAMS_PER_LB),
    "fl oz": _Unit(VOLUME, _ONE, Decimal("128")),
    "pt": _Unit(VOLUME, _ONE, Decimal("8")),
    "qt": _Unit(VOLUME, _ONE, Decimal("4")),
    "gal": _Unit(VOLUME, _ONE, _ONE),
    "ml": _Unit(VOLUME, _ONE, _ML_PER_GAL),
    "l": _Unit(VOLUME, Decimal("1000"), _ML_PER_GAL),
    "ct": _Unit(COUNT, _ONE, _ONE),
    "count": _Unit(COUNT, _ONE, _ONE),
    "each": _Unit(COUNT, _ONE, _ONE),
    "dozen": _Unit(COUNT, Decimal("12"), _ONE),
    "doz": _Unit(COUNT, Decimal("12"), _ONE),
}

# A size expression: an optional multipack count, a number, and a unit; or a
# bare "dozen" or "doz". The lookbehind keeps a number that continues another
# number ("1/2 gal", "2.5") from being read as a size on its own.
_SIZE_PATTERN = re.compile(
    r"(?<![\w./])"
    r"(?:(?P<packs>\d+)\s*(?:x|pk|-\s*pack)\s*)?"
    r"(?P<number>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>fl\.?\s*oz|count|dozen|doz|each|lbs|lb|oz|kg|gal|qt|pt|ml|ct|g|l)"
    r"(?![a-z0-9])"
    r"|(?<![\w./])(?P<bare>dozen|doz)(?![a-z0-9])",
    re.IGNORECASE,
)


@dataclass(frozen=True, kw_only=True)
class ParsedSize:
    """A size expression read from a description.

    Attributes:
        amount: Total amount: the pack count times the number.
        unit: Unit key of the unit table.
    """

    amount: Decimal
    unit: str


@dataclass(frozen=True, kw_only=True)
class PackResolution:
    """Pack size of one item in baseline units, or the fallback reason.

    Attributes:
        pack_size: Amount of one quantity unit in baseline units, or ``None``
            when a fallback applies.
        pack_unit: Unit parsed from the description, or ``None``.
        reason: ``size_unparsed``, ``unit_mismatch``, or
            ``weight_unit_unknown`` when no pack size could be derived.
    """

    pack_size: Decimal | None
    pack_unit: str | None
    reason: str | None


def dimension(unit: str) -> str | None:
    """Return the dimension of ``unit``.

    Args:
        unit: A unit key such as ``lb`` or ``fl oz``; case is ignored.

    Returns:
        str | None: ``mass``, ``volume``, or ``count``; ``None`` for a unit
        outside the table.
    """
    row = _UNITS.get(_unit_key(unit))
    return None if row is None else row.dimension


def convert(amount: Decimal, from_unit: str, to_unit: str) -> Decimal | None:
    """Convert ``amount`` between two units of the same dimension.

    Args:
        amount: The amount in ``from_unit``.
        from_unit: Source unit key.
        to_unit: Target unit key.

    Returns:
        Decimal | None: The amount in ``to_unit``; ``None`` when a unit is
        outside the table or the dimensions differ (mass is never converted
        to volume).
    """
    source = _UNITS.get(_unit_key(from_unit))
    target = _UNITS.get(_unit_key(to_unit))
    if source is None or target is None or source.dimension != target.dimension:
        return None
    # Multiply before dividing so that a ratio with an exact decimal result
    # (for example kg to g) comes out exact.
    numerator = _CONTEXT.multiply(
        _CONTEXT.multiply(amount, source.numerator), target.denominator
    )
    denominator = _CONTEXT.multiply(source.denominator, target.numerator)
    return _CONTEXT.divide(numerator, denominator)


def parse_size(description: str) -> ParsedSize | None:
    """Return the first size expression of ``description``.

    Recognized forms are ``<n> <unit>``, ``<n><unit>``, the multipacks
    ``<k> x <n> <unit>``, ``<k> pk <n> <unit>``, and ``<k>-pack <n> <unit>``,
    the counts ``<n> ct`` and ``<n> count``, and a bare ``dozen`` or ``doz``.

    Args:
        description: The item text as stored.

    Returns:
        ParsedSize | None: The first expression, or ``None`` when the text
        holds none.
    """
    match = _SIZE_PATTERN.search(description)
    if match is None:
        return None
    bare = match.group("bare")
    if bare is not None:
        return ParsedSize(amount=_ONE, unit=_unit_key(bare))
    amount = Decimal(match.group("number"))
    packs = match.group("packs")
    if packs is not None:
        amount = _CONTEXT.multiply(Decimal(packs), amount)
    return ParsedSize(amount=amount, unit=_unit_key(match.group("unit")))


def strip_size_tokens(text: str) -> str:
    """Return ``text`` with every size expression replaced by a space.

    Args:
        text: An item description.

    Returns:
        str: The text without its size expressions; whitespace is not
        collapsed here.
    """
    return _SIZE_PATTERN.sub(" ", text)


def pack_in_baseline_units(
    description: str, quantity: Decimal, baseline_unit: str
) -> PackResolution:
    """Derive the amount of one quantity unit in baseline units (FR-22).

    Args:
        description: The item text as stored; its first size expression is used.
        quantity: The item quantity.
        baseline_unit: Unit of the baseline price.

    Returns:
        PackResolution: The pack size, or the reason no pack size exists.
    """
    baseline_dimension = dimension(baseline_unit)
    size = parse_size(description)
    # Routing: without a parsed size the quantity decides the result; with a
    # parsed size the conversion into the baseline unit decides it.
    if size is None:
        # A fractional quantity is a weight in an unstated unit; it cannot be
        # read as a count, so it is checked before the count rule.
        if quantity != quantity.to_integral_value():
            return PackResolution(
                pack_size=None, pack_unit=None, reason=REASON_WEIGHT_UNIT_UNKNOWN
            )
        if baseline_dimension == COUNT:
            return PackResolution(pack_size=_ONE, pack_unit=None, reason=None)
        return PackResolution(
            pack_size=None, pack_unit=None, reason=REASON_SIZE_UNPARSED
        )
    # Retail text writes fluid ounces as a bare "oz", so "oz" is read as
    # volume only when the baseline is a volume.
    unit = size.unit
    if unit == "oz" and baseline_dimension == VOLUME:
        unit = "fl oz"
    converted = convert(size.amount, unit, baseline_unit)
    if converted is None:
        return PackResolution(
            pack_size=None, pack_unit=size.unit, reason=REASON_UNIT_MISMATCH
        )
    return PackResolution(pack_size=converted, pack_unit=size.unit, reason=None)


def _unit_key(text: str) -> str:
    """Return the unit-table key of a unit spelling.

    Args:
        text: A unit as written, for example ``Fl. Oz`` or ``LB``.

    Returns:
        str: The lowercase key; every spelling of fluid ounces maps to
        ``fl oz``.
    """
    lowered = text.lower()
    if lowered.startswith("fl"):
        return "fl oz"
    return lowered
