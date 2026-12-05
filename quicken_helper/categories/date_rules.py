"""Pure date-rule engine for birthday and Christmas purchases (epic decision E5).

``evaluate_date_rules`` applies the decision table T0, U1, C1 to C5, F, and H1 to
H4 top-down; the first matching row wins. It performs no I/O, reads no clock, and
names categories only through ``BIRTHDAY_CATEGORY`` and ``CHRISTMAS_CATEGORY``.

Windows, with Y the purchase year and all bounds inclusive:

- birthday window: the next occurrence of a month-day is 0 to 14 days after the
  purchase date (D-E2);
- Christmas window: Dec 11 through Dec 24;
- review window: Dec 4 through Dec 24 (D-E1);
- late-December window: a birthday on Dec 25 through Dec 31, and the purchase
  date from Dec 25 through that birthday.

Feb 29 is observed on Feb 28 in non-leap years (D-E4).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from quicken_helper.categories.model import BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY
from quicken_helper.categories.profile import (
    ChildProfile,
    FamilyProfile,
    MonthDay,
    observed,
)

_BIRTHDAY_WINDOW_DAYS = 14
_DECEMBER = 12
_CHRISTMAS_DAY = 25


@dataclass(frozen=True, slots=True)
class ItemAttributes:
    """The categorizer's attributes of one purchased item.

    Attributes:
        target_child: The label of the single child the item is for, or ``None``
            (D-E7).
        event_hosting: Whether the item is for hosting an event.
    """

    target_child: str | None
    event_hosting: bool


class ReviewReason(StrEnum):
    """Why a purchase is flagged for review instead of decided."""

    UNKNOWN_CHILD_LABEL = "unknown_child_label"
    DECEMBER_BIRTHDAY_PRE_CHRISTMAS = "december_birthday_pre_christmas"
    BIRTHDAY_CHRISTMAS_OVERLAP = "birthday_christmas_overlap"
    EVENT_HOSTING_PRE_CHRISTMAS = "event_hosting_pre_christmas"


@dataclass(frozen=True, slots=True)
class CategoryDecision:
    """A decided category; always one of the two date-rule targets.

    Attributes:
        category: ``BIRTHDAY_CATEGORY`` or ``CHRISTMAS_CATEGORY``.
    """

    category: str

    def __post_init__(self) -> None:
        """Reject a category other than the two date-rule targets."""
        if self.category not in (BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY):
            raise ValueError(
                "a date-rule decision names only the two target categories"
            )


@dataclass(frozen=True, slots=True)
class ReviewFlag:
    """A purchase that the user must review.

    Attributes:
        reason: The review reason.
    """

    reason: ReviewReason


@dataclass(frozen=True, slots=True)
class NoDecision:
    """No date rule applies; the categorizer decides by other means."""


DateRuleOutcome = CategoryDecision | ReviewFlag | NoDecision


def next_occurrence(month_day: MonthDay, purchase_date: date) -> date:
    """Return the first observed date of ``month_day`` on or after ``purchase_date``.

    Args:
        month_day: The recurring month-day.
        purchase_date: The purchase date.

    Returns:
        The observed date in the purchase year, or in the next year when the
        purchase year's date has passed.
    """
    this_year = observed(month_day, purchase_date.year)
    # A date already passed this year recurs next year.
    if this_year >= purchase_date:
        return this_year
    return observed(month_day, purchase_date.year + 1)


def in_birthday_window(month_day: MonthDay, purchase_date: date) -> bool:
    """Return whether the purchase is 0 to 14 days before the next occurrence (D-E2).

    Args:
        month_day: A birthday or celebration month-day.
        purchase_date: The purchase date.

    Returns:
        True inside the window.
    """
    days = (next_occurrence(month_day, purchase_date) - purchase_date).days
    return 0 <= days <= _BIRTHDAY_WINDOW_DAYS


def in_christmas_window(purchase_date: date) -> bool:
    """Return whether the purchase date is Dec 11 through Dec 24.

    Args:
        purchase_date: The purchase date.

    Returns:
        True inside the Christmas window.
    """
    year = purchase_date.year
    return date(year, _DECEMBER, 11) <= purchase_date <= date(year, _DECEMBER, 24)


def in_review_window(purchase_date: date) -> bool:
    """Return whether the purchase date is Dec 4 through Dec 24 (D-E1).

    Args:
        purchase_date: The purchase date.

    Returns:
        True inside the three weeks before Christmas.
    """
    year = purchase_date.year
    return date(year, _DECEMBER, 4) <= purchase_date <= date(year, _DECEMBER, 24)


def in_late_december_window(child: ChildProfile, purchase_date: date) -> bool:
    """Return whether a late-December birthday covers the purchase date.

    Args:
        child: The child whose birthday is checked.
        purchase_date: The purchase date.

    Returns:
        True when the birthday is Dec 25 through Dec 31 and the purchase date is
        from Dec 25 through the birthday of the purchase year.
    """
    birthday = child.birthday
    late = birthday.month == _DECEMBER and birthday.day >= _CHRISTMAS_DAY
    year = purchase_date.year
    start = date(year, _DECEMBER, _CHRISTMAS_DAY)
    return late and start <= purchase_date <= observed(birthday, year)


def _child_rows(child: ChildProfile, purchase_date: date) -> DateRuleOutcome | None:
    """Apply rows C1 to C5 for the targeted child.

    Args:
        child: The targeted child.
        purchase_date: The purchase date.

    Returns:
        The outcome of the first matching row, or ``None`` (row F).
    """
    birthday = child.birthday
    # The rows are ordered so that the review cases shadow the decisions they overlap.
    if birthday.month == _DECEMBER and in_review_window(purchase_date):
        return ReviewFlag(ReviewReason.DECEMBER_BIRTHDAY_PRE_CHRISTMAS)
    if in_late_december_window(child, purchase_date):
        return CategoryDecision(BIRTHDAY_CATEGORY)
    christmas = in_christmas_window(purchase_date)
    birthday_window = in_birthday_window(birthday, purchase_date)
    if christmas and birthday_window:
        return ReviewFlag(ReviewReason.BIRTHDAY_CHRISTMAS_OVERLAP)
    if christmas:
        return CategoryDecision(CHRISTMAS_CATEGORY)
    if birthday_window:
        return CategoryDecision(BIRTHDAY_CATEGORY)
    return None


def _hosting_rows(profile: FamilyProfile, purchase_date: date) -> DateRuleOutcome:
    """Apply rows H1 to H4 for an event-hosting purchase.

    Args:
        profile: The family profile.
        purchase_date: The purchase date.

    Returns:
        The outcome of the first matching row.
    """
    # H1 precedes the birthday rows because hosting near Christmas is ambiguous.
    if in_review_window(purchase_date):
        return ReviewFlag(ReviewReason.EVENT_HOSTING_PRE_CHRISTMAS)
    # H2: any child whose late-December birthday covers the purchase date.
    if any(in_late_december_window(child, purchase_date) for child in profile.children):
        return CategoryDecision(BIRTHDAY_CATEGORY)
    # H3: any birthday or celebration date whose window covers the purchase date.
    month_days = [child.birthday for child in profile.children]
    month_days.extend(profile.celebration_dates)
    if any(in_birthday_window(month_day, purchase_date) for month_day in month_days):
        return CategoryDecision(BIRTHDAY_CATEGORY)
    return NoDecision()


def evaluate_date_rules(
    purchase_date: date, profile: FamilyProfile, attributes: ItemAttributes
) -> DateRuleOutcome:
    """Return the date-rule outcome of one purchase.

    Args:
        purchase_date: The purchase date.
        profile: A valid family profile.
        attributes: The item attributes.

    Returns:
        A ``CategoryDecision``, a ``ReviewFlag``, or ``NoDecision``.
    """
    target = attributes.target_child
    # T0: nothing targeted and no hosting leaves the decision to the categorizer.
    if target is None and not attributes.event_hosting:
        return NoDecision()
    if target is not None:
        # Find the targeted child by label; labels are unique in a valid profile.
        matches = [child for child in profile.children if child.label == target]
        # U1: an unknown label is flagged rather than silently ignored (D-E5).
        if not matches:
            return ReviewFlag(ReviewReason.UNKNOWN_CHILD_LABEL)
        outcome = _child_rows(matches[0], purchase_date)
        if outcome is not None:
            return outcome
        # F: with no child row matched, hosting rows apply only for hosting (D-E6).
        if not attributes.event_hosting:
            return NoDecision()
    return _hosting_rows(profile, purchase_date)
