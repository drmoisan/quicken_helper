"""``SqlGroceryRepository``: the only access to the grocery tables.

The repository implements the ``GroceryRepository`` port over the storage
``Database``. It receives the database as a callable and calls it only inside
an operation, never at construction, so a sidecar without ready storage can
still build the grocery service; a ``StorageUnavailableError`` raised by the
callable is not caught and reaches the caller of the operation.

Writes go through ``quicken_helper.storage.upsert.upsert``. Item rows are
keyed by order key plus item sequence and summary rows by transaction key, so
a repeated analysis replaces rows instead of adding them. The item rows and
the summary row of one transaction are written inside one transaction block,
together with the removal of the stored item rows of that transaction key
that the new line set no longer holds: either all of it is applied or none.
``delete_transactions`` removes the summaries and item rows of transaction
keys that no current item supports.

Every timestamp comes from the injected ``clock`` and is stored as ISO 8601
UTC text. Flags are stored as a JSON array of text in the ``flags`` column.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_EVEN, Decimal
from typing import TYPE_CHECKING, cast

from sqlalchemy import MetaData, delete, insert, select

from quicken_helper.grocery.migrations import (
    PACK_SCALE,
    TABLE_NAMES,
    build_tables_v1,
)
from quicken_helper.grocery.model import (
    BaselineSource,
    ClassSource,
    GroceryClass,
    GroceryCorrection,
    GroceryLine,
    JudgmentResult,
    LineBuckets,
    PriceCacheEntry,
    TransactionBuckets,
    TransactionSummary,
)
from quicken_helper.storage.upsert import upsert

if TYPE_CHECKING:
    from sqlalchemy import RowMapping

    from quicken_helper.storage.database import Database

__all__ = ["SqlGroceryRepository"]

_TABLES = build_tables_v1(MetaData())
_ITEMS, _SUMMARIES, _PRICES, _JUDGMENTS, _CORRECTIONS = (
    _TABLES[name] for name in TABLE_NAMES
)
_ITEM_KEY = ("order_key", "item_sequence")
_SUMMARY_KEY = ("transaction_key",)
_PRICE_KEY = ("source", "series_id", "year", "period")
_JUDGMENT_KEY = ("normalized_description", "merchant", "list_version")
_PACK_QUANTUM = Decimal(1).scaleb(-PACK_SCALE)


def _utc_now() -> datetime:
    """Return the current UTC time (the production clock)."""
    return datetime.now(UTC)


def _optional_text(value: object) -> str | None:
    """Return a nullable text column value as ``str`` or ``None``.

    Args:
        value: The stored value.

    Returns:
        str | None: The text, or ``None`` for SQL ``NULL``.
    """
    return None if value is None else str(value)


def _pack_size(value: Decimal | None) -> Decimal | None:
    """Return a pack size at the scale of its column.

    A pack size is a unit conversion result and can hold more fractional
    digits than the column, which rejects a value that needs rounding. It is
    descriptive only (the buckets are computed before storage), so it is
    rounded half-even to the column scale here.

    Args:
        value: The computed pack size, or ``None``.

    Returns:
        Decimal | None: The pack size with at most ``PACK_SCALE`` fractional
        digits, or ``None``.
    """
    if value is None:
        return None
    return value.quantize(_PACK_QUANTUM, rounding=ROUND_HALF_EVEN)


def _line_from_row(row: RowMapping) -> GroceryLine:
    """Build the stored line of one ``grocery_item_analysis`` row.

    Args:
        row: The row mapping; decimal columns are already ``Decimal``.

    Returns:
        GroceryLine: The line with its buckets and flags.
    """
    baseline_source = row["baseline_source"]
    flags = cast("list[str]", json.loads(str(row["flags"])))
    return GroceryLine(
        order_key=str(row["order_key"]),
        item_sequence=cast("int", row["item_sequence"]),
        transaction_key=str(row["transaction_key"]),
        description=str(row["description"]),
        normalized_description=str(row["normalized_description"]),
        canonical=_optional_text(row["canonical"]),
        classification=GroceryClass(row["classification"]),
        class_source=ClassSource(row["class_source"]),
        is_deposit=bool(row["is_deposit"]),
        baseline_source=(
            None if baseline_source is None else BaselineSource(baseline_source)
        ),
        baseline_unit_price=cast("Decimal | None", row["baseline_unit_price"]),
        baseline_unit=_optional_text(row["baseline_unit"]),
        baseline_period=_optional_text(row["baseline_period"]),
        quantity=cast("Decimal", row["quantity"]),
        pack_size=cast("Decimal | None", row["pack_size"]),
        pack_unit=_optional_text(row["pack_unit"]),
        buckets=LineBuckets(
            actual=cast("Decimal", row["actual"]),
            necessary=cast("Decimal", row["necessary"]),
            premium=cast("Decimal", row["premium"]),
            discretionary=cast("Decimal", row["discretionary"]),
        ),
        flags=tuple(flags),
        list_version=str(row["list_version"]),
    )


def _summary_from_row(row: RowMapping) -> TransactionSummary:
    """Build the stored summary of one ``grocery_transaction_summary`` row.

    Args:
        row: The row mapping; decimal columns are already ``Decimal``.

    Returns:
        TransactionSummary: The summary with its bucket sums and status.
    """
    return TransactionSummary(
        transaction_key=str(row["transaction_key"]),
        order_key=str(row["order_key"]),
        purchase_date=cast("date", row["purchase_date"]),
        merchant=str(row["merchant"]),
        buckets=TransactionBuckets(
            subtotal=cast("Decimal", row["subtotal"]),
            necessary=cast("Decimal", row["necessary"]),
            premium=cast("Decimal", row["premium"]),
            discretionary=cast("Decimal", row["discretionary"]),
            status=str(row["status"]),
        ),
    )


class SqlGroceryRepository:
    """Stores and reads the grocery analysis state.

    Purpose: the storage adapter of the grocery analysis.

    Responsibilities: item rows, summary rows, the price cache, the judgment
    cache, and corrections. It holds no analysis logic.

    Usage: construct with a callable that returns the storage ``Database``;
    the analysis service and the BLS price source call the port operations.
    Nothing is read, and the callable is not called, at construction.

    Flow: each operation calls the database callable, opens one transaction,
    and reads or writes its table (``store_transaction`` and
    ``delete_transactions`` write two tables in that one transaction).

    Invariants: at most one item row per order key and item sequence, one
    summary row per transaction key, one cached price per source, series,
    year, and period, and one judgment per description, merchant, and list
    version.

    Side effects: every operation reads or writes the database.
    """

    def __init__(
        self,
        database: Callable[[], Database],
        *,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        """Store the collaborators without calling them.

        Args:
            database: Returns the storage database; first called by an
                operation. It may raise ``StorageUnavailableError``.
            clock: Returns the current time for every stored timestamp.

        Returns:
            None
        """
        self._database = database
        self._clock = clock

    def _now_text(self) -> str:
        """Return the clock time as ISO 8601 UTC text."""
        return self._clock().astimezone(UTC).isoformat()

    def store_transaction(
        self, summary: TransactionSummary, lines: Sequence[GroceryLine]
    ) -> None:
        """Replace the item rows and the summary row of one transaction key.

        Args:
            summary: The summary row, keyed by transaction key.
            lines: The complete item rows of the transaction, keyed by order
                key and item sequence.

        Returns:
            None

        Raises:
            sqlalchemy.exc.StatementError: When an amount does not fit its
                column exactly; its ``orig`` is the ``InvalidMoneyValueError``.

        Side effects:
            One transaction holds the removal of the stored item rows of the
            transaction key that are absent from ``lines`` and both upserts,
            so a failure removes nothing and stores neither the lines nor the
            summary.
        """
        analyzed_at = self._now_text()
        # One row per line; the buckets are flattened into their columns.
        item_rows: list[dict[str, object]] = [
            {
                "order_key": line.order_key,
                "item_sequence": line.item_sequence,
                "transaction_key": line.transaction_key,
                "description": line.description,
                "normalized_description": line.normalized_description,
                "canonical": line.canonical,
                "classification": line.classification.value,
                "class_source": line.class_source.value,
                "is_deposit": line.is_deposit,
                "baseline_unit_price": line.baseline_unit_price,
                "baseline_unit": line.baseline_unit,
                "baseline_source": (
                    None if line.baseline_source is None else line.baseline_source.value
                ),
                "baseline_period": line.baseline_period,
                "quantity": line.quantity,
                "pack_size": _pack_size(line.pack_size),
                "pack_unit": line.pack_unit,
                "actual": line.buckets.actual,
                "necessary": line.buckets.necessary,
                "premium": line.buckets.premium,
                "discretionary": line.buckets.discretionary,
                "flags": json.dumps(list(line.flags)),
                "list_version": line.list_version,
                "analyzed_at": analyzed_at,
            }
            for line in lines
        ]
        summary_row: dict[str, object] = {
            "transaction_key": summary.transaction_key,
            "order_key": summary.order_key,
            "purchase_date": summary.purchase_date,
            "merchant": summary.merchant,
            "subtotal": summary.buckets.subtotal,
            "necessary": summary.buckets.necessary,
            "premium": summary.buckets.premium,
            "discretionary": summary.buckets.discretionary,
            "status": summary.buckets.status,
            "analyzed_at": analyzed_at,
        }
        kept = {(line.order_key, line.item_sequence) for line in lines}
        stored_keys = select(_ITEMS.c.order_key, _ITEMS.c.item_sequence).where(
            _ITEMS.c.transaction_key == summary.transaction_key
        )
        with self._database().transaction() as connection:
            # Remove the stored rows of this transaction that the new line
            # set no longer holds (an item that left the grocery set), so the
            # stored rows and the summary describe the same lines.
            for order_key, item_sequence in connection.execute(stored_keys).all():
                if (order_key, item_sequence) not in kept:
                    connection.execute(
                        delete(_ITEMS).where(
                            _ITEMS.c.order_key == order_key,
                            _ITEMS.c.item_sequence == item_sequence,
                        )
                    )
            upsert(connection, _ITEMS, item_rows, key_columns=_ITEM_KEY)
            upsert(connection, _SUMMARIES, [summary_row], key_columns=_SUMMARY_KEY)

    def delete_transactions(self, transaction_keys: Sequence[str]) -> None:
        """Remove the summary rows and the item rows of transaction keys.

        Args:
            transaction_keys: The transaction keys to remove.

        Returns:
            None

        Side effects:
            One transaction holds both deletes; an empty sequence opens no
            transaction and writes nothing.
        """
        if not transaction_keys:
            return
        keys = list(transaction_keys)
        with self._database().transaction() as connection:
            connection.execute(delete(_ITEMS).where(_ITEMS.c.transaction_key.in_(keys)))
            connection.execute(
                delete(_SUMMARIES).where(_SUMMARIES.c.transaction_key.in_(keys))
            )

    def item_lines(self) -> Sequence[GroceryLine]:
        """Return every stored item row, by order key and item sequence."""
        statement = select(_ITEMS).order_by(_ITEMS.c.order_key, _ITEMS.c.item_sequence)
        with self._database().transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Build one line per stored row.
        return tuple(_line_from_row(row) for row in rows)

    def transaction_summaries(self) -> Sequence[TransactionSummary]:
        """Return every stored summary row, by transaction key."""
        statement = select(_SUMMARIES).order_by(_SUMMARIES.c.transaction_key)
        with self._database().transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Build one summary per stored row.
        return tuple(_summary_from_row(row) for row in rows)

    def cached_prices(self, source: str, series_id: str) -> Sequence[PriceCacheEntry]:
        """Return the cached prices of one series.

        Args:
            source: Price source name.
            series_id: Series identifier.

        Returns:
            Sequence[PriceCacheEntry]: The cached periods by year and period.
        """
        statement = (
            select(_PRICES)
            .where(_PRICES.c.source == source, _PRICES.c.series_id == series_id)
            .order_by(_PRICES.c.year, _PRICES.c.period)
        )
        with self._database().transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Build one cache entry per stored row.
        return tuple(
            PriceCacheEntry(
                source=str(row["source"]),
                series_id=str(row["series_id"]),
                area_code=str(row["area_code"]),
                year=int(row["year"]),
                period=str(row["period"]),
                value=row["value"],
                unit=str(row["unit"]),
                fetched_at=datetime.fromisoformat(str(row["fetched_at"])),
            )
            for row in rows
        )

    def put_cached_price(self, entry: PriceCacheEntry) -> None:
        """Upsert one cached price, keyed by source, series, year, and period.

        Args:
            entry: The value to cache.

        Returns:
            None
        """
        row: dict[str, object] = {
            "source": entry.source,
            "series_id": entry.series_id,
            "year": entry.year,
            "period": entry.period,
            "area_code": entry.area_code,
            "value": entry.value,
            "unit": entry.unit,
            "fetched_at": entry.fetched_at.astimezone(UTC).isoformat(),
        }
        with self._database().transaction() as connection:
            upsert(connection, _PRICES, [row], key_columns=_PRICE_KEY)

    def get_judgment(
        self, normalized_description: str, merchant: str, list_version: str
    ) -> JudgmentResult | None:
        """Return the cached judgment of the key, or ``None``.

        Args:
            normalized_description: Normalized item text.
            merchant: Merchant name.
            list_version: Version of the list file.

        Returns:
            JudgmentResult | None: The cached judgment; a judgment of another
            merchant or list version is a miss.
        """
        statement = select(_JUDGMENTS).where(
            _JUDGMENTS.c.normalized_description == normalized_description,
            _JUDGMENTS.c.merchant == merchant,
            _JUDGMENTS.c.list_version == list_version,
        )
        with self._database().transaction() as connection:
            row = connection.execute(statement).mappings().first()
        if row is None:
            return None
        return JudgmentResult(
            classification=GroceryClass(row["classification"]),
            generic_name=_optional_text(row["generic_name"]),
            low_confidence=bool(row["low_confidence"]),
        )

    def put_judgment(
        self,
        normalized_description: str,
        merchant: str,
        list_version: str,
        result: JudgmentResult,
    ) -> None:
        """Cache one judgment under the key, replacing an earlier one.

        Args:
            normalized_description: Normalized item text.
            merchant: Merchant name.
            list_version: Version of the list file.
            result: The judgment to cache.

        Returns:
            None
        """
        row: dict[str, object] = {
            "normalized_description": normalized_description,
            "merchant": merchant,
            "list_version": list_version,
            "classification": result.classification.value,
            "generic_name": result.generic_name,
            "low_confidence": result.low_confidence,
            "created_at": self._now_text(),
        }
        with self._database().transaction() as connection:
            upsert(connection, _JUDGMENTS, [row], key_columns=_JUDGMENT_KEY)

    def add_correction(self, correction: GroceryCorrection) -> None:
        """Record one user correction as a new row.

        Args:
            correction: The correction to record.

        Returns:
            None
        """
        with self._database().transaction() as connection:
            connection.execute(
                insert(_CORRECTIONS).values(
                    normalized_description=correction.normalized_description,
                    classification=correction.classification.value,
                    canonical=correction.canonical,
                    corrected_at=self._now_text(),
                )
            )

    def corrections(self) -> Sequence[GroceryCorrection]:
        """Return the recorded corrections in insertion order."""
        statement = select(_CORRECTIONS).order_by(_CORRECTIONS.c.id)
        with self._database().transaction() as connection:
            rows = connection.execute(statement).mappings().all()
        # Build one correction per stored row.
        return tuple(
            GroceryCorrection(
                normalized_description=str(row["normalized_description"]),
                classification=GroceryClass(row["classification"]),
                canonical=_optional_text(row["canonical"]),
            )
            for row in rows
        )
