"""Family profile model, validation, age at a date, and the LLM projection.

The profile lists children by neutral labels (``child-1``, ``child-2``, ...) with
a gender and a birth date, and recurring celebration month-days. ``validate_profile``
turns decoded JSON into a ``FamilyProfile`` and collects every issue with a 0-based
JSON path. ``project_for_llm`` exposes only label, age, and gender: birth dates and
celebration dates never leave this module through the projection (D-P2).
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Final, cast

from quicken_helper.categories.validator import ValidationIssue, ValidationResult

SCHEMA_VERSION: Final[int] = 1
MAX_CHILDREN: Final[int] = 20
MAX_CELEBRATION_DATES: Final[int] = 50
LABEL_PATTERN: Final[re.Pattern[str]] = re.compile(r"child-[1-9][0-9]{0,2}")
_DATE_PATTERN: Final[re.Pattern[str]] = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_LEAP_YEAR: Final[int] = 2000


class Gender(StrEnum):
    """The gender recorded for a child (D-P3)."""

    FEMALE = "female"
    MALE = "male"
    UNSPECIFIED = "unspecified"


def month_day_valid(month: int, day: int) -> bool:
    """Return whether ``month``/``day`` exists in a leap year (Feb 29 is valid).

    Args:
        month: The month number.
        day: The day number.

    Returns:
        True when the month is 1-12 and the day exists in that month of a leap year.
    """
    return 1 <= month <= 12 and 1 <= day <= calendar.monthrange(_LEAP_YEAR, month)[1]


@dataclass(frozen=True, slots=True)
class MonthDay:
    """A recurring month and day; Feb 29 is valid.

    Attributes:
        month: The month, 1 to 12.
        day: The day, valid for the month in a leap year.
    """

    month: int
    day: int

    def __post_init__(self) -> None:
        """Reject a month-day that does not exist in a leap year."""
        if not month_day_valid(self.month, self.day):
            raise ValueError(f"invalid month-day {self.month}-{self.day}")


def observed(month_day: MonthDay, year: int) -> date:
    """Return the date on which ``month_day`` is observed in ``year`` (D-E4).

    Feb 29 is observed on Feb 28 in a non-leap year.

    Args:
        month_day: The recurring month-day.
        year: The calendar year.

    Returns:
        The observed date.
    """
    # Only Feb 29 needs a substitute, and only in non-leap years.
    if (month_day.month, month_day.day) == (2, 29) and not calendar.isleap(year):
        return date(year, 2, 28)
    return date(year, month_day.month, month_day.day)


@dataclass(frozen=True, slots=True)
class ChildProfile:
    """One child of the family profile.

    Attributes:
        label: The neutral label, for example ``child-1``.
        gender: The recorded gender.
        birth_date: The birth date.
    """

    label: str
    gender: Gender
    birth_date: date

    def __post_init__(self) -> None:
        """Reject a label that does not match the label pattern."""
        if LABEL_PATTERN.fullmatch(self.label) is None:
            raise ValueError(f"invalid child label {self.label!r}")

    @property
    def birthday(self) -> MonthDay:
        """Return the recurring month-day of the birth date."""
        return MonthDay(self.birth_date.month, self.birth_date.day)


@dataclass(frozen=True, slots=True)
class FamilyProfile:
    """The local family profile.

    Attributes:
        schema_version: The file schema version; always 1.
        children: The children in file order.
        celebration_dates: The recurring celebration month-days in file order.
    """

    schema_version: int
    children: tuple[ChildProfile, ...]
    celebration_dates: tuple[MonthDay, ...]

    def __post_init__(self) -> None:
        """Reject an unsupported schema version."""
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema version {self.schema_version}")

    @classmethod
    def empty(cls) -> FamilyProfile:
        """Return the profile with no children and no celebration dates."""
        return cls(schema_version=SCHEMA_VERSION, children=(), celebration_dates=())


@dataclass(frozen=True, slots=True)
class ProfileParseResult:
    """The outcome of ``validate_profile`` or ``FamilyProfileStore.load``.

    ``validate_profile`` returns ``None`` for an invalid document; the store's
    ``load`` returns the empty profile together with the issues (spec §5).

    Attributes:
        profile: The profile, or ``None`` when validation failed.
        validation: The validation result.
    """

    profile: FamilyProfile | None
    validation: ValidationResult

    def __post_init__(self) -> None:
        """Reject a valid result that carries no profile."""
        if self.profile is None and self.validation.valid:
            raise ValueError("profile must be present when validation is valid")


def _is_int(value: object) -> bool:
    """Return whether ``value`` is a JSON integer (``bool`` excluded).

    Args:
        value: A decoded JSON value.

    Returns:
        True for an ``int`` that is not a ``bool``.
    """
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_date(text: str) -> date | None:
    """Return the calendar date of a ``YYYY-MM-DD`` string, or ``None``.

    Args:
        text: The candidate date text.

    Returns:
        The date, or ``None`` when the shape or the calendar date is invalid.
    """
    if _DATE_PATTERN.fullmatch(text) is None:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


class _ProfileValidator:
    """Collect profile issues for one decoded JSON value.

    The validator is single-use: ``run`` checks the top level, then each child,
    then each celebration date, and builds the profile only when no issue exists.

    Attributes:
        issues: The issues found so far, in check order.
    """

    def __init__(self, today: date) -> None:
        """Create a validator that compares birth dates with ``today``.

        Args:
            today: The current date from the injected clock.
        """
        self.issues: list[ValidationIssue] = []
        self._today = today

    def _add(self, code: str, path: str, reason: str) -> None:
        """Record one issue.

        Args:
            code: The issue code.
            path: The 0-based JSON path.
            reason: The explanation.
        """
        self.issues.append(ValidationIssue(code=code, element_path=path, reason=reason))

    def _list_member(self, document: dict[str, object], key: str) -> list[object]:
        """Return the list member ``key`` or record ``profile_malformed``.

        Args:
            document: The top-level JSON object.
            key: The member name.

        Returns:
            The list, or an empty list when the member is absent or not a list.
        """
        value = document.get(key)
        if not isinstance(value, list):
            self._add("profile_malformed", key, f"{key} must be a JSON array")
            return []
        return cast("list[object]", value)

    def run(self, raw: object) -> ProfileParseResult:
        """Validate ``raw`` and return the parse result.

        Args:
            raw: The decoded JSON value of the profile file.

        Returns:
            The profile and its validation result.
        """
        # A non-object top level leaves nothing else to check.
        if not isinstance(raw, dict):
            self._add("profile_malformed", "", "the profile must be a JSON object")
            return ProfileParseResult(None, ValidationResult(tuple(self.issues)))
        document = cast("dict[str, object]", raw)
        version = document.get("schema_version")
        if not (_is_int(version) and version == SCHEMA_VERSION):
            reason = f"schema_version must be {SCHEMA_VERSION}"
            self._add("schema_version_unsupported", "schema_version", reason)
        children = self._children(self._list_member(document, "children"))
        dates = self._celebrations(self._list_member(document, "celebration_dates"))
        validation = ValidationResult(tuple(self.issues))
        # The profile is built only from fully valid input.
        if not validation.valid:
            return ProfileParseResult(None, validation)
        profile = FamilyProfile(SCHEMA_VERSION, tuple(children), tuple(dates))
        return ProfileParseResult(profile, validation)

    def _children(self, items: list[object]) -> list[ChildProfile]:
        """Validate the children array and return the valid children.

        Args:
            items: The decoded ``children`` array.

        Returns:
            The children whose members are all valid.
        """
        if len(items) > MAX_CHILDREN:
            reason = f"{len(items)} children; at most {MAX_CHILDREN} are allowed"
            self._add("too_many_children", "children", reason)
        children: list[ChildProfile] = []
        seen: set[str] = set()
        # Validate each child; duplicates are reported at the later child.
        for index, item in enumerate(items):
            path = f"children[{index}]"
            if not isinstance(item, dict):
                self._add("profile_malformed", path, "a child must be a JSON object")
                continue
            child = self._child(cast("dict[str, object]", item), path)
            if child is None:
                continue
            if child.label in seen:
                reason = f"label {child.label!r} is used more than once"
                self._add("label_duplicate", f"{path}.label", reason)
            seen.add(child.label)
            children.append(child)
        return children

    def _string_member(
        self, item: dict[str, object], key: str, path: str
    ) -> str | None:
        """Return the string member ``key`` or record ``profile_malformed``.

        Args:
            item: A child object.
            key: The member name.
            path: The child's JSON path.

        Returns:
            The string, or ``None`` when absent or not a string.
        """
        value = item.get(key)
        if not isinstance(value, str):
            self._add(
                "profile_malformed", f"{path}.{key}", f"{key} must be a JSON string"
            )
            return None
        return value

    def _child(self, item: dict[str, object], path: str) -> ChildProfile | None:
        """Validate one child object.

        Args:
            item: The child object.
            path: The child's JSON path.

        Returns:
            The child, or ``None`` when any member is invalid.
        """
        label = self._string_member(item, "label", path)
        gender = self._string_member(item, "gender", path)
        birth = self._string_member(item, "birth_date", path)
        valid = label is not None and gender is not None and birth is not None
        # Each member check runs independently so every issue of the child is reported.
        if label is not None and LABEL_PATTERN.fullmatch(label) is None:
            self._add(
                "label_invalid", f"{path}.label", f"label {label!r} is not child-N"
            )
            valid = False
        if gender is not None and gender not in {member.value for member in Gender}:
            self._add(
                "gender_invalid", f"{path}.gender", f"gender {gender!r} is not allowed"
            )
            valid = False
        birth_date = None if birth is None else _parse_date(birth)
        if birth is not None and birth_date is None:
            reason = f"birth_date {birth!r} is not a YYYY-MM-DD date"
            self._add("birth_date_invalid", f"{path}.birth_date", reason)
            valid = False
        if birth_date is not None and birth_date > self._today:
            reason = f"birth_date {birth_date.isoformat()} is after {self._today.isoformat()}"
            self._add("birth_date_in_future", f"{path}.birth_date", reason)
            valid = False
        if not valid or label is None or gender is None or birth_date is None:
            return None
        return ChildProfile(label=label, gender=Gender(gender), birth_date=birth_date)

    def _celebrations(self, items: list[object]) -> list[MonthDay]:
        """Validate the celebration dates array and return the valid month-days.

        Args:
            items: The decoded ``celebration_dates`` array.

        Returns:
            The valid month-days.
        """
        if len(items) > MAX_CELEBRATION_DATES:
            reason = f"{len(items)} dates; at most {MAX_CELEBRATION_DATES} are allowed"
            self._add("too_many_celebration_dates", "celebration_dates", reason)
        dates: list[MonthDay] = []
        seen: set[MonthDay] = set()
        # Validate each month-day; duplicates are reported at the later entry.
        for index, item in enumerate(items):
            path = f"celebration_dates[{index}]"
            entry = cast("dict[str, object]", item) if isinstance(item, dict) else None
            month = None if entry is None else entry.get("month")
            day = None if entry is None else entry.get("day")
            if entry is None or not _is_int(month) or not _is_int(day):
                reason = (
                    "a celebration date must be an object with integer month and day"
                )
                self._add("profile_malformed", path, reason)
                continue
            month_value, day_value = cast("int", month), cast("int", day)
            if not month_day_valid(month_value, day_value):
                reason = f"{month_value}-{day_value} is not a valid month-day"
                self._add("month_day_invalid", path, reason)
                continue
            month_day = MonthDay(month_value, day_value)
            if month_day in seen:
                reason = f"{month_value}-{day_value} is listed more than once"
                self._add("celebration_duplicate", path, reason)
            seen.add(month_day)
            dates.append(month_day)
        return dates


def validate_profile(raw: object, *, today: date) -> ProfileParseResult:
    """Validate a decoded profile JSON value.

    Args:
        raw: The decoded JSON value.
        today: The current date from the injected clock; later birth dates fail.

    Returns:
        The profile (or ``None``) and every issue found.
    """
    return _ProfileValidator(today).run(raw)


def age_at(birth_date: date, on: date) -> int:
    """Return the age in whole years on ``on`` (Feb 29 birthdays observed Feb 28).

    Args:
        birth_date: The birth date.
        on: The date at which the age is measured.

    Returns:
        ``on.year - birth_date.year``, minus one before the observed birthday.
    """
    birthday = MonthDay(birth_date.month, birth_date.day)
    before_birthday = on < observed(birthday, on.year)
    return on.year - birth_date.year - (1 if before_birthday else 0)


@dataclass(frozen=True, slots=True)
class LlmChild:
    """The projection of one child for the categorizer prompt.

    Attributes:
        label: The neutral label.
        age: The age at the purchase date.
        gender: The recorded gender.
    """

    label: str
    age: int
    gender: Gender

    def as_json(self) -> dict[str, str | int]:
        """Return the JSON object with exactly the keys label, age, and gender."""
        return {"label": self.label, "age": self.age, "gender": self.gender.value}


def project_for_llm(
    profile: FamilyProfile, purchase_date: date
) -> tuple[LlmChild, ...]:
    """Return the children born on or before ``purchase_date``, sorted by label.

    Args:
        profile: The family profile.
        purchase_date: The purchase date at which ages are measured.

    Returns:
        One ``LlmChild`` per child born on or before the purchase date (D-P2).
    """
    # Children not yet born at the purchase date have no age and are omitted.
    born = [child for child in profile.children if child.birth_date <= purchase_date]
    # Sort by label so the projection is independent of file order.
    return tuple(
        LlmChild(child.label, age_at(child.birth_date, purchase_date), child.gender)
        for child in sorted(born, key=lambda child: child.label)
    )
