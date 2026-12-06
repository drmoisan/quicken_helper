"""``SyncHistoryRepository``: the per-retailer sync history (spec ``## Data & State``).

The table ``retailer_sync_history`` holds one row per retailer. A successful
submission writes ``last_success_at`` (the submission's ``captured_at``), its
counts, and its not-imported entries (at most 200, as JSON text), and clears
the four error columns. A failed submission writes the error code, reason,
rule, and value-free shape report and leaves every other column unchanged.
``read_all`` returns one entry per sync retailer, with nulls for a retailer
that has no row. The only amounts stored are the stated amounts of the
not-imported entries; the only other retailer-derived content is the shape
report.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, cast

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, Text, select

from quicken_helper.orders.adapters.not_imported import NotImportedOrder
from quicken_helper.storage.upsert import upsert

if TYPE_CHECKING:
    from sqlalchemy import RowMapping

    from quicken_helper.storage.database import Database

__all__ = [
    "NOT_IMPORTED_CAP",
    "SYNC_RETAILERS",
    "SyncCounts",
    "SyncHistoryEntry",
    "SyncHistoryRepository",
    "retailer_sync_history",
]

NOT_IMPORTED_CAP = 200
SYNC_RETAILERS: tuple[str, ...] = ("target", "walmart")

_metadata = MetaData()
# The live table; its DDL equals version 1 of ``sync_history_migrations``.
retailer_sync_history = Table(
    "retailer_sync_history",
    _metadata,
    Column("retailer", String, primary_key=True),
    Column("last_success_at", String, nullable=True),
    Column("orders_parsed", Integer, nullable=True),
    Column("orders_created", Integer, nullable=True),
    Column("orders_updated", Integer, nullable=True),
    Column("orders_unchanged", Integer, nullable=True),
    Column("orders_before_start_date", Integer, nullable=True),
    Column("orders_not_imported", Integer, nullable=True),
    Column("last_not_imported", Text, nullable=True),
    Column("last_error_code", Integer, nullable=True),
    Column("last_error_reason", String, nullable=True),
    Column("last_error_rule", String, nullable=True),
    Column("last_error_shape", Text, nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

_COUNT_COLUMNS = (
    "orders_parsed",
    "orders_created",
    "orders_updated",
    "orders_unchanged",
    "orders_before_start_date",
    "orders_not_imported",
)
_ERROR_COLUMNS = (
    "last_error_code",
    "last_error_reason",
    "last_error_rule",
    "last_error_shape",
)


@dataclass(frozen=True, kw_only=True)
class SyncCounts:
    """The counts of one successful submission.

    Attributes:
        orders_parsed: Orders read from the captures (built and reported).
        orders_created: Orders inserted.
        orders_updated: Orders whose content changed.
        orders_unchanged: Orders already stored with the same content.
        orders_before_start_date: Orders skipped as dated before the sync start.
        orders_not_imported: Orders reported and not stored (every entry, even
            beyond the stored cap).
    """

    orders_parsed: int
    orders_created: int
    orders_updated: int
    orders_unchanged: int
    orders_before_start_date: int
    orders_not_imported: int

    def to_json(self) -> dict[str, int]:
        """Return the six counts keyed by their protocol names.

        Returns:
            dict[str, int]: The counts in a fixed order.
        """
        return {
            "orders_parsed": self.orders_parsed,
            "orders_created": self.orders_created,
            "orders_updated": self.orders_updated,
            "orders_unchanged": self.orders_unchanged,
            "orders_before_start_date": self.orders_before_start_date,
            "orders_not_imported": self.orders_not_imported,
        }


@dataclass(frozen=True, kw_only=True)
class SyncHistoryEntry:
    """The stored sync history of one retailer.

    Attributes:
        retailer: The retailer identifier.
        last_success_at: ``captured_at`` of the last successful submission, or
            ``None``.
        counts: The counts of that submission, or ``None``.
        not_imported: Its not-imported entries in protocol form (at most 200).
        last_error_code: Error code of the last failure, or ``None``.
        last_error_reason: Reason code of the last failure, or ``None``.
        last_error_rule: Capture rule of the last failure, or ``None``.
        last_error_shape: Value-free shape report of the last failure, or
            ``None``.
    """

    retailer: str
    last_success_at: str | None = None
    counts: SyncCounts | None = None
    not_imported: tuple[dict[str, object], ...] = ()
    last_error_code: int | None = None
    last_error_reason: str | None = None
    last_error_rule: str | None = None
    last_error_shape: tuple[dict[str, str], ...] | None = None


def _decode_list(text: str | None) -> list[object]:
    """Decode a stored JSON array, or return an empty list for null.

    Args:
        text: The stored JSON text, or ``None``.

    Returns:
        list[object]: The decoded elements.
    """
    return [] if text is None else cast("list[object]", json.loads(text))


def _entry_from_row(row: RowMapping) -> SyncHistoryEntry:
    """Build a history entry from one stored row.

    Args:
        row: The ``retailer_sync_history`` row.

    Returns:
        SyncHistoryEntry: The entry.
    """
    # The counts exist only once a submission succeeded; read each count column.
    counts = (
        None
        if row["last_success_at"] is None
        else SyncCounts(**{name: int(row[name]) for name in _COUNT_COLUMNS})
    )
    shape_text = cast("str | None", row["last_error_shape"])
    # The JSON columns decode to lists of entry objects; null means no report.
    return SyncHistoryEntry(
        retailer=str(row["retailer"]),
        last_success_at=cast("str | None", row["last_success_at"]),
        counts=counts,
        not_imported=tuple(
            cast("dict[str, object]", entry)
            for entry in _decode_list(cast("str | None", row["last_not_imported"]))
        ),
        last_error_code=cast("int | None", row["last_error_code"]),
        last_error_reason=cast("str | None", row["last_error_reason"]),
        last_error_rule=cast("str | None", row["last_error_rule"]),
        last_error_shape=(
            None
            if shape_text is None
            else tuple(
                cast("dict[str, str]", entry) for entry in _decode_list(shape_text)
            )
        ),
    )


class SyncHistoryRepository:
    """Reads and writes the ``retailer_sync_history`` table.

    Usage: construct over the orders storage database with an injected clock;
    the sidecar calls ``record_success`` or ``record_failure`` once per
    submission and ``read_all`` for ``orders.sync.status``. Each call runs in
    its own transaction.

    Attributes:
        _database: The storage database.
        _clock: Returns the current time for ``updated_at``.
    """

    def __init__(self, database: Database, *, clock: Callable[[], datetime]) -> None:
        """Create the repository.

        Args:
            database: The storage database (migrated by the catalog registry).
            clock: Returns the current time.
        """
        self._database = database
        self._clock = clock

    def read_all(
        self, retailers: Sequence[str] = SYNC_RETAILERS
    ) -> tuple[SyncHistoryEntry, ...]:
        """Return one history entry per retailer, in the given order.

        Args:
            retailers: The retailer identifiers to report.

        Returns:
            tuple[SyncHistoryEntry, ...]: One entry per retailer; a retailer
            without a row has an entry whose fields are all null or empty.
        """
        with self._database.transaction() as connection:
            rows = connection.execute(select(retailer_sync_history)).mappings().all()
        # Index the stored rows by retailer.
        stored = {str(row["retailer"]): _entry_from_row(row) for row in rows}
        # Report every requested retailer, stored or not, in request order.
        return tuple(
            stored.get(retailer, SyncHistoryEntry(retailer=retailer))
            for retailer in retailers
        )

    def record_success(
        self,
        retailer: str,
        captured_at: str,
        counts: SyncCounts,
        not_imported: Sequence[NotImportedOrder],
    ) -> None:
        """Record a successful submission and clear the last error.

        Args:
            retailer: The retailer identifier.
            captured_at: The submission's capture time (date-time text).
            counts: The submission's counts.
            not_imported: Its not-imported entries; the first 200 are stored.

        Returns:
            None. Side effect: upserts the retailer's row.
        """
        # Store the protocol form of the first 200 entries; the count keeps all.
        entries = [entry.to_json() for entry in not_imported[:NOT_IMPORTED_CAP]]
        row: dict[str, object] = {
            "retailer": retailer,
            "last_success_at": captured_at,
            **counts.to_json(),
            "last_not_imported": json.dumps(entries),
            "updated_at": self._clock(),
        }
        # A success clears every error column of the row.
        row.update(dict.fromkeys(_ERROR_COLUMNS))
        self._write(row)

    def record_failure(
        self,
        retailer: str,
        code: int,
        reason: str,
        rule: str | None,
        shape_report: Sequence[Mapping[str, str]],
    ) -> None:
        """Record a failed submission; the last success stays unchanged.

        Args:
            retailer: The retailer identifier.
            code: The JSON-RPC error code of the failure.
            reason: The reason code (``unknown_shape`` or ``unknown_rule``).
            rule: The capture rule identifier, or ``None``.
            shape_report: The value-free shape report (may be empty).

        Returns:
            None. Side effect: upserts the retailer's error columns only.
        """
        self._write(
            {
                "retailer": retailer,
                "last_error_code": code,
                "last_error_reason": reason,
                "last_error_rule": rule,
                "last_error_shape": json.dumps([dict(entry) for entry in shape_report]),
                "updated_at": self._clock(),
            }
        )

    def _write(self, row: Mapping[str, object]) -> None:
        """Insert the row, or update only the columns it names.

        Args:
            row: The retailer key and the columns to write.

        Returns:
            None. Side effect: one upsert in its own transaction.
        """
        with self._database.transaction() as connection:
            upsert(connection, retailer_sync_history, [row], key_columns=("retailer",))
