"""Field errors, the error-collecting reader, and the value checks of settings validation.

``quicken_helper.settings.validation`` composes these pieces into the parser of
the settings document:

- ``FieldError`` names one invalid field with its dotted key and a reason.
- ``FieldReader`` reads values out of nested mappings, records an error for
  every invalid value, reports unknown keys of a section, and returns the
  default for a missing or invalid value.
- The ``check_*`` functions return the reason a value is invalid, or ``None``.

The module performs no I/O.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import cast

_DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_DECIMAL_PATTERN = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
_MISSING = object()


@dataclass(frozen=True)
class FieldError:
    """One validation error.

    Attributes:
        field: The dotted key of the invalid field (for example ``storage.postgres.port``).
        reason: A human-readable reason; never holds a secret.
    """

    field: str
    reason: str


class FieldReader:
    """Collects field errors while reading typed values out of nested mappings.

    Each read returns the value when it is valid and the default otherwise,
    recording an error for the dotted field. Missing keys take the default
    without an error, so an older settings file stays valid.

    Attributes:
        errors: The errors collected so far, in read order.
    """

    def __init__(self) -> None:
        """Start with no errors."""
        self.errors: list[FieldError] = []

    def fail(self, field: str, reason: str) -> None:
        """Record one error.

        Args:
            field: The dotted field name.
            reason: The reason text.
        """
        self.errors.append(FieldError(field, reason))

    def section(
        self,
        parent: Mapping[str, object],
        key: str,
        prefix: str,
        known: tuple[str, ...],
    ) -> Mapping[str, object]:
        """Return a nested object and report its unknown keys.

        Args:
            parent: The containing mapping.
            key: The section key.
            prefix: The dotted prefix of the parent (empty at top level).
            known: The keys the section may contain.

        Returns:
            Mapping[str, object]: The section, or an empty mapping when it is
            missing or not an object.
        """
        name = f"{prefix}{key}"
        value = parent.get(key, _MISSING)
        if value is _MISSING:
            return {}
        if not isinstance(value, dict):
            self.fail(name, "must be an object")
            return {}
        section = cast("dict[str, object]", value)
        # Every key outside the section's schema is an error, so typos surface.
        for extra_key in section:
            if extra_key not in known:
                self.fail(f"{name}.{extra_key}", "unknown key")
        return section

    def read(
        self,
        mapping: Mapping[str, object],
        key: str,
        field: str,
        default: object,
        check: Callable[[object], str | None],
    ) -> object:
        """Return a validated value, or the default when missing or invalid.

        Args:
            mapping: The section mapping.
            key: The key within the section.
            field: The dotted field name for errors.
            default: The value used when the key is missing or invalid.
            check: Returns an error reason, or ``None`` when the value is valid.

        Returns:
            object: The value or the default.
        """
        value = mapping.get(key, _MISSING)
        if value is _MISSING:
            return default
        reason = check(value)
        if reason is not None:
            self.fail(field, reason)
            return default
        return value


def check_int(low: int, high: int) -> Callable[[object], str | None]:
    """Return a check for an integer in ``low``..``high`` (a ``bool`` is not an integer).

    Args:
        low: The inclusive minimum.
        high: The inclusive maximum.

    Returns:
        Callable[[object], str | None]: The check.
    """

    def check(value: object) -> str | None:
        """Return the reason the value is not an integer in range, or ``None``."""
        if isinstance(value, bool) or not isinstance(value, int):
            return "must be an integer"
        if not low <= value <= high:
            return f"must be between {low} and {high}"
        return None

    return check


def check_bool(value: object) -> str | None:
    """Return the reason ``value`` is not a boolean, or ``None``."""
    return None if isinstance(value, bool) else "must be a boolean"


def check_non_empty(value: object) -> str | None:
    """Return the reason ``value`` is not a non-empty string, or ``None``."""
    if not isinstance(value, str):
        return "must be a string"
    return None if value.strip() else "must not be empty"


def check_non_empty_or_null(value: object) -> str | None:
    """Return the reason ``value`` is neither ``None`` nor a non-empty string."""
    return None if value is None else check_non_empty(value)


def check_literal(*allowed: str) -> Callable[[object], str | None]:
    """Return a check that accepts exactly the ``allowed`` strings.

    Args:
        *allowed: The accepted literals.

    Returns:
        Callable[[object], str | None]: The check.
    """

    def check(value: object) -> str | None:
        """Return the reason the value is not an allowed literal, or ``None``."""
        if isinstance(value, str) and value in allowed:
            return None
        return "must be one of " + ", ".join(allowed)

    return check


def check_date(value: object) -> str | None:
    """Return the reason ``value`` is not a valid ``YYYY-MM-DD`` date string."""
    if not isinstance(value, str) or not _DATE_PATTERN.match(value):
        return "must be a YYYY-MM-DD date"
    try:
        date.fromisoformat(value)
    except ValueError:
        return "must be a valid calendar date"
    return None


def check_threshold(value: object) -> str | None:
    """Return the reason ``value`` is not a decimal string in 0..1."""
    if not isinstance(value, str) or not _DECIMAL_PATTERN.match(value):
        return "must be a decimal string"
    # The pattern admits only plain decimal literals, so the conversion is exact.
    number = Decimal(value)
    return None if Decimal(0) <= number <= Decimal(1) else "must be between 0 and 1"
