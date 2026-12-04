"""Immutable model of a category definition.

A definition is an ordered tuple of groups; each group holds an ordered tuple of
categories. The two date-rule targets are the only category names that the
production code of this package names directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

BIRTHDAY_CATEGORY: Final[str] = "Celebrations: Birthday"
CHRISTMAS_CATEGORY: Final[str] = "Celebrations: Christmas"
NAME_SEPARATOR: Final[str] = ": "


def _require_name(kind: str, name: str) -> None:
    """Raise ``ValueError`` when a name is blank.

    Args:
        kind: The kind of object named, used in the error message.
        name: The name to check.

    Raises:
        ValueError: When the name is empty or whitespace only.
    """
    if not name.strip():
        raise ValueError(f"{kind} name must not be blank")


@dataclass(frozen=True, slots=True)
class Category:
    """One category of the definition.

    Attributes:
        name: The full category name, segments separated by ``": "``.
        description: The short description shown to the user.
        rule: The categorization rule text.
    """

    name: str
    description: str
    rule: str

    def __post_init__(self) -> None:
        """Reject a blank category name."""
        _require_name("category", self.name)


@dataclass(frozen=True, slots=True)
class CategoryGroup:
    """A named group of categories in document order.

    Attributes:
        name: The group identifier.
        categories: The categories of the group in document order.
    """

    name: str
    categories: tuple[Category, ...]

    def __post_init__(self) -> None:
        """Reject a blank group name."""
        _require_name("group", self.name)


@dataclass(frozen=True, slots=True)
class CategoryDefinition:
    """A complete category definition.

    Attributes:
        groups: The groups in document order.
    """

    groups: tuple[CategoryGroup, ...]

    @property
    def categories(self) -> tuple[Category, ...]:
        """Return every category in document order."""
        # Flatten the groups in order so the result keeps document order.
        return tuple(category for group in self.groups for category in group.categories)

    def category_names(self) -> frozenset[str]:
        """Return the set of every category name."""
        # Collect the names of all categories for membership checks.
        return frozenset(category.name for category in self.categories)

    @property
    def category_count(self) -> int:
        """Return the number of categories across all groups."""
        # Sum the group sizes instead of building the flattened tuple.
        return sum(len(group.categories) for group in self.groups)

    @property
    def group_count(self) -> int:
        """Return the number of groups."""
        return len(self.groups)
