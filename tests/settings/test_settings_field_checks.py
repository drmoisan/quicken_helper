"""Tests for the field reader and value checks of ``quicken_helper.settings.field_checks``."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from quicken_helper.settings import validation
from quicken_helper.settings.field_checks import (
    FieldError,
    FieldReader,
    check_bool,
    check_date,
    check_int,
    check_literal,
    check_non_empty,
    check_non_empty_or_null,
    check_threshold,
)

Check = Callable[[object], str | None]


def test_field_error_is_shared_with_validation() -> None:
    """``validation.FieldError`` is the class defined in ``field_checks``."""
    # Arrange
    expected = FieldError

    # Act
    actual = vars(validation)["FieldError"]

    # Assert
    assert actual is expected, "validation must re-use the field_checks FieldError"


def test_reader_section_reports_unknown_keys_and_non_objects() -> None:
    """A section returns its mapping, flags unknown keys, and rejects a non-object."""
    # Arrange
    reader = FieldReader()
    root: dict[str, object] = {"good": {"known": 1, "typo": 2}, "bad": 3}

    # Act
    good = reader.section(root, "good", "top.", ("known",))
    bad = reader.section(root, "bad", "top.", ("known",))
    missing = reader.section(root, "absent", "top.", ("known",))

    # Assert
    assert good == {"known": 1, "typo": 2}
    assert bad == {}
    assert missing == {}
    assert reader.errors == [
        FieldError("top.good.typo", "unknown key"),
        FieldError("top.bad", "must be an object"),
    ]


def test_reader_read_returns_value_default_or_records_error() -> None:
    """A valid value is returned; a missing one takes the default; an invalid one fails."""
    # Arrange
    reader = FieldReader()
    mapping: dict[str, object] = {"ok": True, "wrong": "yes"}

    # Act
    values = (
        reader.read(mapping, "ok", "s.ok", False, check_bool),
        reader.read(mapping, "absent", "s.absent", False, check_bool),
        reader.read(mapping, "wrong", "s.wrong", False, check_bool),
    )

    # Assert
    assert values == (True, False, False)
    assert reader.errors == [FieldError("s.wrong", "must be a boolean")]


@pytest.mark.parametrize(
    ("check", "value", "expected"),
    [
        (check_int(1, 3), 2, None),
        (check_int(1, 3), 1, None),
        (check_int(1, 3), 3, None),
        (check_int(1, 3), 0, "must be between 1 and 3"),
        (check_int(1, 3), 4, "must be between 1 and 3"),
        (check_int(1, 3), True, "must be an integer"),
        (check_int(1, 3), "2", "must be an integer"),
        (check_bool, False, None),
        (check_bool, 0, "must be a boolean"),
        (check_non_empty, "x", None),
        (check_non_empty, "  ", "must not be empty"),
        (check_non_empty, 5, "must be a string"),
        (check_non_empty_or_null, None, None),
        (check_non_empty_or_null, "", "must not be empty"),
        (check_literal("a", "b"), "b", None),
        (check_literal("a", "b"), "c", "must be one of a, b"),
        (check_literal("a", "b"), 1, "must be one of a, b"),
        (check_date, "2025-06-01", None),
        (check_date, "2025-02-30", "must be a valid calendar date"),
        (check_date, "2025-6-1", "must be a YYYY-MM-DD date"),
        (check_date, 20250601, "must be a YYYY-MM-DD date"),
        (check_threshold, "0", None),
        (check_threshold, "1", None),
        (check_threshold, "0.75", None),
        (check_threshold, "1.01", "must be between 0 and 1"),
        (check_threshold, "-0.1", "must be between 0 and 1"),
        (check_threshold, "1e-1", "must be a decimal string"),
        (check_threshold, 0.5, "must be a decimal string"),
    ],
)
def test_checks_return_reason_or_none(
    check: Check, value: object, expected: str | None
) -> None:
    """Each check returns ``None`` for a valid value and its reason otherwise."""
    # Act
    reason = check(value)

    # Assert
    assert reason == expected, f"value {value!r}: expected {expected!r}, got {reason!r}"
