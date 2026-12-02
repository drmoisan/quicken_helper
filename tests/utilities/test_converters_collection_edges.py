"""Edge-case tests for the tuple and dict converters in ``COLLECTION_CONVERTERS``.

A recording element converter stands in for ``convert_value`` so the tests can
assert the element type each converter requests.
"""

from __future__ import annotations

import pytest

from quicken_helper.utilities.converters_collection import COLLECTION_CONVERTERS


class RecordingConverter:
    """Element converter that records each ``(target_type, value)`` request.

    It returns the value unchanged, so the collection converter's output equals
    its input elements and the requested target types can be asserted.
    """

    def __init__(self) -> None:
        """Start with no recorded requests."""
        self.requests: list[tuple[object, object]] = []

    def __call__(self, target_type: object, value: object) -> object:
        """Record the request and return ``value``.

        Args:
            target_type: Requested element type.
            value: Element value.

        Returns:
            object: ``value`` unchanged.
        """
        self.requests.append((target_type, value))
        return value


def test_to_tuple_without_type_args() -> None:
    """A bare ``tuple`` target converts each element to ``object``."""
    # Arrange
    converter = RecordingConverter()

    # Act
    result = COLLECTION_CONVERTERS[tuple]((), [1, "a"], converter)

    # Assert
    assert result == (1, "a")
    assert converter.requests == [(object, 1), (object, "a")]


def test_to_dict_rejects_non_iterable_source() -> None:
    """A dict target with a non-iterable, non-mapping source raises ``TypeError``."""
    # Arrange
    converter = RecordingConverter()

    # Act / Assert
    with pytest.raises(TypeError, match="got int"):
        COLLECTION_CONVERTERS[dict]((str, int), 5, converter)
    assert converter.requests == []
