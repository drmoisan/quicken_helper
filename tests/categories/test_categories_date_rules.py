"""Unit tests for quicken_helper.categories.date_rules: boundary matrix and purity."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from datetime import date
from importlib.resources import files
from pathlib import Path

import pytest

import quicken_helper.categories.date_rules as date_rules_module
from quicken_helper.categories.date_rules import (
    CategoryDecision,
    DateRuleOutcome,
    ItemAttributes,
    NoDecision,
    ReviewFlag,
    ReviewReason,
    evaluate_date_rules,
)
from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    Gender,
    MonthDay,
)
from quicken_helper.categories.validator import load_definition

BIRTHDAY = CategoryDecision(BIRTHDAY_CATEGORY)
CHRISTMAS = CategoryDecision(CHRISTMAS_CATEGORY)
NONE = NoDecision()
ALL_ROWS = {"T0", "U1", "C1", "C2", "C3", "C4", "C5", "F", "H1", "H2", "H3", "H4"}


def _review(reason: ReviewReason) -> ReviewFlag:
    """Return a review flag with ``reason``."""
    return ReviewFlag(reason)


DEC = _review(ReviewReason.DECEMBER_BIRTHDAY_PRE_CHRISTMAS)
OVERLAP = _review(ReviewReason.BIRTHDAY_CHRISTMAS_OVERLAP)
HOSTING = _review(ReviewReason.EVENT_HOSTING_PRE_CHRISTMAS)
UNKNOWN = _review(ReviewReason.UNKNOWN_CHILD_LABEL)


@dataclass(frozen=True)
class Case:
    """One boundary-matrix row.

    Attributes:
        birthday: Child-1's birthday as (month, day).
        purchase: The purchase date.
        expected: The expected outcome.
        row: The decision-table row that matches.
        target: The targeted label, or None.
        hosting: Whether the item is for event hosting.
        child_2: Child-2's birthday, when the row has a second child.
        celebration: A celebration month-day, when the row has one.
    """

    birthday: tuple[int, int]
    purchase: date
    expected: DateRuleOutcome
    row: str
    target: str | None = "child-1"
    hosting: bool = False
    child_2: tuple[int, int] | None = None
    celebration: tuple[int, int] | None = None


JUN15 = (6, 15)
MATRIX: dict[str, Case] = {
    "BM-1": Case(JUN15, date(2025, 5, 31), NONE, "F"),
    "BM-2": Case(JUN15, date(2025, 6, 1), BIRTHDAY, "C5"),
    "BM-3": Case(JUN15, date(2025, 6, 15), BIRTHDAY, "C5"),
    "BM-4": Case(JUN15, date(2025, 6, 16), NONE, "F"),
    "BM-5": Case(JUN15, date(2025, 12, 10), NONE, "F"),
    "BM-6": Case(JUN15, date(2025, 12, 11), CHRISTMAS, "C4"),
    "BM-7": Case(JUN15, date(2025, 12, 24), CHRISTMAS, "C4"),
    "BM-8": Case(JUN15, date(2025, 12, 25), NONE, "F"),
    "BM-9": Case((12, 3), date(2025, 11, 18), NONE, "F"),
    "BM-10": Case((12, 3), date(2025, 11, 19), BIRTHDAY, "C5"),
    "BM-11": Case((12, 3), date(2025, 12, 3), BIRTHDAY, "C5"),
    "BM-12": Case((12, 3), date(2025, 12, 4), DEC, "C1"),
    "BM-13": Case((12, 1), date(2025, 12, 1), BIRTHDAY, "C5"),
    "BM-14": Case((12, 24), date(2025, 12, 24), DEC, "C1"),
    "BM-15": Case((12, 24), date(2025, 12, 25), NONE, "F"),
    "BM-16": Case((12, 25), date(2025, 12, 24), DEC, "C1"),
    "BM-17": Case((12, 25), date(2025, 12, 25), BIRTHDAY, "C2"),
    "BM-18": Case((12, 25), date(2025, 12, 26), NONE, "F"),
    "BM-19": Case((12, 31), date(2025, 12, 3), NONE, "F"),
    "BM-20": Case((12, 31), date(2025, 12, 17), DEC, "C1"),
    "BM-21": Case((12, 31), date(2025, 12, 25), BIRTHDAY, "C2"),
    "BM-22": Case((12, 31), date(2025, 12, 31), BIRTHDAY, "C2"),
    "BM-23": Case((1, 1), date(2025, 12, 17), CHRISTMAS, "C4"),
    "BM-24": Case((1, 1), date(2025, 12, 18), OVERLAP, "C3"),
    "BM-25": Case((1, 1), date(2025, 12, 25), BIRTHDAY, "C5"),
    "BM-26": Case((1, 1), date(2026, 1, 1), BIRTHDAY, "C5"),
    "BM-27": Case((1, 1), date(2026, 1, 2), NONE, "F"),
    "BM-28": Case((1, 7), date(2025, 12, 23), CHRISTMAS, "C4"),
    "BM-29": Case((1, 7), date(2025, 12, 24), OVERLAP, "C3"),
    "BM-30": Case((1, 8), date(2025, 12, 24), CHRISTMAS, "C4"),
    "BM-31": Case((1, 8), date(2025, 12, 25), BIRTHDAY, "C5"),
    "BM-32": Case((1, 14), date(2025, 12, 30), NONE, "F"),
    "BM-33": Case((1, 14), date(2025, 12, 31), BIRTHDAY, "C5"),
    "BM-34": Case((2, 29), date(2025, 2, 13), NONE, "F"),
    "BM-35": Case((2, 29), date(2025, 2, 14), BIRTHDAY, "C5"),
    "BM-36": Case((2, 29), date(2025, 2, 28), BIRTHDAY, "C5"),
    "BM-37": Case((2, 29), date(2025, 3, 1), NONE, "F"),
    "BM-38": Case((2, 29), date(2028, 2, 14), NONE, "F"),
    "BM-39": Case((2, 29), date(2028, 2, 15), BIRTHDAY, "C5"),
    "BM-40": Case((2, 29), date(2028, 2, 29), BIRTHDAY, "C5"),
    "BM-41": Case(JUN15, date(2025, 7, 1), UNKNOWN, "U1", target="child-9"),
    "BM-42": Case(JUN15, date(2025, 12, 15), NONE, "T0", target=None),
    "BM-43": Case(
        JUN15, date(2025, 8, 10), BIRTHDAY, "H3", hosting=True, child_2=(8, 20)
    ),
    "BM-44": Case(JUN15, date(2025, 12, 11), CHRISTMAS, "C4", hosting=True),
    "BM-45": Case(JUN15, date(2025, 12, 4), HOSTING, "H1", hosting=True),
    "BM-46": Case(
        JUN15,
        date(2025, 12, 26),
        BIRTHDAY,
        "H2",
        target=None,
        hosting=True,
        child_2=(12, 28),
    ),
    "BM-47": Case(
        JUN15,
        date(2025, 8, 27),
        BIRTHDAY,
        "H3",
        target=None,
        hosting=True,
        celebration=(9, 10),
    ),
    "BM-48": Case(
        JUN15,
        date(2025, 8, 26),
        NONE,
        "H4",
        target=None,
        hosting=True,
        celebration=(9, 10),
    ),
    "BM-49": Case(
        JUN15,
        date(2025, 2, 28),
        BIRTHDAY,
        "H3",
        target=None,
        hosting=True,
        celebration=(2, 29),
    ),
    "BM-50": Case(JUN15, date(2025, 12, 3), NONE, "H4", target=None, hosting=True),
}


def _profile(case: Case) -> FamilyProfile:
    """Return the synthetic profile of a matrix case; birth years are invented."""
    children = [ChildProfile("child-1", Gender.FEMALE, date(2016, *case.birthday))]
    # Add the second child only for the rows that name one.
    if case.child_2 is not None:
        children.append(ChildProfile("child-2", Gender.MALE, date(2016, *case.child_2)))
    dates = () if case.celebration is None else (MonthDay(*case.celebration),)
    return FamilyProfile(
        schema_version=1, children=tuple(children), celebration_dates=dates
    )


@pytest.mark.parametrize("case_id", list(MATRIX), ids=list(MATRIX))
def test_boundary_matrix(case_id: str) -> None:
    """Every boundary-matrix row produces its expected outcome."""
    # Arrange
    case = MATRIX[case_id]
    attributes = ItemAttributes(target_child=case.target, event_hosting=case.hosting)

    # Act
    outcome = evaluate_date_rules(case.purchase, _profile(case), attributes)

    # Assert
    assert outcome == case.expected, f"{case_id} expected row {case.row}"


def test_every_row_exercised() -> None:
    """The matrix exercises each of the twelve decision-table rows."""
    # Arrange / Act
    rows = {case.row for case in MATRIX.values()}

    # Assert
    assert len(MATRIX) == 50
    assert rows == ALL_ROWS


def test_decision_rejects_other_categories() -> None:
    """A decision can only name one of the two date-rule targets."""
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="two target categories"):
        CategoryDecision("Food: Groceries")


def test_engine_is_pure() -> None:
    """date_rules imports only allowed modules, calls no clock or open, names no category."""
    # Arrange
    source = Path(date_rules_module.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    allowed = {
        "__future__",
        "datetime",
        "dataclasses",
        "enum",
        "typing",
        "quicken_helper.categories.model",
        "quicken_helper.categories.profile",
    }
    resource = files("quicken_helper.categories").joinpath(
        "data/categories-definition.xml"
    )
    definition = load_definition(resource.read_bytes()).definition
    assert definition is not None
    names = definition.category_names()

    # Act
    imported: set[str] = set()
    calls: set[str] = set()
    literals: set[str] = set()
    used_names: set[str] = set()
    # Collect imports, called names, string constants, and referenced names.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                calls.add(func.id)
            elif isinstance(func, ast.Attribute):
                calls.add(func.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            literals.add(node.value)
        elif isinstance(node, ast.Name):
            used_names.add(node.id)

    # Assert
    assert imported <= allowed
    assert not calls & {"open", "now", "today", "utcnow"}
    assert not {literal for literal in literals if literal in names}
    assert {"BIRTHDAY_CATEGORY", "CHRISTMAS_CATEGORY"} <= used_names
