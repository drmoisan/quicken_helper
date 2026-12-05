"""SQLAlchemy Core tables of the orders persistence (live schema).

The repositories use these tables. The migrations in
``quicken_helper.orders.migrations`` hold their own frozen copy of the DDL and
never import this module. Money columns use ``ExactDecimal`` at scale 2; item
quantities use scale 4 because they may be fractional.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
)

from quicken_helper.storage.types import ExactDecimal

__all__ = [
    "MONEY_PRECISION",
    "ORDERS_METADATA",
    "order_charges",
    "order_items",
    "order_match_rejections",
    "order_match_reviews",
    "order_matches",
    "order_refunds",
    "orders",
]

MONEY_PRECISION = 18

ORDERS_METADATA = MetaData()


def _money() -> ExactDecimal:
    """Return the money column type (scale 2)."""
    return ExactDecimal(MONEY_PRECISION, 2)


def _order_pk() -> Column[int]:
    """Return the ``order_pk`` foreign-key column of a child table."""
    return Column(
        "order_pk", Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )


orders = Table(
    "orders",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("retailer", String, nullable=False),
    Column("order_id", String, nullable=False),
    Column("order_date", Date, nullable=False),
    Column("subtotal", _money(), nullable=True),
    Column("tax", _money(), nullable=True),
    Column("shipping", _money(), nullable=True),
    Column("fees", _money(), nullable=True),
    Column("discounts", _money(), nullable=True),
    Column("total", _money(), nullable=True),
    Column("charges_complete", Boolean, nullable=False),
    Column("unverified_checks", String, nullable=False),
    Column("content_hash", String, nullable=False),
    Column("imported_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("retailer", "order_id", name="uq_orders_retailer_order_id"),
)

order_items = Table(
    "order_items",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    _order_pk(),
    Column("position", Integer, nullable=False),
    Column("description", String, nullable=False),
    Column("quantity", ExactDecimal(MONEY_PRECISION, 4), nullable=False),
    Column("unit_price", _money(), nullable=True),
    Column("line_total", _money(), nullable=True),
    Column("item_tax", _money(), nullable=True),
    Column("returned", Boolean, nullable=False),
    UniqueConstraint("order_pk", "position", name="uq_order_items_position"),
)

order_charges = Table(
    "order_charges",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    _order_pk(),
    Column("position", Integer, nullable=False),
    Column("amount", _money(), nullable=False),
    Column("charge_date", Date, nullable=True),
    UniqueConstraint("order_pk", "position", name="uq_order_charges_position"),
)

order_refunds = Table(
    "order_refunds",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    _order_pk(),
    Column("position", Integer, nullable=False),
    Column("item_position", Integer, nullable=False),
    Column("amount", _money(), nullable=False),
    Column("refund_date", Date, nullable=True),
    UniqueConstraint("order_pk", "position", name="uq_order_refunds_position"),
)

order_matches = Table(
    "order_matches",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    _order_pk(),
    Column("target_kind", String, nullable=False),
    Column("target_position", Integer, nullable=False),
    Column("transaction_key", String, nullable=False),
    Column("account", String, nullable=False),
    Column("transaction_date", Date, nullable=True),
    Column("transaction_amount", _money(), nullable=False),
    Column("status", String, nullable=False),
    UniqueConstraint("transaction_key", name="uq_order_matches_transaction_key"),
    UniqueConstraint(
        "order_pk", "target_kind", "target_position", name="uq_order_matches_target"
    ),
)

order_match_reviews = Table(
    "order_match_reviews",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    _order_pk(),
    Column("target_kind", String, nullable=False),
    Column("target_position", Integer, nullable=False),
    Column("reason", String, nullable=False),
    Column("candidate_keys", String, nullable=False),
    UniqueConstraint(
        "order_pk",
        "target_kind",
        "target_position",
        name="uq_order_match_reviews_target",
    ),
)

order_match_rejections = Table(
    "order_match_rejections",
    ORDERS_METADATA,
    Column("id", Integer, primary_key=True, autoincrement=True),
    _order_pk(),
    Column("target_kind", String, nullable=False),
    Column("target_position", Integer, nullable=False),
    Column("transaction_key", String, nullable=False),
    UniqueConstraint(
        "order_pk",
        "target_kind",
        "target_position",
        "transaction_key",
        name="uq_order_match_rejections_pair",
    ),
)
