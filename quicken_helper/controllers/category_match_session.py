# quicken_helper/controllers/category_match_session.py
from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from math import isnan
from pathlib import Path
from typing import Any

from quicken_helper.controllers.transfer_guard import is_transfer_category
from quicken_helper.utilities.excel_io import read_excel_df

from .cross_reference_registry import CrossReferenceRegistry
from .match_excel import fuzzy_autopairs


class CategoryMatchSession:
    """
    Manages a one-to-one category name mapping (Excel → QIF).

    Purpose:
        Hold the candidate category names of both sides and the current mapping
        from Excel category names to QIF category names.

    Responsibilities:
        Fuzzy auto-matching, manual match and unmatch, listing unmatched names, and
        rewriting the category column of an Excel workbook through the mapping.
        It does not persist the mapping.

    Invariants:
        The mapping is stored only in a ``CrossReferenceRegistry[str, str]`` (Excel
        name to QIF name), so no two Excel names map to the same QIF name.

    Attributes:
        qif_cats: Canonical category names from the QIF file.
        excel_cats: Category names found in the Excel workbook.
        mapping: Property. Reading returns a new ``dict[str, str]`` snapshot in link
            order; mutating that dictionary does not change the session. Assigning a
            one-to-one ``Mapping[str, str]`` replaces the whole mapping.

    Side effects:
        ``auto_match`` links each returned pair in order without clearing first, so
        an existing entry for the same Excel name is replaced and an existing entry
        that maps a different Excel name to the same QIF name is removed.
        ``apply_to_excel`` reads and writes workbooks.
    """

    def __init__(self, qif_cats: list[str], excel_cats: list[str]):
        """Create a session with an empty mapping.

        Args:
            qif_cats: Canonical QIF category names; copied.
            excel_cats: Excel category names; copied.
        """
        self.qif_cats = list(qif_cats)
        self.excel_cats = list(excel_cats)
        self._links: CrossReferenceRegistry[str, str] = CrossReferenceRegistry()

    @property
    def mapping(self) -> dict[str, str]:
        """Return a new ``dict`` of Excel name to QIF name in link order.

        Returns:
            dict[str, str]: A snapshot; mutating it does not change the session.
        """
        return dict(self._links.snapshot())

    @mapping.setter
    def mapping(self, value: Mapping[str, str]) -> None:
        """Replace the whole mapping with ``value``.

        Names are not validated against ``excel_cats`` or ``qif_cats``.

        Args:
            value: One-to-one mapping of Excel name to QIF name.

        Raises:
            ValueError: When two keys map to the same value; the session is
                unchanged.
        """
        self._links.replace_all(value.items())

    def auto_match(self, threshold: float = 0.84):
        """Link the fuzzy-matched pairs returned by ``fuzzy_autopairs``.

        QIF transfer names (an account in square brackets, such as ``[Savings]``)
        are excluded from the candidates, so an ordinary Excel category is never
        auto-paired with a transfer account. They stay in ``qif_cats`` and remain
        available to ``manual_match``.

        The mapping is not cleared first. Each ``(qif_name, excel_name, score)`` pair
        is linked in returned order, so a later pair for the same QIF name evicts
        an earlier one.

        Args:
            threshold: Minimum similarity passed to ``fuzzy_autopairs``.

        Returns:
            None.
        """
        # Offer only non-transfer QIF names to the fuzzy matcher.
        candidates = [q for q in self.qif_cats if not is_transfer_category(q)]
        pairs, _, _ = fuzzy_autopairs(candidates, self.excel_cats, threshold)
        # Link each returned pair in order; the registry enforces one-to-one.
        for qif_name, excel_name, _score in [(p[0], p[1], p[2]) for p in pairs]:
            self._links.link(excel_name, qif_name)

    def manual_match(self, excel_name: str, qif_name: str) -> tuple[bool, str]:
        """Map ``excel_name`` to ``qif_name`` after validating both names.

        Any existing entry for either name is replaced, keeping the mapping
        one-to-one.

        Args:
            excel_name: Excel category name; must be in ``excel_cats``.
            qif_name: QIF category name; must be in ``qif_cats``.

        Returns:
            tuple[bool, str]: ``(True, "Matched.")`` on success, otherwise ``False``
            with the reason; the Excel name is validated first.
        """
        if excel_name not in self.excel_cats:
            return False, "Excel category not in list."
        if qif_name not in self.qif_cats:
            return False, "QIF category not in list."
        self._links.link(excel_name, qif_name)
        return True, "Matched."

    def manual_unmatch(self, excel_name: str) -> bool:
        """Remove the entry for ``excel_name``.

        Args:
            excel_name: Excel category name to unmap.

        Returns:
            bool: ``True`` when an entry existed and was removed, otherwise ``False``.
        """
        return self._links.unlink_left(excel_name) is not None

    def unmatched(self) -> tuple[list[str], list[str]]:
        """Return the QIF and Excel names that hold no mapping, in input order.

        Returns:
            tuple[list[str], list[str]]: Unmapped QIF names and unmapped Excel names.
        """
        # Keep each name of either side that the registry does not link.
        uq = [q for q in self.qif_cats if not self._links.has_right(q)]
        ue = [e for e in self.excel_cats if not self._links.has_left(e)]
        return uq, ue

    def apply_to_excel(
        self,
        xlsx_in: Path,
        xlsx_out: Path | None = None,
        col_name: str = "Canonical MECE Category",
    ) -> Path:
        """
        Writes a new Excel with the Canonical MECE Category values replaced by
        mapped QIF names where a mapping exists. Unmapped rows remain unchanged.

        Args:
            xlsx_in: Workbook to read.
            xlsx_out: Output path; defaults to ``<stem>_normalized.xlsx`` beside
                ``xlsx_in``.
            col_name: Column whose cells are mapped.

        Returns:
            Path: The path written.

        Raises:
            ValueError: When ``col_name`` is not a column of the workbook.
        """
        df = read_excel_df(xlsx_in)
        if col_name not in df.columns:
            raise ValueError(f"Excel missing '{col_name}' column.")

        def _is_nan(value: object) -> bool:
            """Return whether ``value`` is a float or Decimal NaN.

            Args:
                value: Cell value.

            Returns:
                bool: ``True`` for a NaN float or Decimal, otherwise ``False``.
            """
            # Floats and Decimals expose NaN differently; other types are never NaN.
            if isinstance(value, float):
                return isnan(value)
            if isinstance(value, Decimal):
                return value.is_nan()
            return False

        def _map_cell(value: object) -> str:
            """Map one cell to its QIF category name, or keep its normalized text.

            Args:
                value: Cell value; ``None`` and NaN cells use the ``""`` key.

            Returns:
                str: The mapped QIF name, or the normalized key when unmapped.
            """
            # Missing cells share the empty key; other cells use their trimmed text.
            if value is None or _is_nan(value):
                key = ""
            else:
                key = str(value).strip()
            mapped = self._links.right_of(key)
            # An unmapped key keeps its own (normalized) text.
            return key if mapped is None else mapped

        df[col_name] = df[col_name].map(_map_cell)
        out = xlsx_out or xlsx_in.with_name(xlsx_in.stem + "_normalized.xlsx")
        df_any: Any = df
        df_any.to_excel(out, index=False)
        return out
