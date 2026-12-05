"""Hypothesis properties P1 to P9 of quicken_helper.categories.date_rules."""

from __future__ import annotations

import calendar
from datetime import date, timedelta

from hypothesis import assume, given, settings, strategies as st

from quicken_helper.categories.date_rules import (
    CategoryDecision,
    ItemAttributes,
    NoDecision,
    ReviewFlag,
    evaluate_date_rules,
)
from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    Gender,
    MonthDay,
    observed,
)

MIN_DATE = date(1901, 1, 1)
MAX_DATE = date(2095, 12, 31)
dates = st.dates(min_value=MIN_DATE, max_value=MAX_DATE)
genders = st.sampled_from(list(Gender))
# Every month-day of a leap year, so Feb 29 is included.
VALID_MONTH_DAYS = [
    MonthDay(month, day)
    for month in range(1, 13)
    for day in range(1, calendar.monthrange(2000, month)[1] + 1)
]
month_days = st.sampled_from(VALID_MONTH_DAYS)


@st.composite
def profiles(draw: st.DrawFn) -> FamilyProfile:
    """Draw a valid profile with child-N labels and distinct celebration dates."""
    count = draw(st.integers(min_value=0, max_value=4))
    # One child per label child-1 .. child-N, each with a drawn gender and birth date.
    children = tuple(
        ChildProfile(f"child-{index}", draw(genders), draw(dates))
        for index in range(1, count + 1)
    )
    celebrations = tuple(draw(st.lists(month_days, max_size=3, unique=True)))
    return FamilyProfile(
        schema_version=1, children=children, celebration_dates=celebrations
    )


@st.composite
def scenarios(draw: st.DrawFn) -> tuple[date, FamilyProfile, ItemAttributes]:
    """Draw a purchase date, a profile, and attributes targeting a known or unknown label."""
    profile = draw(profiles())
    labels = [child.label for child in profile.children]
    target = draw(st.sampled_from([None, "child-99", *labels]))
    attributes = ItemAttributes(target_child=target, event_hosting=draw(st.booleans()))
    return draw(dates), profile, attributes


@settings(derandomize=True, database=None, deadline=None)
@given(scenarios())
def test_property_p1_determinism(
    scenario: tuple[date, FamilyProfile, ItemAttributes],
) -> None:
    """P1: equal inputs give equal outputs."""
    # Arrange
    purchase, profile, attributes = scenario

    # Act / Assert
    assert evaluate_date_rules(purchase, profile, attributes) == evaluate_date_rules(
        purchase, profile, attributes
    )


@settings(derandomize=True, database=None, deadline=None)
@given(scenarios())
def test_property_p2_totality(
    scenario: tuple[date, FamilyProfile, ItemAttributes],
) -> None:
    """P2: every valid input returns one of the three outcome types."""
    # Arrange
    purchase, profile, attributes = scenario

    # Act
    outcome = evaluate_date_rules(purchase, profile, attributes)

    # Assert
    assert isinstance(outcome, CategoryDecision | ReviewFlag | NoDecision)


@settings(derandomize=True, database=None, deadline=None)
@given(dates, profiles())
def test_property_p3_no_target_no_hosting(
    purchase: date, profile: FamilyProfile
) -> None:
    """P3: no target and no hosting gives NoDecision."""
    # Arrange
    attributes = ItemAttributes(target_child=None, event_hosting=False)

    # Act / Assert
    assert evaluate_date_rules(purchase, profile, attributes) == NoDecision()


@settings(derandomize=True, database=None, deadline=None)
@given(scenarios())
def test_property_p4_decisions_name_targets(
    scenario: tuple[date, FamilyProfile, ItemAttributes],
) -> None:
    """P4: every decision names the birthday or Christmas category."""
    # Arrange
    purchase, profile, attributes = scenario

    # Act
    outcome = evaluate_date_rules(purchase, profile, attributes)

    # Assert
    if isinstance(outcome, CategoryDecision):
        assert outcome.category in (BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY)


@settings(derandomize=True, database=None, deadline=None)
@given(scenarios())
def test_property_p5_christmas_only_in_window(
    scenario: tuple[date, FamilyProfile, ItemAttributes],
) -> None:
    """P5: the Christmas category is decided only from Dec 11 through Dec 24."""
    # Arrange
    purchase, profile, attributes = scenario

    # Act
    outcome = evaluate_date_rules(purchase, profile, attributes)

    # Assert
    if outcome == CategoryDecision(CHRISTMAS_CATEGORY):
        assert purchase.month == 12 and 11 <= purchase.day <= 24


def _shift(value: date, years: int) -> date:
    """Return ``value`` moved by ``years`` (a multiple of 4, so Feb 29 stays valid)."""
    return value.replace(year=value.year + years)


@settings(derandomize=True, database=None, deadline=None)
@given(scenarios(), st.sampled_from([-8, -4, 4, 8]))
def test_property_p6_four_year_shift(
    scenario: tuple[date, FamilyProfile, ItemAttributes], years: int
) -> None:
    """P6: shifting the purchase and every birth date by 4k years keeps the outcome."""
    # Arrange
    purchase, profile, attributes = scenario
    moved = [purchase, *(child.birth_date for child in profile.children)]
    # Keep every shifted date inside 1901-2095, where every fourth year is a leap year.
    assume(all(MIN_DATE.year <= value.year + years <= MAX_DATE.year for value in moved))
    # Shift each child's birth date by the same number of years.
    shifted = FamilyProfile(
        schema_version=1,
        children=tuple(
            ChildProfile(child.label, child.gender, _shift(child.birth_date, years))
            for child in profile.children
        ),
        celebration_dates=profile.celebration_dates,
    )

    # Act
    before = evaluate_date_rules(purchase, profile, attributes)
    after = evaluate_date_rules(_shift(purchase, years), shifted, attributes)

    # Assert
    assert after == before


@settings(derandomize=True, database=None, deadline=None)
@given(scenarios(), st.data())
def test_property_p7_permutation_invariance(
    scenario: tuple[date, FamilyProfile, ItemAttributes], data: st.DataObject
) -> None:
    """P7: permuting children and celebration dates keeps the outcome."""
    # Arrange
    purchase, profile, attributes = scenario
    children = data.draw(st.permutations(profile.children))
    celebrations = data.draw(st.permutations(profile.celebration_dates))
    permuted = FamilyProfile(1, tuple(children), tuple(celebrations))

    # Act
    before = evaluate_date_rules(purchase, profile, attributes)
    after = evaluate_date_rules(purchase, permuted, attributes)

    # Assert
    assert after == before


@st.composite
def child_row_scenarios(draw: st.DrawFn) -> tuple[date, FamilyProfile, ItemAttributes]:
    """Draw a scenario targeting child-1 with a purchase in a child-row window.

    The purchase falls in child-1's birthday window or in the Christmas window, so
    a C row matches without heavy filtering.
    """
    profile = draw(profiles().filter(lambda drawn: bool(drawn.children)))
    birthday = profile.children[0].birthday
    year = draw(st.integers(min_value=1902, max_value=2094))
    offset = draw(st.integers(min_value=0, max_value=14))
    christmas_day = draw(st.integers(min_value=11, max_value=24))
    # Choose between a birthday-window purchase and a Christmas-window purchase.
    purchase = draw(
        st.sampled_from(
            [
                observed(birthday, year) - timedelta(days=offset),
                date(year, 12, christmas_day),
            ]
        )
    )
    attributes = ItemAttributes(
        target_child="child-1", event_hosting=draw(st.booleans())
    )
    return purchase, profile, attributes


@settings(derandomize=True, database=None, deadline=None)
@given(child_row_scenarios(), dates, genders)
def test_property_p8_extra_child_keeps_child_rows(
    scenario: tuple[date, FamilyProfile, ItemAttributes], birth: date, gender: Gender
) -> None:
    """P8: adding a non-targeted child never changes an outcome from a C row."""
    # Arrange
    purchase, profile, attributes = scenario
    target = attributes.target_child
    child_only = ItemAttributes(target_child=target, event_hosting=False)
    # A non-NoDecision outcome without hosting can only come from a C row.
    assume(evaluate_date_rules(purchase, profile, child_only) != NoDecision())
    extended = FamilyProfile(
        1,
        (*profile.children, ChildProfile("child-500", gender, birth)),
        profile.celebration_dates,
    )

    # Act
    before = evaluate_date_rules(purchase, profile, attributes)
    after = evaluate_date_rules(purchase, extended, attributes)

    # Assert
    assert after == before


@settings(derandomize=True, database=None, deadline=None)
@given(
    profiles(),
    st.integers(min_value=1, max_value=31),
    st.integers(min_value=1902, max_value=2095),
    st.integers(min_value=4, max_value=24),
    st.booleans(),
)
def test_property_p9_december_birthday_review(
    profile: FamilyProfile, birth_day: int, year: int, purchase_day: int, hosting: bool
) -> None:
    """P9: a targeted December birthday with a purchase on Dec 4-24 is always reviewed."""
    # Arrange
    child = ChildProfile("child-700", Gender.UNSPECIFIED, date(year - 1, 12, birth_day))
    extended = FamilyProfile(1, (*profile.children, child), profile.celebration_dates)
    attributes = ItemAttributes(target_child="child-700", event_hosting=hosting)

    # Act
    outcome = evaluate_date_rules(date(year, 12, purchase_day), extended, attributes)

    # Assert
    assert isinstance(outcome, ReviewFlag)
