"""Load and save the local family profile through the file seam (spec §5).

The profile lives at ``data_dir() / "family-profile.json"``. ``load`` returns
the empty profile for an absent file and the empty profile with the issues for
an invalid one, so date-rule and projection callers always receive a profile.
``save`` writes the documented JSON form with a fixed key order and one
trailing newline. Every read and write goes through the injected
``TextFileStore``; ``OSError`` from the store propagates to the caller.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final

from quicken_helper.categories.profile import (
    FamilyProfile,
    ProfileParseResult,
    validate_profile,
)
from quicken_helper.categories.validator import ValidationIssue, ValidationResult

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import datetime
    from pathlib import Path

    from quicken_helper.categories.file_store import TextFileStore

PROFILE_FILE_NAME: Final[str] = "family-profile.json"
_MALFORMED: Final[str] = "profile_malformed"


def profile_document(profile: FamilyProfile) -> dict[str, object]:
    """Return the JSON document of ``profile`` with the spec §5 key order.

    Args:
        profile: The profile to convert.

    Returns:
        A dictionary whose insertion order is ``schema_version``, ``children``
        (``label``, ``gender``, ``birth_date``), ``celebration_dates``
        (``month``, ``day``).
    """
    # One object per child, keys in the documented order.
    children = [
        {
            "label": child.label,
            "gender": child.gender.value,
            "birth_date": child.birth_date.isoformat(),
        }
        for child in profile.children
    ]
    # One object per celebration month-day, keys in the documented order.
    dates = [
        {"month": month_day.month, "day": month_day.day}
        for month_day in profile.celebration_dates
    ]
    return {
        "schema_version": profile.schema_version,
        "children": children,
        "celebration_dates": dates,
    }


class FamilyProfileStore:
    """Reads, validates, and writes ``family-profile.json``.

    Usage: construct with the data directory provider, the file store, and the
    clock; call ``load`` to read, ``parse`` to validate a decoded document, and
    ``save`` to persist a validated profile.

    Side effects: reads and writes one file through the file store.
    """

    def __init__(
        self,
        *,
        data_dir: Callable[[], Path],
        file_store: TextFileStore,
        clock: Callable[[], datetime],
    ) -> None:
        """Store the collaborators; nothing is read here.

        Args:
            data_dir: Returns the per-user data directory.
            file_store: Reads and writes the profile file.
            clock: Returns the current time; its date bounds birth dates.
        """
        self._data_dir = data_dir
        self._file_store = file_store
        self._clock = clock

    @property
    def profile_path(self) -> Path:
        """Return ``data_dir() / "family-profile.json"``."""
        return self._data_dir() / PROFILE_FILE_NAME

    def parse(self, raw: object) -> ProfileParseResult:
        """Validate a decoded JSON value against the injected clock's date.

        Args:
            raw: The decoded JSON value.

        Returns:
            The profile (``None`` when invalid) and every issue.
        """
        return validate_profile(raw, today=self._clock().date())

    def load(self) -> ProfileParseResult:
        """Read and validate the profile file.

        Returns:
            The empty valid profile when the file is absent; the empty profile
            with the issues when it is invalid; otherwise the stored profile.

        Raises:
            OSError: When the file exists but cannot be read.
        """
        data = self._file_store.read_bytes(self.profile_path)
        # An absent file is the normal first-run state, not an error.
        if data is None:
            return ProfileParseResult(FamilyProfile.empty(), ValidationResult())
        try:
            raw: object = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            issue = ValidationIssue(_MALFORMED, "", f"not UTF-8 JSON: {error}")
            return ProfileParseResult(FamilyProfile.empty(), ValidationResult((issue,)))
        result = self.parse(raw)
        # Invalid content yields the empty profile so callers can still proceed.
        if result.profile is None:
            return ProfileParseResult(FamilyProfile.empty(), result.validation)
        return result

    def save(self, profile: FamilyProfile) -> None:
        """Write ``profile`` as UTF-8 JSON with a trailing newline.

        Args:
            profile: The validated profile.

        Raises:
            OSError: When the file cannot be written.
        """
        text = json.dumps(profile_document(profile), ensure_ascii=False) + "\n"
        self._file_store.write_bytes(self.profile_path, text.encode("utf-8"))
