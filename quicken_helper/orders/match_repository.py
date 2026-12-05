"""``MatchRepository``: persisted matches, reviews, and rejections.

The latest matching state is stored, not an event log: ``auto`` matches and
reviews are replaced by every run, ``manual`` matches survive runs, and an
unpaired (target, transaction key) is remembered as a rejection.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Literal

from sqlalchemy import Table, and_, delete, insert, select

from quicken_helper.orders import schema
from quicken_helper.orders.matching.assign import MatchResult, Rejection, ReviewItem
from quicken_helper.orders.matching.targets import TargetRef
from quicken_helper.orders.transactions import SourceTransaction

if TYPE_CHECKING:
    from sqlalchemy import ColumnElement, Connection, RowMapping

    from quicken_helper.storage.database import Database

__all__ = ["MatchRepository", "MatchRow", "MatchStatus"]

type MatchStatus = Literal["auto", "manual"]


@dataclass(frozen=True, kw_only=True)
class MatchRow:
    """One stored match of a target and a transaction.

    Attributes:
        target: The matched target.
        transaction_key: The matched transaction key.
        account: The transaction's account name.
        transaction_date: The transaction date, or ``None``.
        transaction_amount: The signed transaction amount.
        status: ``auto`` (from a run) or ``manual`` (pinned by the owner).
    """

    target: TargetRef
    transaction_key: str
    account: str
    transaction_date: date | None
    transaction_amount: Decimal
    status: MatchStatus


class MatchRepository:
    """Stores and reads the matching state of orders.

    Usage: the match service calls ``replace_auto_results`` after a run, and
    ``pin`` and ``unpin`` for manual operations. Each call runs in its own
    transaction. Targets of orders that are not stored are skipped on write.

    Attributes:
        _database: The storage database.
    """

    def __init__(self, database: Database) -> None:
        """Create the repository.

        Args:
            database: The storage database (connection provider).
        """
        self._database = database

    def replace_auto_results(
        self, result: MatchResult, *, transactions: Mapping[str, SourceTransaction]
    ) -> None:
        """Replace every ``auto`` match and every review with a run's result.

        Args:
            result: The matching result.
            transactions: The run's transactions by key, for the match details.

        Side effects:
            Deletes all ``auto`` matches and reviews, then inserts the result's
            pairs as ``auto`` and its reviews; ``manual`` matches are kept.
        """
        matches = schema.order_matches
        with self._database.transaction() as connection:
            connection.execute(delete(matches).where(matches.c.status == "auto"))
            connection.execute(delete(schema.order_match_reviews))
            pks = _order_pks(connection)
            # Insert each pair with the details of its transaction.
            for pair in result.pairs:
                _insert_match(
                    connection,
                    pks[(pair.target.retailer, pair.target.order_id)],
                    pair.target,
                    transactions[pair.transaction_key],
                    "auto",
                )
            # Insert each review with its sorted candidate keys.
            for review in result.reviews:
                connection.execute(
                    insert(schema.order_match_reviews).values(
                        order_pk=pks[(review.target.retailer, review.target.order_id)],
                        target_kind=review.target.kind,
                        target_position=review.target.position,
                        reason=review.reason,
                        candidate_keys=",".join(review.candidate_keys),
                    )
                )

    def pin(self, target: TargetRef, transaction: SourceTransaction) -> None:
        """Store a ``manual`` match; drop the target's review and the pair's rejection.

        Args:
            target: The target.
            transaction: The transaction.

        Raises:
            KeyError: When the target's order is not stored.
            sqlalchemy.exc.IntegrityError: When the key or target is matched.

        Side effects:
            One transaction: inserts the match, deletes the target's review (a
            pinned target is never under review), and deletes the rejection of
            this (target, key).
        """
        rejections = schema.order_match_rejections
        reviews = schema.order_match_reviews
        with self._database.transaction() as connection:
            order_pk = _order_pks(connection)[(target.retailer, target.order_id)]
            _insert_match(connection, order_pk, target, transaction, "manual")
            connection.execute(
                delete(reviews).where(_target_clause(reviews, order_pk, target))
            )
            connection.execute(
                delete(rejections).where(
                    _target_clause(rejections, order_pk, target),
                    rejections.c.transaction_key == transaction.key,
                )
            )

    def unpin(self, target: TargetRef) -> str | None:
        """Remove a target's match and record a rejection of that pair.

        Args:
            target: The target.

        Returns:
            The unpaired transaction key, or ``None`` when the target had no
            match (nothing is written then).
        """
        matches = schema.order_matches
        with self._database.transaction() as connection:
            order_pk = _order_pks(connection).get((target.retailer, target.order_id))
            if order_pk is None:
                return None
            key = connection.execute(
                select(matches.c.transaction_key).where(
                    _target_clause(matches, order_pk, target)
                )
            ).scalar_one_or_none()
            if key is None:
                return None
            connection.execute(
                delete(matches).where(_target_clause(matches, order_pk, target))
            )
            connection.execute(
                insert(schema.order_match_rejections).values(
                    order_pk=order_pk,
                    target_kind=target.kind,
                    target_position=target.position,
                    transaction_key=key,
                )
            )
            return str(key)

    def list_matches(self) -> tuple[MatchRow, ...]:
        """Return every match sorted by target.

        Returns:
            The matches.
        """
        rows = self._read(schema.order_matches)
        # Map each joined row to a typed match row.
        return tuple(
            MatchRow(
                target=_target(row),
                transaction_key=str(row["transaction_key"]),
                account=str(row["account"]),
                transaction_date=row["transaction_date"],
                transaction_amount=row["transaction_amount"],
                status="manual" if row["status"] == "manual" else "auto",
            )
            for row in rows
        )

    def list_reviews(self) -> tuple[ReviewItem, ...]:
        """Return every review sorted by target.

        Returns:
            The reviews.
        """
        rows = self._read(schema.order_match_reviews)
        # Split the comma-joined candidate keys back into a sorted tuple.
        return tuple(
            ReviewItem(
                _target(row),
                row["reason"],
                tuple(key for key in str(row["candidate_keys"]).split(",") if key),
            )
            for row in rows
        )

    def list_rejections(self) -> tuple[Rejection, ...]:
        """Return every rejection sorted by target.

        Returns:
            The rejections.
        """
        rows = self._read(schema.order_match_rejections)
        return tuple(
            Rejection(_target(row), str(row["transaction_key"])) for row in rows
        )

    def _read(self, table: Table) -> list[RowMapping]:
        """Read a target table joined with ``orders``, sorted by target.

        Args:
            table: A table with ``order_pk``, ``target_kind``, ``target_position``.

        Returns:
            Row mappings carrying the table columns plus ``retailer`` and
            ``order_id``.
        """
        orders = schema.orders
        statement = (
            select(table, orders.c.retailer, orders.c.order_id)
            .join(orders, orders.c.id == table.c.order_pk)
            .order_by(
                orders.c.retailer,
                orders.c.order_id,
                table.c.target_kind,
                table.c.target_position,
            )
        )
        with self._database.transaction() as connection:
            return list(connection.execute(statement).mappings().all())


def _order_pks(connection: Connection) -> dict[tuple[str, str], int]:
    """Return the primary key of every stored order by (retailer, order id).

    Args:
        connection: The open connection.

    Returns:
        The mapping.
    """
    orders = schema.orders
    rows = connection.execute(
        select(orders.c.id, orders.c.retailer, orders.c.order_id)
    ).mappings()
    return {(str(r["retailer"]), str(r["order_id"])): int(r["id"]) for r in rows}


def _insert_match(
    connection: Connection,
    order_pk: int,
    target: TargetRef,
    transaction: SourceTransaction,
    status: MatchStatus,
) -> None:
    """Insert one match row.

    Args:
        connection: The open connection.
        order_pk: The order's primary key.
        target: The target.
        transaction: The matched transaction.
        status: ``auto`` or ``manual``.
    """
    connection.execute(
        insert(schema.order_matches).values(
            order_pk=order_pk,
            target_kind=target.kind,
            target_position=target.position,
            transaction_key=transaction.key,
            account=transaction.account,
            transaction_date=transaction.date,
            transaction_amount=transaction.amount,
            status=status,
        )
    )


def _target_clause(
    table: Table, order_pk: int, target: TargetRef
) -> ColumnElement[bool]:
    """Return the WHERE clause selecting one target's rows of ``table``.

    Args:
        table: A table with target columns.
        order_pk: The order's primary key.
        target: The target.

    Returns:
        The SQL expression.
    """
    return and_(
        table.c.order_pk == order_pk,
        table.c.target_kind == target.kind,
        table.c.target_position == target.position,
    )


def _target(row: RowMapping) -> TargetRef:
    """Return the target reference of a joined target row.

    Args:
        row: A row carrying ``retailer``, ``order_id``, and the target columns.

    Returns:
        The target reference.
    """
    return TargetRef(
        str(row["retailer"]),
        str(row["order_id"]),
        row["target_kind"],
        int(row["target_position"]),
    )
