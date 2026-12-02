"""Edge-case tests for ``quicken_helper.utilities.converters_scalar``.

Covers invalid decimal text, separator auto-detection in
``clean_number_like_string``, the integer converter's boolean policy and
non-integer text, and ``to_date`` fallbacks: unparseable ISO text, the D/M/Y
heuristic, and Excel serial numbers. The integer converter is reached through
the public ``SCALAR_CONVERTERS`` table, and the boolean policy flag is changed
only through ``monkeypatch``.
"""

from __future__ import annotations

from datetime import date

import pytest

from quicken_helper.utilities import converters_scalar
from quicken_helper.utilities.converters_scalar import (
    SCALAR_CONVERTERS,
    clean_number_like_string,
    to_date,
    to_decimal,
)


def test_to_decimal_rejects_invalid_text() -> None:
    """Text with two decimal points raises ``ValueError`` naming the normalized text."""
    # Act / Assert
    with pytest.raises(ValueError, match="Could not parse Decimal"):
        to_decimal("1.2.3")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1,234", "1234"),
        ("1.5", "1.5"),
        ("1,5", "1.5"),
        ("1,2345", "12345"),
        ("1.234,56", "1234.56"),
        ("1,234.56", "1234.56"),
        ("(12)", "-12"),
        ("789", "789"),
    ],
)
def test_clean_number_like_string_auto_detects_separator(
    text: str, expected: str
) -> None:
    """Without a decimal character, the separator role is inferred from position and count."""
    # Act
    result = clean_number_like_string(text)

    # Assert
    assert result == expected


def test_clean_number_like_string_rejects_invalid_decimal_char() -> None:
    """An unsupported explicit decimal character raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="Invalid decimal_char"):
        clean_number_like_string("1.5", ";")


def test_int_conversion_rejects_bool_when_disallowed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the boolean policy disabled, converting ``True`` to int raises ``ValueError``."""
    # Arrange
    monkeypatch.setattr(converters_scalar, "_ALLOW_BOOL_TO_INT", False)
    to_int = SCALAR_CONVERTERS[int]

    # Act / Assert
    with pytest.raises(ValueError, match="Cannot convert bool to int"):
        to_int(True)


def test_int_conversion_accepts_bool_when_allowed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the boolean policy enabled, ``True`` converts to ``1``."""
    # Arrange
    monkeypatch.setattr(converters_scalar, "_ALLOW_BOOL_TO_INT", True)
    to_int = SCALAR_CONVERTERS[int]

    # Act
    result = to_int(True)

    # Assert
    assert result == 1


def test_int_conversion_rejects_non_integer_string() -> None:
    """A decimal string raises ``ValueError`` from the integer converter."""
    # Arrange
    to_int = SCALAR_CONVERTERS[int]

    # Act / Assert
    with pytest.raises(ValueError, match="Could not parse int"):
        to_int("1.5")


def test_to_date_rejects_unparseable_iso_text() -> None:
    """ISO-like text with a ``T`` that does not parse raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="Unrecognized date format"):
        to_date("2024-13-45T00:00:00")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("31/12/2024", date(2024, 12, 31)),
        ("13/13/2024", date(1900, 1, 1)),
    ],
)
def test_to_date_day_month_year_heuristic(text: str, expected: date) -> None:
    """A first field above 12 is read as the day; an impossible date falls back to the default."""
    # Act
    result = to_date(text, False)

    # Assert
    assert result == expected


def test_to_date_day_month_year_impossible_date_raises() -> None:
    """With raising enabled, an impossible day/month pair raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="Unrecognized date format"):
        to_date("13/13/2024")


def test_to_date_excel_serial_overflow_raises() -> None:
    """A serial number too large for an integer day count raises ``ValueError``."""
    # Arrange
    huge_serial = "9" * 400

    # Act / Assert
    with pytest.raises(ValueError, match="Unrecognized date format"):
        to_date(huge_serial)


@pytest.mark.parametrize(
    ("serial", "expected"),
    [("45", date(1900, 2, 14)), ("61", date(1900, 3, 1))],
)
def test_to_date_excel_serial_below_sixty(serial: str, expected: date) -> None:
    """Serials below 60 map directly; serials from 60 skip Excel's fictitious leap day."""
    # Act
    result = to_date(serial)

    # Assert
    assert result == expected
