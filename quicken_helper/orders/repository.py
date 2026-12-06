"""``OrderRepository``: idempotent order upserts and order reads.

Each order is stored as one ``orders`` row with its item, charge, and refund
rows. ``upsert`` compares a canonical content hash, so re-importing identical
content executes no write; changed content replaces the child rows and drops
the match state that no longer applies to the order's targets.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import and_, delete, insert, select, update

from quicken_helper.orders import schema
from quicken_helper.orders.matching.targets import (
    MatchTarget,
    charge_sign_amount,
    order_targets,
)
from quicken_helper.orders.model import Order, OrderCharge, OrderItem, OrderRefund

if TYPE_CHECKING:
    from sqlalchemy import Connection, RowMapping, Table

    from quicken_helper.storage.database import Database

__all__ = ["OrderRepository", "UpsertOutcome", "content_hash"]


class UpsertOutcome(StrEnum):
    """The result of one ``OrderRepository.upsert`` call."""

    INSERTED = "inserted"
    UPDATED = "updated"
    UNCHANGED = "unchanged"


def _amount_text(value: Decimal | None) -> str | None:
    """Return ``format(value, "f")`` or ``None``.

    Args:
        value: An amount or ``None``.

    Returns:
        Positional decimal text, or ``None``.
    """
    return None if value is None else format(value, "f")


def _date_text(value: date | None) -> str | None:
    """Return ISO date text or ``None``.

    Args:
        value: A date or ``None``.

    Returns:
        ``YYYY-MM-DD`` text, or ``None``.
    """
    return None if value is None else value.isoformat()


def canonical_order(order: Order) -> dict[str, object]:
    """Return the canonical JSON-ready mapping of every ``Order`` field.

    Args:
        order: The order.

    Returns:
        A mapping with amounts as positional text, dates as ISO text, and
        ``None`` for omitted values.
    """
    return {
        "retailer": order.retailer,
        "order_id": order.order_id,
        "order_date": order.order_date.isoformat(),
        # Child rows keep their tuple order, which is their position.
        "items": [
            {
                "description": item.description,
                "quantity": _amount_text(item.quantity),
                "unit_price": _amount_text(item.unit_price),
                "line_total": _amount_text(item.line_total),
                "item_tax": _amount_text(item.item_tax),
                "returned": item.returned,
            }
            for item in order.items
        ],
        "charges": [
            {
                "amount": _amount_text(charge.amount),
                "charge_date": _date_text(charge.charge_date),
            }
            for charge in order.charges
        ],
        "refunds": [
            {
                "item_position": refund.item_position,
                "amount": _amount_text(refund.amount),
                "refund_date": _date_text(refund.refund_date),
            }
            for refund in order.refunds
        ],
        "subtotal": _amount_text(order.subtotal),
        "tax": _amount_text(order.tax),
        "shipping": _amount_text(order.shipping),
        "fees": _amount_text(order.fees),
        "discounts": _amount_text(order.discounts),
        "total": _amount_text(order.total),
        "charges_complete": order.charges_complete,
        "unverified_checks": list(order.unverified_checks),
    }


def content_hash(order: Order) -> str:
    """Return the SHA-256 of the canonical JSON of an order (keys sorted).

    Args:
        order: The order.

    Returns:
        The lowercase hexadecimal hash.
    """
    text = json.dumps(canonical_order(order), sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class OrderRepository:
    """Stores and reads orders.

    Usage: construct over the storage ``Database`` and a clock; the import
    service calls ``upsert`` once per order, and the match service and sidecar
    read through ``list_orders`` and ``get_order``. Each call runs in its own
    transaction.

    Attributes:
        _database: The storage database.
        _clock: Supplies ``imported_at``.
    """

    def __init__(self, database: Database, *, clock: Callable[[], datetime]) -> None:
        """Create the repository.

        Args:
            database: The storage database (connection provider).
            clock: Returns the current time for ``imported_at``.
        """
        self._database = database
        self._clock = clock

    def upsert(self, order: Order) -> UpsertOutcome:
        """Insert, replace, or keep one order by its (retailer, order id).

        Args:
            order: The order.

        Returns:
            ``INSERTED`` for a new order, ``UNCHANGED`` (no write) for identical
            content, ``UPDATED`` for changed content.

        Side effects:
            Writes the order and child rows; on update, deletes the order's
            ``auto`` matches and reviews, ``manual`` matches whose target is gone
            or changed amount, and rejections of removed targets.
        """
        digest = content_hash(order)
        with self._database.transaction() as connection:
            existing = (
                connection.execute(
                    select(schema.orders.c.id, schema.orders.c.content_hash).where(
                        schema.orders.c.retailer == order.retailer,
                        schema.orders.c.order_id == order.order_id,
                    )
                )
                .mappings()
                .first()
            )
            # Route by the stored hash: absent means insert, equal means no
            # write at all, different means replace and reconcile match state.
            if existing is None:
                order_pk = connection.execute(
                    insert(schema.orders)
                    .values(**self._order_values(order, digest))
                    .returning(schema.orders.c.id)
                ).scalar_one()
                _insert_children(connection, int(order_pk), order)
                return UpsertOutcome.INSERTED
            if existing["content_hash"] == digest:
                return UpsertOutcome.UNCHANGED
            order_pk = int(existing["id"])
            connection.execute(
                update(schema.orders)
                .where(schema.orders.c.id == order_pk)
                .values(**self._order_values(order, digest))
            )
            # Replace every child row of the order.
            for table in (
                schema.order_items,
                schema.order_charges,
                schema.order_refunds,
            ):
                connection.execute(delete(table).where(table.c.order_pk == order_pk))
            _insert_children(connection, order_pk, order)
            _reconcile_match_state(connection, order_pk, order_targets(order))
            return UpsertOutcome.UPDATED

    def _order_values(self, order: Order, digest: str) -> dict[str, object]:
        """Return the ``orders`` row values of an order.

        Args:
            order: The order.
            digest: Its content hash.

        Returns:
            The column values, including ``imported_at`` from the clock.
        """
        return {
            "retailer": order.retailer,
            "order_id": order.order_id,
            "order_date": order.order_date,
            "subtotal": order.subtotal,
            "tax": order.tax,
            "shipping": order.shipping,
            "fees": order.fees,
            "discounts": order.discounts,
            "total": order.total,
            "charges_complete": order.charges_complete,
            "unverified_checks": ",".join(order.unverified_checks),
            "content_hash": digest,
            "imported_at": self._clock(),
        }

    def list_orders(self) -> tuple[Order, ...]:
        """Return every stored order sorted by (order date, retailer, order id).

        Returns:
            The orders.
        """
        with self._database.transaction() as connection:
            return _read_orders(connection, None)

    def get_order(self, retailer: str, order_id: str) -> Order | None:
        """Return one stored order, or ``None`` when it is not stored.

        Args:
            retailer: The retailer.
            order_id: The order identifier.

        Returns:
            The order or ``None``.
        """
        with self._database.transaction() as connection:
            found = _read_orders(connection, (retailer, order_id))
        return found[0] if found else None


def _insert_children(connection: Connection, order_pk: int, order: Order) -> None:
    """Insert the item, charge, and refund rows of an order.

    Args:
        connection: The open connection.
        order_pk: The order's primary key.
        order: The order.
    """
    # Each child table receives one row per tuple entry, keyed by position.
    for position, item in enumerate(order.items):
        connection.execute(
            insert(schema.order_items).values(
                order_pk=order_pk,
                position=position,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
                item_tax=item.item_tax,
                returned=item.returned,
            )
        )
    # Charges are stored in tuple order, so position reproduces the sequence.
    for position, charge in enumerate(order.charges):
        connection.execute(
            insert(schema.order_charges).values(
                order_pk=order_pk,
                position=position,
                amount=charge.amount,
                charge_date=charge.charge_date,
            )
        )
    # Refunds are stored in tuple order with the item position they reference.
    for position, refund in enumerate(order.refunds):
        connection.execute(
            insert(schema.order_refunds).values(
                order_pk=order_pk,
                position=position,
                item_position=refund.item_position,
                amount=refund.amount,
                refund_date=refund.refund_date,
            )
        )


def _reconcile_match_state(
    connection: Connection, order_pk: int, targets: Sequence[MatchTarget]
) -> None:
    """Drop match state of an updated order that no longer applies.

    ``auto`` matches and reviews are always deleted (the next run recomputes
    them). A ``manual`` match is kept only when its target still exists with the
    same signed amount, and a rejection only when its target still exists.

    Args:
        connection: The open connection.
        order_pk: The order's primary key.
        targets: The targets of the updated order.
    """
    by_key: dict[tuple[str, int], MatchTarget] = {
        (t.ref.kind, t.ref.position): t for t in targets
    }
    matches = schema.order_matches
    connection.execute(
        delete(matches).where(
            and_(matches.c.order_pk == order_pk, matches.c.status == "auto")
        )
    )
    reviews = schema.order_match_reviews
    connection.execute(delete(reviews).where(reviews.c.order_pk == order_pk))
    manual_rows = (
        connection.execute(
            select(
                matches.c.id,
                matches.c.target_kind,
                matches.c.target_position,
                matches.c.transaction_amount,
            ).where(matches.c.order_pk == order_pk)
        )
        .mappings()
        .all()
    )
    # A manual pair survives only when its target is unchanged in kind,
    # position, and signed amount.
    for row in manual_rows:
        target = by_key.get((str(row["target_kind"]), int(row["target_position"])))
        if target is None or charge_sign_amount(target) != row["transaction_amount"]:
            connection.execute(delete(matches).where(matches.c.id == row["id"]))
    rejections = schema.order_match_rejections
    rejection_rows = (
        connection.execute(
            select(
                rejections.c.id, rejections.c.target_kind, rejections.c.target_position
            ).where(rejections.c.order_pk == order_pk)
        )
        .mappings()
        .all()
    )
    # A rejection is kept while its target exists, whatever its amount.
    for row in rejection_rows:
        if (str(row["target_kind"]), int(row["target_position"])) not in by_key:
            connection.execute(delete(rejections).where(rejections.c.id == row["id"]))


def _read_orders(
    connection: Connection, identity: tuple[str, str] | None
) -> tuple[Order, ...]:
    """Read orders with their children, optionally one (retailer, order id).

    Args:
        connection: The open connection.
        identity: The (retailer, order id) to read, or ``None`` for all.

    Returns:
        The orders sorted by (order date, retailer, order id).
    """
    table = schema.orders
    statement = select(table).order_by(
        table.c.order_date, table.c.retailer, table.c.order_id
    )
    if identity is not None:
        statement = statement.where(
            table.c.retailer == identity[0], table.c.order_id == identity[1]
        )
    rows = connection.execute(statement).mappings().all()
    pks = [int(row["id"]) for row in rows]
    items = _children(connection, schema.order_items, pks)
    charges = _children(connection, schema.order_charges, pks)
    refunds = _children(connection, schema.order_refunds, pks)
    # Rebuild each order through the model constructor so invariants hold.
    return tuple(
        _order_from_rows(
            row, items.get(pk, []), charges.get(pk, []), refunds.get(pk, [])
        )
        for pk, row in zip(pks, rows, strict=True)
    )


def _children(
    connection: Connection, table: Table, pks: Sequence[int]
) -> dict[int, list[RowMapping]]:
    """Return the rows of a child table grouped by order and sorted by position.

    Args:
        connection: The open connection.
        table: The child table.
        pks: The order primary keys to read.

    Returns:
        A mapping from order primary key to its rows in position order.
    """
    grouped: dict[int, list[RowMapping]] = {}
    if not pks:
        return grouped
    rows = (
        connection.execute(
            select(table)
            .where(table.c.order_pk.in_(pks))
            .order_by(table.c.order_pk, table.c.position)
        )
        .mappings()
        .all()
    )
    # Group the rows by their order.
    for row in rows:
        grouped.setdefault(int(row["order_pk"]), []).append(row)
    return grouped


def _order_from_rows(
    row: RowMapping,
    items: Sequence[RowMapping],
    charges: Sequence[RowMapping],
    refunds: Sequence[RowMapping],
) -> Order:
    """Build an ``Order`` from its stored rows.

    Row values are untyped SQLAlchemy results; the model constructors enforce
    the Decimal type of every amount, so a column of the wrong type raises.

    Args:
        row: The ``orders`` row.
        items: Its item rows in position order.
        charges: Its charge rows in position order.
        refunds: Its refund rows in position order.

    Returns:
        The order.
    """
    return Order(
        retailer=str(row["retailer"]),
        order_id=str(row["order_id"]),
        order_date=row["order_date"],
        # Child rows were read in position order, matching their tuple index.
        items=tuple(
            OrderItem(
                description=str(item["description"]),
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                line_total=item["line_total"],
                item_tax=item["item_tax"],
                returned=bool(item["returned"]),
            )
            for item in items
        ),
        charges=tuple(
            OrderCharge(
                amount=charge["amount"],
                charge_date=charge["charge_date"],
            )
            for charge in charges
        ),
        refunds=tuple(
            OrderRefund(
                item_position=refund["item_position"],
                amount=refund["amount"],
                refund_date=refund["refund_date"],
            )
            for refund in refunds
        ),
        subtotal=row["subtotal"],
        tax=row["tax"],
        shipping=row["shipping"],
        fees=row["fees"],
        discounts=row["discounts"],
        total=row["total"],
        charges_complete=bool(row["charges_complete"]),
    )
