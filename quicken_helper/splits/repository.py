"""``SplitReviewRepository``: the only access to the splits tables (SB26).

The repository stores one build per matched transaction (its splits, item
allocations, flag reasons, and review state) and the manual item tag
overrides. Each public method runs in its own database transaction.

Rules:

- ``save_build`` replaces the splits of one transaction in one transaction:
  the build row is deleted (its lines and item allocations go with it by
  cascade) and inserted again. When the stored fingerprint equals the new one
  nothing is written, so an approved row stays approved (SB22).
- A new or changed build is ``flagged`` when it carries a flag reason and
  ``pending`` otherwise (SB21).
- ``list_rows`` orders rows in Python: ``flagged``, ``pending``, ``approved``;
  within a state by transaction date descending with undated rows last, then
  by ``transaction_key`` (SB24).
- ``built_at``, ``approved_at``, and ``updated_at`` come from the injected
  clock as ISO 8601 UTC text (SB25).
- A ``sqlalchemy.exc.SQLAlchemyError`` is raised as ``ReviewStorageError``; a
  ``StorageUnavailableError`` passes through unchanged.

The split mode is not stored here as a setting; it is the settings-file key
``splits.mode``. Each build records the mode it was built with. The record
types live in ``quicken_helper.splits.review_records`` and are re-exported here.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

from sqlalchemy import MetaData, delete, insert, select, update
from sqlalchemy.exc import SQLAlchemyError

from quicken_helper.splits.errors import ReviewStorageError
from quicken_helper.splits.migrations import TABLE_NAMES, build_tables_v1
from quicken_helper.splits.review_records import (
    BuildWrite,
    ReviewState,
    SplitBuildRecord,
    StoredItemAllocation,
    StoredSplit,
)

if TYPE_CHECKING:
    from sqlalchemy import Connection, RowMapping

    from quicken_helper.storage.database import Database

__all__ = [
    "BuildWrite",
    "ReviewState",
    "SplitBuildRecord",
    "SplitReviewRepository",
    "StoredItemAllocation",
    "StoredSplit",
]

_LOGGER = logging.getLogger(__name__)

_TABLES = build_tables_v1(MetaData())
_BUILDS, _LINES, _LINE_ITEMS, _TAGS = (_TABLES[name] for name in TABLE_NAMES)
_STATE_RANK: dict[str, int] = {"flagged": 0, "pending": 1, "approved": 2}


def _sort_key(record: SplitBuildRecord) -> tuple[int, bool, int, str]:
    """Return the SB24 sort key of a stored build.

    Args:
        record: The stored build.

    Returns:
        The state rank, whether the row is undated, the negated date ordinal,
        and the transaction key, so ``sorted`` yields flagged, pending, then
        approved rows, newest first, undated rows last, ties by key.
    """
    day = record.transaction_date
    ordinal = 0 if day is None else -day.toordinal()
    return (
        _STATE_RANK[record.review_state],
        day is None,
        ordinal,
        record.transaction_key,
    )


class SplitReviewRepository:
    """Stores and reads split builds, review states, and item tag overrides.

    Usage: construct over the storage ``Database`` with an injected clock; the
    review service saves builds, reads rows, approves, and edits tag overrides.
    The repository holds no state besides its collaborators and applies no
    review rule beyond the state of a new build and the approve updates.

    Side effects: every public method reads or writes the database in one
    transaction.
    """

    def __init__(self, database: Database, *, clock: Callable[[], datetime]) -> None:
        """Create the repository.

        Args:
            database: The storage database (connection provider).
            clock: Returns the current time for every stored timestamp.
        """
        self._database = database
        self._clock = clock

    def _now(self) -> str:
        """Return the clock time as ISO 8601 UTC text."""
        return self._clock().astimezone(UTC).isoformat()

    @contextmanager
    def _transaction(self) -> Iterator[Connection]:
        """Open one transaction and raise database failures as review errors.

        Yields:
            Connection: The transaction's connection.

        Raises:
            ReviewStorageError: When the database raises ``SQLAlchemyError``;
                ``StorageUnavailableError`` and every other error pass through.
        """
        try:
            with self._database.transaction() as connection:
                yield connection
        except SQLAlchemyError as error:
            # The message names the error type only; the statement text and its
            # parameters can hold personal data and are not logged.
            _LOGGER.warning("Split review storage failed: %s", type(error).__name__)
            raise ReviewStorageError("The split review store failed.") from error

    def save_build(self, write: BuildWrite) -> bool:
        """Replace the stored build of one transaction unless it is unchanged.

        Args:
            write: The transaction, fingerprint, split mode, and build result.

        Returns:
            ``True`` when the build was written; ``False`` when the stored
            fingerprint equals ``write.input_fingerprint`` and nothing changed.

        Raises:
            ReviewStorageError: When the database fails.
        """
        result = write.result
        key = write.transaction_key
        with self._transaction() as connection:
            stored = connection.execute(
                select(_BUILDS.c.input_fingerprint).where(
                    _BUILDS.c.transaction_key == key
                )
            ).scalar_one_or_none()
            if stored == write.input_fingerprint:
                return False
            # Delete and insert, so the cascade replaces every split line and
            # item allocation of the transaction in this one transaction.
            connection.execute(delete(_BUILDS).where(_BUILDS.c.transaction_key == key))
            connection.execute(
                insert(_BUILDS).values(
                    transaction_key=key,
                    retailer=write.retailer,
                    order_id=write.order_id,
                    transaction_amount=write.transaction_amount,
                    transaction_date=write.transaction_date,
                    payee=write.payee,
                    split_mode=write.split_mode.value,
                    input_fingerprint=write.input_fingerprint,
                    review_state="flagged" if result.flags else "pending",
                    flag_reasons=json.dumps([flag.value for flag in result.flags]),
                    built_at=self._now(),
                    approved_at=None,
                )
            )
            # Insert each split line and, behind it, its item allocations.
            for split in result.splits:
                connection.execute(
                    insert(_LINES).values(
                        transaction_key=key,
                        position=split.position,
                        category=split.category,
                        tag=split.tag,
                        memo=split.memo,
                        amount=split.amount,
                    )
                )
                connection.execute(
                    insert(_LINE_ITEMS),
                    [
                        {
                            "transaction_key": key,
                            "position": split.position,
                            "item_key": allocation.item_key,
                            "allocated_amount": allocation.amount,
                        }
                        for allocation in split.items
                    ],
                )
        return True

    def get(self, transaction_key: str) -> SplitBuildRecord | None:
        """Return the stored build of one transaction.

        Args:
            transaction_key: The transaction key.

        Returns:
            The build with its splits, or ``None`` when none is stored.

        Raises:
            ReviewStorageError: When the database fails.
        """
        records = self._read(transaction_key)
        return records[0] if records else None

    def list_rows(self) -> tuple[SplitBuildRecord, ...]:
        """Return every stored build in the SB24 order.

        Returns:
            The builds: flagged, pending, then approved; within a state newest
            date first, undated rows last, ties by transaction key.

        Raises:
            ReviewStorageError: When the database fails.
        """
        return tuple(sorted(self._read(None), key=_sort_key))

    def approve(self, transaction_key: str) -> bool:
        """Mark a pending or flagged build approved; flag reasons stay as history.

        Args:
            transaction_key: The transaction key.

        Returns:
            ``True`` when a row changed; ``False`` when the build is missing or
            already approved.

        Raises:
            ReviewStorageError: When the database fails.
        """
        statement = (
            update(_BUILDS)
            .where(
                _BUILDS.c.transaction_key == transaction_key,
                _BUILDS.c.review_state != "approved",
            )
            .values(review_state="approved", approved_at=self._now())
        )
        with self._transaction() as connection:
            changed = connection.execute(statement).rowcount
        return changed > 0

    def approve_unflagged(self) -> int:
        """Approve every pending build in one update; other states are untouched.

        Returns:
            The number of approved builds.

        Raises:
            ReviewStorageError: When the database fails.
        """
        statement = (
            update(_BUILDS)
            .where(_BUILDS.c.review_state == "pending")
            .values(review_state="approved", approved_at=self._now())
        )
        with self._transaction() as connection:
            return connection.execute(statement).rowcount

    def tag_overrides(self, retailer: str, order_id: str) -> dict[str, str]:
        """Return the manual tag overrides of the items of one order.

        Args:
            retailer: The retailer of the order.
            order_id: The order identifier.

        Returns:
            The override tag of each overridden item, keyed by item key.

        Raises:
            ReviewStorageError: When the database fails.
        """
        statement = select(_TAGS.c.item_key, _TAGS.c.tag).where(
            _TAGS.c.retailer == retailer, _TAGS.c.order_id == order_id
        )
        with self._transaction() as connection:
            rows = connection.execute(statement).all()
        # Key each override tag by its item.
        return {str(row.item_key): str(row.tag) for row in rows}

    def set_tag_override(
        self, retailer: str, order_id: str, item_keys: Sequence[str], tag: str
    ) -> None:
        """Set or clear the tag override of items of one order (SB19, SB20).

        Args:
            retailer: The retailer of the order.
            order_id: The order identifier.
            item_keys: The items whose override changes.
            tag: The validated tag; an empty tag clears the overrides.

        Returns:
            None. The overrides are replaced in one transaction.

        Raises:
            ReviewStorageError: When the database fails.
        """
        now = self._now()
        with self._transaction() as connection:
            connection.execute(
                delete(_TAGS).where(
                    _TAGS.c.retailer == retailer,
                    _TAGS.c.order_id == order_id,
                    _TAGS.c.item_key.in_(list(item_keys)),
                )
            )
            # An empty tag only clears; a non-empty tag inserts one row per item.
            if tag and item_keys:
                connection.execute(
                    insert(_TAGS),
                    [
                        {
                            "retailer": retailer,
                            "order_id": order_id,
                            "item_key": item_key,
                            "tag": tag,
                            "updated_at": now,
                        }
                        for item_key in item_keys
                    ],
                )

    def _read(self, transaction_key: str | None) -> list[SplitBuildRecord]:
        """Read builds with their split lines and item allocations.

        Args:
            transaction_key: One transaction key, or ``None`` for every build.

        Returns:
            The builds in storage order with their splits in position order.

        Raises:
            ReviewStorageError: When the database fails.
        """
        builds = select(_BUILDS)
        lines = select(_LINES).order_by(_LINES.c.position)
        items = select(_LINE_ITEMS).order_by(_LINE_ITEMS.c.item_key)
        # A single-key read filters every table by the key.
        if transaction_key is not None:
            builds = builds.where(_BUILDS.c.transaction_key == transaction_key)
            lines = lines.where(_LINES.c.transaction_key == transaction_key)
            items = items.where(_LINE_ITEMS.c.transaction_key == transaction_key)
        with self._transaction() as connection:
            build_rows = connection.execute(builds).mappings().all()
            line_rows = connection.execute(lines).mappings().all()
            item_rows = connection.execute(items).mappings().all()
        allocations: dict[tuple[str, int], list[StoredItemAllocation]] = {}
        # Group the item allocations by their split line.
        for row in item_rows:
            allocations.setdefault(
                (row["transaction_key"], row["position"]), []
            ).append(
                StoredItemAllocation(
                    item_key=row["item_key"], amount=row["allocated_amount"]
                )
            )
        splits: dict[str, list[StoredSplit]] = {}
        # Group the split lines by their build, in position order.
        for row in line_rows:
            key = (row["transaction_key"], row["position"])
            splits.setdefault(row["transaction_key"], []).append(
                _split_from_row(row, tuple(allocations.get(key, ())))
            )
        # Assemble one record per build row.
        return [
            _record_from_row(row, tuple(splits.get(row["transaction_key"], ())))
            for row in build_rows
        ]


def _split_from_row(
    row: RowMapping, items: tuple[StoredItemAllocation, ...]
) -> StoredSplit:
    """Return a stored split from a ``split_lines`` row.

    Args:
        row: The split line row.
        items: The item allocations of the line.

    Returns:
        The stored split.
    """
    return StoredSplit(
        position=row["position"],
        category=row["category"],
        tag=row["tag"],
        memo=row["memo"],
        amount=row["amount"],
        items=items,
    )


def _record_from_row(
    row: RowMapping, splits: tuple[StoredSplit, ...]
) -> SplitBuildRecord:
    """Return a stored build from a ``split_builds`` row.

    Args:
        row: The build row.
        splits: The stored splits of the build in position order.

    Returns:
        The stored build.
    """
    reasons = cast("list[str]", json.loads(row["flag_reasons"]))
    return SplitBuildRecord(
        transaction_key=row["transaction_key"],
        retailer=row["retailer"],
        order_id=row["order_id"],
        transaction_amount=row["transaction_amount"],
        transaction_date=row["transaction_date"],
        payee=row["payee"],
        split_mode=row["split_mode"],
        input_fingerprint=row["input_fingerprint"],
        review_state=cast("ReviewState", row["review_state"]),
        flag_reasons=tuple(reasons),
        built_at=row["built_at"],
        approved_at=row["approved_at"],
        splits=splits,
    )
