"""Unit tests for the pre-parse steps and serializer of quicken_helper.categories.parser."""

from __future__ import annotations

from importlib.resources import files

import pytest

from quicken_helper.categories.model import (
    Category,
    CategoryDefinition,
    CategoryGroup,
)
from quicken_helper.categories.parser import MAX_DEFINITION_BYTES, serialize_definition
from quicken_helper.categories.validator import load_definition

GROUP = (
    '<Group name="Celebrations">'
    '<Category name="Celebrations: Birthday" description="Birthday" rule="Party costs."/>'
    '<Category name="Celebrations: Christmas" description="Christmas" '
    'rule="Not Celebrations: Birthday."/>'
    "</Group>"
)
VALID = f'<?xml version="1.0" encoding="UTF-8"?>\n<MECECategories>{GROUP}</MECECategories>\n'


def _shipped_bytes() -> bytes:
    """Return the bytes of the shipped package data file."""
    resource = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )
    return resource.read_bytes()


def _padded(size: int) -> bytes:
    """Return a valid definition padded with a comment to exactly ``size`` bytes."""
    base = VALID.replace("</MECECategories>", "<!---->" + "</MECECategories>")
    padding = size - len(base.encode("utf-8"))
    return base.replace("<!---->", "<!--" + "x" * padding + "-->").encode("utf-8")


POSITIVE_INPUTS = {
    "too_large": VALID.encode("utf-8"),
    "encoding_invalid": VALID.replace("Party costs.", "Party’s costs.").encode("utf-8"),
    "dtd_forbidden": VALID.replace("Party costs.", "No DOCTYPE or ENTITY here.").encode(
        "utf-8"
    ),
    "xml_malformed": VALID.encode("utf-8"),
}


@pytest.mark.parametrize("code", sorted(POSITIVE_INPUTS))
def test_preparse_code_positive(code: str) -> None:
    """Input near each pre-parse rule yields no issue with that code."""
    # Arrange
    data = POSITIVE_INPUTS[code]

    # Act
    result = load_definition(data)

    # Assert
    assert [issue for issue in result.validation.issues if issue.code == code] == []
    assert result.validation.valid


NEGATIVE_INPUTS: dict[str, tuple[bytes, tuple[str, ...]]] = {
    "too_large": (
        b"x" * (MAX_DEFINITION_BYTES + 1),
        ("1048577 bytes", "1048576 bytes"),
    ),
    "encoding_invalid": (b"<ab>\xff</ab>", ("byte offset 4",)),
    "dtd_forbidden": (
        ("<!DOCTYPE MECECategories>" + VALID.split("\n", 1)[1]).encode("utf-8"),
        ("<!DOCTYPE",),
    ),
    "xml_malformed": (
        b"<MECECategories>\n<Group></MECECategories>",
        ("line 2, column",),
    ),
}


@pytest.mark.parametrize("code", sorted(NEGATIVE_INPUTS))
def test_preparse_code_negative(code: str) -> None:
    """Each pre-parse failure is the only issue, at path / with its reason content."""
    # Arrange
    data, reason_parts = NEGATIVE_INPUTS[code]

    # Act
    result = load_definition(data)

    # Assert
    assert result.definition is None
    assert len(result.validation.issues) == 1
    issue = result.validation.issues[0]
    assert (issue.code, issue.element_path) == (code, "/")
    # Every expected fragment of the reason must be present.
    for part in reason_parts:
        assert part in issue.reason


def test_size_limit_boundary() -> None:
    """1,048,576 bytes pass the size check; 1,048,577 bytes yield too_large."""
    # Arrange
    at_limit = _padded(MAX_DEFINITION_BYTES)
    over_limit = _padded(MAX_DEFINITION_BYTES + 1)

    # Act
    accepted = load_definition(at_limit)
    rejected = load_definition(over_limit)

    # Assert
    assert len(at_limit) == MAX_DEFINITION_BYTES
    assert accepted.validation.valid
    assert [issue.code for issue in rejected.validation.issues] == ["too_large"]


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(b"\xef\xbb\xbf" + VALID.encode("utf-8"), id="bom"),
        pytest.param(VALID.replace("\n", "\r\n").encode("utf-8"), id="crlf"),
        pytest.param(
            VALID.replace(
                "\n", '\n<?xml-stylesheet type="text/xsl" href="Categories.xsl"?>\n', 1
            ).encode("utf-8"),
            id="stylesheet",
        ),
    ],
)
def test_bom_crlf_and_stylesheet_load_clean(data: bytes) -> None:
    """A BOM, CRLF line endings, and a stylesheet instruction load without issues."""
    # Arrange / Act
    result = load_definition(data)

    # Assert
    assert result.validation.issues == ()
    assert result.definition is not None


@pytest.mark.parametrize(
    ("data", "construct"),
    [
        pytest.param(
            ("<!DOCTYPE MECECategories>" + VALID.split("\n", 1)[1]).encode("utf-8"),
            "<!DOCTYPE",
            id="doctype",
        ),
        pytest.param(
            VALID.replace(
                "</MECECategories>", "<!-- <!ENTITY e 'v'> --></MECECategories>"
            ).encode("utf-8"),
            "<!ENTITY",
            id="entity",
        ),
    ],
)
def test_entity_and_doctype_forbidden(data: bytes, construct: str) -> None:
    """A DOCTYPE or ENTITY declaration yields dtd_forbidden naming the construct."""
    # Arrange / Act
    result = load_definition(data)

    # Assert
    assert [issue.code for issue in result.validation.issues] == ["dtd_forbidden"]
    assert result.validation.issues[0].reason == f"found {construct}"


def test_serialize_round_trip_shipped_default() -> None:
    """Loading the serialized shipped definition returns an equal definition."""
    # Arrange
    original = load_definition(_shipped_bytes()).definition
    assert original is not None

    # Act
    reloaded = load_definition(serialize_definition(original).encode("utf-8"))

    # Assert
    assert reloaded.validation.valid
    assert reloaded.definition == original


def test_serialize_escapes_special_characters() -> None:
    """Quotes, markup characters, tabs, and line breaks survive a round trip."""
    # Arrange
    special = 'Tab\there "quoted" & <tag>\nnext line\rend'
    definition = CategoryDefinition(
        groups=(
            CategoryGroup(
                name="Celebrations",
                categories=(
                    Category(
                        name="Celebrations: Birthday", description=special, rule="r"
                    ),
                    Category(name="Celebrations: Christmas", description="d", rule="r"),
                ),
            ),
        )
    )

    # Act
    text = serialize_definition(definition)
    reloaded = load_definition(text.encode("utf-8"))

    # Assert
    assert "&#9;" in text and "&#10;" in text and "&quot;" in text
    assert reloaded.definition == definition
