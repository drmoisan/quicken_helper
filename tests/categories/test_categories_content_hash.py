"""Unit tests for quicken_helper.categories.content_hash."""

from __future__ import annotations

import re
from importlib.resources import files
from pathlib import Path

import pytest

from quicken_helper.categories.content_hash import canonical_json, compute_content_hash
from quicken_helper.categories.model import CategoryDefinition
from quicken_helper.categories.parser import serialize_definition
from quicken_helper.categories.validator import load_definition

REPO_ROOT = Path(__file__).resolve().parents[2]
EPIC_INPUT = REPO_ROOT / ".dev/epics/all-in-one-helper/inputs/categories-definition.xml"
BASE = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    "<MECECategories>\n"
    '  <Group name="Celebrations">\n'
    '    <Category name="Celebrations: Birthday" description="Birthday" rule="Party."/>\n'
    '    <Category name="Celebrations: Christmas" description="Christmas" rule="Tree."/>\n'
    '    <Category name="Celebrations: Gift" description="Gift" rule="Other gifts."/>\n'
    "  </Group>\n"
    "</MECECategories>\n"
)


def _definition(text: str | bytes) -> CategoryDefinition:
    """Load ``text`` and return its definition, failing when it does not load."""
    data = text.encode("utf-8") if isinstance(text, str) else text
    result = load_definition(data)
    assert result.definition is not None, result.validation.issues
    return result.definition


def test_hash_shape() -> None:
    """The hash is 64 lowercase hexadecimal characters."""
    # Arrange / Act
    digest = compute_content_hash(_definition(BASE))

    # Assert
    assert re.fullmatch(r"[0-9a-f]{64}", digest)


def test_canonical_json_key_order_and_compact_form() -> None:
    """Canonical JSON is compact, ordered, and keeps non-ASCII characters."""
    # Arrange
    definition = _definition(BASE.replace("Other gifts.", "Gifts ’n more."))

    # Act
    text = canonical_json(definition).decode("utf-8")

    # Assert
    assert text.startswith('{"groups":[{"name":"Celebrations","categories":[{"name":')
    assert '"description":"Birthday","rule":"Party."' in text
    assert "’" in text
    assert '", "' not in text and '": "' not in text


@pytest.mark.parametrize(
    "variant",
    [
        pytest.param(BASE.encode("utf-8"), id="lf"),
        pytest.param(BASE.replace("\n", "\r\n").encode("utf-8"), id="crlf"),
        pytest.param(b"\xef\xbb\xbf" + BASE.encode("utf-8"), id="bom"),
        pytest.param(
            BASE.replace("    <Category", "\t\t<Category").encode("utf-8"),
            id="indentation",
        ),
        pytest.param(
            BASE.replace(
                'name="Celebrations: Birthday" description="Birthday" rule="Party."',
                'rule="Party." name="Celebrations: Birthday" description="Birthday"',
            ).encode("utf-8"),
            id="attribute-order",
        ),
        pytest.param(
            BASE.replace("  <Group", "  <!-- note -->\n  <Group").encode("utf-8"),
            id="comment",
        ),
        pytest.param(
            BASE.replace(
                "<MECECategories>", '<?xml-stylesheet href="x.xsl"?>\n<MECECategories>'
            ).encode("utf-8"),
            id="processing-instruction",
        ),
    ],
)
def test_hash_invariant_under_formatting(variant: bytes) -> None:
    """Formatting-only changes leave the hash unchanged."""
    # Arrange
    expected = compute_content_hash(_definition(BASE))

    # Act
    actual = compute_content_hash(_definition(variant))

    # Assert
    assert actual == expected


@pytest.mark.parametrize(
    "variant",
    [
        pytest.param(BASE.replace("Other gifts.", "Other presents."), id="rule-text"),
        pytest.param(
            BASE.replace("Celebrations: Gift", "Celebrations: Gifts"),
            id="category-name",
        ),
        pytest.param(
            BASE.replace(
                '    <Category name="Celebrations: Birthday" description="Birthday" rule="Party."/>\n'
                '    <Category name="Celebrations: Christmas" description="Christmas" rule="Tree."/>\n',
                '    <Category name="Celebrations: Christmas" description="Christmas" rule="Tree."/>\n'
                '    <Category name="Celebrations: Birthday" description="Birthday" rule="Party."/>\n',
            ),
            id="reordered-categories",
        ),
    ],
)
def test_hash_changes_with_content(variant: str) -> None:
    """A content change or a reorder changes the hash."""
    # Arrange
    base = compute_content_hash(_definition(BASE))

    # Act
    changed = compute_content_hash(_definition(variant))

    # Assert
    assert variant != BASE
    assert changed != base


def test_package_data_matches_epic_input() -> None:
    """The package data and the committed epic input hash equally."""
    # Arrange
    package = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )

    # Act
    package_hash = compute_content_hash(_definition(package.read_bytes()))
    epic_hash = compute_content_hash(_definition(EPIC_INPUT.read_bytes()))

    # Assert
    assert package_hash == epic_hash


def test_serialized_definition_hash_equal() -> None:
    """The serialized shipped definition reloads with an equal hash."""
    # Arrange
    package = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )
    definition = _definition(package.read_bytes())

    # Act
    reloaded = _definition(serialize_definition(definition))

    # Assert
    assert compute_content_hash(reloaded) == compute_content_hash(definition)
