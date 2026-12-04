"""Unit tests for the structural and semantic rules of quicken_helper.categories.validator."""

from __future__ import annotations

from importlib.resources import files

import pytest

from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categories.validator import (
    DefinitionLoadResult,
    ValidationIssue,
    ValidationResult,
    load_definition,
)

BIRTHDAY = '<Category name="Celebrations: Birthday" description="Birthday" rule="Party costs."/>'
CHRISTMAS = (
    '<Category name="Celebrations: Christmas" description="Christmas" '
    'rule="Not Celebrations: Birthday."/>'
)
GROUP = f'<Group name="Celebrations">{BIRTHDAY}{CHRISTMAS}</Group>'
ROOT = "/MECECategories"
GROUP_PATH = f"{ROOT}/Group[1][@name='Celebrations']"
BIRTHDAY_PATH = f"{GROUP_PATH}/Category[1][@name='Celebrations: Birthday']"
CHRISTMAS_PATH = f"{GROUP_PATH}/Category[2][@name='Celebrations: Christmas']"


def _doc(body: str) -> bytes:
    """Return a definition document whose root holds ``body``."""
    return f"<MECECategories>{body}</MECECategories>".encode()


def _issues(data: bytes, code: str) -> list[ValidationIssue]:
    """Return the issues of ``data`` that carry ``code``."""
    # Keep only the issues of the code under test.
    return [
        issue for issue in load_definition(data).validation.issues if issue.code == code
    ]


POSITIVE: dict[str, bytes] = {
    "root_invalid": _doc(GROUP),
    "unexpected_element": _doc(f"<!-- note --><?pi data?>{GROUP}"),
    "unexpected_text": _doc(f"\n  {GROUP}\n"),
    "missing_attribute": _doc(GROUP.replace("<Category ", '<Category extra="x" ', 1)),
    "empty_attribute": _doc(
        GROUP.replace('description="Birthday"', 'description="  x  "')
    ),
    "empty_group": _doc(GROUP),
    "duplicate_group_name": _doc(
        GROUP
        + '<Group name="Food"><Category name="Food: Snacks" description="d" rule="r"/>'
        "</Group>"
    ),
    "duplicate_category_name": _doc(
        GROUP.replace('description="Christmas"', 'description="Birthday"')
    ),
}


@pytest.mark.parametrize("code", sorted(POSITIVE))
def test_structural_code_positive(code: str) -> None:
    """Input near each structural rule yields no issue with that code."""
    # Arrange
    data = POSITIVE[code]

    # Act
    result = load_definition(data)

    # Assert
    assert _issues(data, code) == []
    assert result.validation.valid


NEGATIVE: dict[str, tuple[bytes, str, str]] = {
    "root_invalid": (
        b"<Root/>",
        "/Root",
        "root tag is 'Root'; expected 'MECECategories'",
    ),
    "unexpected_element": (_doc(GROUP + "<Note/>"), f"{ROOT}/Note[2]", "Note"),
    "unexpected_text": (_doc(f"stray text{GROUP}"), ROOT, "stray text"),
    "missing_attribute": (
        _doc(GROUP.replace(' rule="Party costs."', "")),
        f"{BIRTHDAY_PATH}/@rule",
        "rule",
    ),
    "empty_attribute": (
        _doc(GROUP.replace('description="Birthday"', 'description=" \t "')),
        f"{BIRTHDAY_PATH}/@description",
        "description",
    ),
    "empty_group": (
        _doc(GROUP + '<Group name="Food"></Group>'),
        f"{ROOT}/Group[2][@name='Food']",
        "Food",
    ),
    "duplicate_group_name": (
        _doc(
            GROUP + '<Group name="Celebrations">'
            '<Category name="Celebrations: Gift" description="d" rule="r"/></Group>'
        ),
        f"{ROOT}/Group[2][@name='Celebrations']",
        f"'Celebrations' first used at {GROUP_PATH}",
    ),
    "duplicate_category_name": (
        _doc(GROUP.replace("</Group>", BIRTHDAY + "</Group>")),
        f"{GROUP_PATH}/Category[3][@name='Celebrations: Birthday']",
        f"'Celebrations: Birthday' first used at {BIRTHDAY_PATH}",
    ),
}


@pytest.mark.parametrize("code", sorted(NEGATIVE))
def test_structural_code_negative(code: str) -> None:
    """Each structural rule reports its code, full element path, and reason."""
    # Arrange
    data, path, reason = NEGATIVE[code]

    # Act
    result = load_definition(data)
    issues = _issues(data, code)

    # Assert
    assert result.definition is None
    assert [(issue.element_path, issue.reason) for issue in issues] == [(path, reason)]


def test_text_inside_group_and_category_and_tail_reported() -> None:
    """Text inside a group, inside a category, and after a child is reported."""
    # Arrange
    body = GROUP.replace(
        'rule="Party costs."/>', 'rule="Party costs.">inner</Category>'
    )
    body = body.replace(
        '<Group name="Celebrations">', '<Group name="Celebrations">lead'
    )
    data = _doc(body + "tail")

    # Act
    issues = _issues(data, "unexpected_text")

    # Assert
    assert [(issue.element_path, issue.reason) for issue in issues] == [
        (ROOT, "tail"),
        (GROUP_PATH, "lead"),
        (BIRTHDAY_PATH, "inner"),
    ]


def test_unexpected_text_reason_truncated_to_40_characters() -> None:
    """Long stray text is quoted with its first 40 characters."""
    # Arrange
    data = _doc("y" * 50 + GROUP)

    # Act
    issues = _issues(data, "unexpected_text")

    # Assert
    assert [issue.reason for issue in issues] == ["y" * 40]


def test_unknown_attribute_ignored() -> None:
    """Unknown attributes on Group and Category are ignored (D-V1)."""
    # Arrange
    body = GROUP.replace(
        '<Group name="Celebrations">', '<Group id="7" name="Celebrations">'
    )
    data = _doc(body.replace("<Category ", '<Category color="red" '))

    # Act
    result = load_definition(data)

    # Assert
    assert result.validation.issues == ()


def test_unknown_element_rejected() -> None:
    """An element inside a category or a non-category inside a group is rejected."""
    # Arrange
    body = GROUP.replace(
        'rule="Party costs."/>', 'rule="Party costs."><Note/></Category>'
    )
    data = _doc(body.replace("</Group>", "<Item/></Group>"))

    # Act
    issues = _issues(data, "unexpected_element")

    # Assert
    assert [(issue.element_path, issue.reason) for issue in issues] == [
        (f"{BIRTHDAY_PATH}/Note[1]", "Note"),
        (f"{GROUP_PATH}/Item[3]", "Item"),
    ]


def test_group_prefix_normalized_match() -> None:
    """Group MedicalAndFitness accepts category Medical & Fitness: Dentist (D-V2)."""
    # Arrange
    data = _doc(
        GROUP + '<Group name="MedicalAndFitness">'
        '<Category name="Medical &amp; Fitness: Dentist" description="d" rule="r"/></Group>'
    )

    # Act / Assert
    assert _issues(data, "group_prefix_mismatch") == []
    assert load_definition(data).validation.valid


def test_group_prefix_mismatch() -> None:
    """A category whose normalized first segment differs from its group is reported."""
    # Arrange
    data = _doc(
        GROUP
        + '<Group name="Food"><Category name="Fod: Snacks" description="d" rule="r"/>'
        "</Group>"
    )

    # Act
    issues = _issues(data, "group_prefix_mismatch")

    # Assert
    assert [(issue.element_path, issue.reason) for issue in issues] == [
        (
            f"{ROOT}/Group[2][@name='Food']/Category[1][@name='Fod: Snacks']/@name",
            "'Fod' does not match 'Food'",
        ),
    ]


@pytest.mark.parametrize("attribute", ["rule", "description"])
def test_unresolved_reference_issue(attribute: str) -> None:
    """An unresolved reference in rule or description names the truncated fragment."""
    # Arrange
    text = "See Celebrations: Party Favors, and more."
    body = GROUP.replace(
        f'{attribute}="{"Not Celebrations: Birthday." if attribute == "rule" else "Christmas"}"',
        f'{attribute}="{text}"',
    )
    data = _doc(body)

    # Act
    issues = _issues(data, "unresolved_reference")

    # Assert
    assert [(issue.element_path, issue.reason) for issue in issues] == [
        (
            f"{CHRISTMAS_PATH}/@{attribute}",
            "no category matches 'Celebrations: Party Favors'",
        )
    ]


def test_attribute_values_stripped_into_model() -> None:
    """Padded names, descriptions, and rules load clean and enter the model stripped."""
    # Arrange
    body = (
        '<Group name=" \tCelebrations  ">'
        '<Category name="  Celebrations: Birthday\t" description=" Birthday " '
        'rule="\t Party costs. "/>'
        f"{CHRISTMAS}</Group>"
    )

    # Act
    result = load_definition(_doc(body))

    # Assert
    assert result.validation.issues == ()
    assert result.definition is not None
    group = result.definition.groups[0]
    first = group.categories[0]
    assert (group.name, first.name, first.description, first.rule) == (
        "Celebrations",
        "Celebrations: Birthday",
        "Birthday",
        "Party costs.",
    )


@pytest.mark.parametrize("target", [BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY])
@pytest.mark.parametrize("present", [True, False])
def test_missing_date_rule_target(target: str, present: bool) -> None:
    """Each date-rule target is required; its absence is reported by name."""
    # Arrange
    body = (
        GROUP
        if present
        else GROUP.replace(f'name="{target}"', 'name="Celebrations: Gift"')
    )

    # Act
    issues = _issues(_doc(body), "missing_date_rule_target")

    # Assert
    expected = [] if present else [(ROOT, target)]
    assert [(issue.element_path, issue.reason) for issue in issues] == expected


def test_issues_collected_and_definition_none() -> None:
    """Every structural and semantic issue is collected in one result."""
    # Arrange
    body = (
        "stray"
        '<Group name="Celebrations"><Category name="Celebrations: Birthday" '
        'description="" rule="See Celebrations: Nothing."/></Group>'
        "<Extra/>"
    )

    # Act
    result = load_definition(_doc(body))

    # Assert
    assert result.definition is None
    assert [issue.code for issue in result.validation.issues] == [
        "unexpected_text",
        "empty_attribute",
        "unexpected_element",
        "missing_date_rule_target",
        "missing_date_rule_target",
    ]


def test_semantic_issues_without_structural_issues() -> None:
    """An unresolved reference alone still rejects the definition."""
    # Arrange
    data = _doc(GROUP.replace("Party costs.", "See Celebrations: Nothing."))

    # Act
    result = load_definition(data)

    # Assert
    assert result.definition is None
    assert [issue.code for issue in result.validation.issues] == [
        "unresolved_reference"
    ]


def test_unnamed_group_reports_and_skips_prefix_rule() -> None:
    """A group without a name reports missing_attribute and an unnamed empty group."""
    # Arrange
    data = _doc(
        GROUP
        + "<Group></Group>"
        + '<Group><Category name="X: Y" description="d" rule="r"/></Group>'
    )

    # Act
    result = load_definition(data)

    # Assert
    codes = [(issue.code, issue.reason) for issue in result.validation.issues]
    assert ("empty_group", "(unnamed)") in codes
    assert [code for code, _ in codes].count("missing_attribute") == 2
    assert "group_prefix_mismatch" not in [code for code, _ in codes]


def test_shipped_default_loads() -> None:
    """The shipped package data loads with 82 categories, 18 groups, and no issues."""
    # Arrange
    resource = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )

    # Act
    result = load_definition(resource.read_bytes())

    # Assert
    assert result.validation.issues == ()
    assert result.definition is not None
    assert result.definition.category_count == 82
    assert result.definition.group_count == 18
    assert {BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY} <= result.definition.category_names()


def test_load_result_invariant_enforced() -> None:
    """A load result with an inconsistent definition and validation is rejected."""
    # Arrange
    issue = ValidationIssue(code="empty_group", element_path="/", reason="x")

    # Act / Assert
    with pytest.raises(ValueError, match="exactly when"):
        DefinitionLoadResult(None, ValidationResult(()))
    assert not DefinitionLoadResult(None, ValidationResult((issue,))).validation.valid


def test_issue_code_required() -> None:
    """A validation issue with a blank code is rejected."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="issue code"):
        ValidationIssue(code="", element_path="/", reason="x")
