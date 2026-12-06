"""Unit tests for quicken_helper.categories.model."""

from __future__ import annotations

import dataclasses

import pytest

from quicken_helper.categories.model import (
    BIRTHDAY_CATEGORY,
    CHRISTMAS_CATEGORY,
    Category,
    CategoryDefinition,
    CategoryGroup,
)


def _definition() -> CategoryDefinition:
    """Return a two-group definition with three categories."""
    first = CategoryGroup(
        name="Alpha",
        categories=(
            Category(name="Alpha: One", description="d1", rule="r1"),
            Category(name="Alpha: Two", description="d2", rule="r2"),
        ),
    )
    second = CategoryGroup(
        name="Beta",
        categories=(Category(name="Beta: One", description="d3", rule="r3"),),
    )
    return CategoryDefinition(groups=(first, second))


def test_target_constants() -> None:
    """The two date-rule targets carry their fixed names."""
    # Arrange / Act / Assert
    assert BIRTHDAY_CATEGORY == "Celebrations: Birthday"
    assert CHRISTMAS_CATEGORY == "Celebrations: Christmas"


def test_definition_accessors_keep_document_order() -> None:
    """categories, category_names, and the counts reflect the groups in order."""
    # Arrange
    definition = _definition()

    # Act
    names = [category.name for category in definition.categories]

    # Assert
    assert names == ["Alpha: One", "Alpha: Two", "Beta: One"]
    assert definition.category_names() == frozenset(names)
    assert definition.category_count == 3
    assert definition.group_count == 2


@pytest.mark.parametrize("blank", ["", "   ", "\t"])
def test_blank_category_name_rejected(blank: str) -> None:
    """A blank category name raises ValueError."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="category name"):
        Category(name=blank, description="d", rule="r")


@pytest.mark.parametrize("blank", ["", "  "])
def test_blank_group_name_rejected(blank: str) -> None:
    """A blank group name raises ValueError."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="group name"):
        CategoryGroup(name=blank, categories=())


def test_model_is_frozen() -> None:
    """Model instances cannot be mutated."""
    # Arrange
    category = Category(name="Alpha: One", description="d", rule="r")
    field_name = "name"

    # Act / Assert
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(category, field_name, "Alpha: Two")


def test_equal_definitions_compare_equal() -> None:
    """Two definitions built from equal values are equal."""
    # Arrange / Act / Assert
    assert _definition() == _definition()
