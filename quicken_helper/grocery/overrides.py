"""The baseline override table (FR-19): parse, status, and price lookup.

The table is a JSON file in the user data directory, schema version 1::

    {"schema_version": 1,
     "entries": [{"canonical": "...", "unit": "lb", "price": "4.10",
                  "note": "..."}]}

Parsing is pure. The file is reached only through an injected read seam that
returns the text, or ``None`` when the file does not exist. A missing table
means no overrides; an invalid table is reported by ``status`` and ignored by
``lookup``. Log records carry neither the table path nor any price.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import cast

from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    BaselineSource,
    OverrideStatus,
)

__all__ = ["OverrideEntry", "OverrideTable", "parse_override_table"]

_LOGGER = logging.getLogger(__name__)

SCHEMA_VERSION = 1
_ENTRY_KEYS = frozenset({"canonical", "unit", "price", "note"})
# A fixed-point price with at most six fractional digits: the scale of the
# baseline unit price columns, which reject a value that needs rounding.
_PRICE_PATTERN = re.compile(r"[0-9]+(\.[0-9]{1,6})?")


@dataclass(frozen=True, kw_only=True)
class OverrideEntry:
    """One usable entry of the override table.

    Attributes:
        canonical: Baseline equivalent or canonical name the price applies to.
        unit: Unit of the price.
        price: Price per unit.
    """

    canonical: str
    unit: str
    price: Decimal


def _lookup_key(name: str) -> str:
    """Return the comparison key of an item name.

    Args:
        name: A canonical name or baseline equivalent.

    Returns:
        str: The name in lowercase with single spaces.
    """
    return " ".join(name.lower().split())


def parse_override_table(
    text: str,
) -> tuple[dict[str, OverrideEntry], tuple[str, ...]]:
    """Parse the text of an override table.

    Args:
        text: The file content.

    Returns:
        tuple[dict[str, OverrideEntry], tuple[str, ...]]: The entries by
        lookup key and the validation errors. When any error exists the
        entries are empty, because an invalid table is ignored as a whole.
    """
    try:
        document: object = json.loads(text)
    except json.JSONDecodeError:
        return {}, ("override table is not valid JSON",)
    if not isinstance(document, dict):
        return {}, ("override table must be a JSON object",)
    fields = cast("dict[str, object]", document)
    errors: list[str] = []
    unknown = sorted(set(fields) - {"schema_version", "entries"})
    if unknown:
        errors.append(f"unknown key: {unknown[0]}")
    version = fields.get("schema_version")
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        errors.append("schema_version must be 1")
    raw_entries = fields.get("entries")
    if not isinstance(raw_entries, list):
        errors.append("entries must be an array")
        return {}, tuple(errors)
    entries: dict[str, OverrideEntry] = {}
    # Validate each entry; one error per defective entry is reported.
    for index, item in enumerate(cast("list[object]", raw_entries)):
        parsed = _parse_entry(item, f"entries[{index}]")
        if isinstance(parsed, str):
            errors.append(parsed)
        elif _lookup_key(parsed.canonical) in entries:
            errors.append(f"entries[{index}].canonical is used twice")
        else:
            entries[_lookup_key(parsed.canonical)] = parsed
    if errors:
        return {}, tuple(errors)
    return entries, ()


def _parse_entry(item: object, where: str) -> OverrideEntry | str:
    """Validate one entry of the table.

    Args:
        item: The decoded entry.
        where: Location text for the error message.

    Returns:
        OverrideEntry | str: The entry, or the error message of its first
        defect. The message names the field and never repeats a value.
    """
    if not isinstance(item, dict):
        return f"{where} must be an object"
    fields = cast("dict[str, object]", item)
    unknown = sorted(set(fields) - _ENTRY_KEYS)
    if unknown:
        return f"{where} has an unknown key: {unknown[0]}"
    canonical = fields.get("canonical")
    unit = fields.get("unit")
    price = fields.get("price")
    note = fields.get("note")
    if not isinstance(canonical, str) or not canonical.strip():
        return f"{where}.canonical must be a non-empty string"
    if not isinstance(unit, str) or not unit.strip():
        return f"{where}.unit must be a non-empty string"
    # A price is a decimal string so that it never passes through float.
    if not isinstance(price, str) or _PRICE_PATTERN.fullmatch(price) is None:
        return (
            f"{where}.price must be a decimal string with at most six "
            "fractional digits"
        )
    if note is not None and not isinstance(note, str):
        return f"{where}.note must be a string"
    return OverrideEntry(canonical=canonical, unit=unit.strip(), price=Decimal(price))


class OverrideTable:
    """The override table as a baseline price source with a status report.

    Purpose: serve override prices as the first step of the baseline chain
    and report the state of the table for ``grocery.overrides.status``.

    Usage: construct with a path accessor and a read seam, then call
    ``lookup`` (the ``BaselinePriceSource`` operation) or ``status``. Nothing
    is read at construction.

    Flow: each call reads the text through the seam; the text is parsed again
    only when it differs from the text parsed last, so an edit takes effect
    on the next call and an invalid table is logged once per content.

    Side effects: one ``warning`` log record per distinct invalid content,
    without the path or any price. The table is never written.
    """

    def __init__(
        self, path: Callable[[], str], read_text: Callable[[str], str | None]
    ) -> None:
        """Store the seams.

        Args:
            path: Returns the configured location of the table.
            read_text: Returns the text at a location, or ``None`` when no
                file exists there.

        Returns:
            None
        """
        self._path = path
        self._read_text = read_text
        self._parsed_text: str | None = None
        self._entries: dict[str, OverrideEntry] = {}
        self._errors: tuple[str, ...] = ()

    def _load(self) -> tuple[str, bool]:
        """Read the table and refresh the parsed state when the text changed.

        Returns:
            tuple[str, bool]: The table path and whether the file exists.

        Side effects:
            Logs one warning when newly read content is invalid.
        """
        path = self._path()
        text = self._read_text(path)
        if text is None:
            self._parsed_text, self._entries, self._errors = None, {}, ()
            return path, False
        if text != self._parsed_text:
            self._entries, self._errors = parse_override_table(text)
            self._parsed_text = text
            if self._errors:
                _LOGGER.warning(
                    "Baseline override table is invalid and is ignored "
                    "(%d error(s)).",
                    len(self._errors),
                )
        return path, True

    def status(self) -> OverrideStatus:
        """Return the current state of the table.

        Returns:
            OverrideStatus: Path, presence, validity, usable entry count, and
            validation errors. A missing table is valid with no entries.
        """
        path, present = self._load()
        return OverrideStatus(
            path=path,
            present=present,
            valid=not self._errors,
            entry_count=len(self._entries),
            errors=self._errors,
        )

    def lookup(self, query: BaselineQuery) -> BaselinePrice | None:
        """Return the override price of the queried item, if the table has one.

        Args:
            query: The baseline query; its name is the baseline equivalent of
                the list entry, or the canonical name when none is set.

        Returns:
            BaselinePrice | None: The price with source ``override``, or
            ``None`` when the table is missing, invalid, or has no entry.
        """
        self._load()
        entry = self._entries.get(_lookup_key(query.name))
        if entry is None:
            return None
        return BaselinePrice(
            source=BaselineSource.OVERRIDE, unit_price=entry.price, unit=entry.unit
        )
