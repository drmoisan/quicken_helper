"""Migrations of the orders package (frozen DDL).

``register(registry)`` registers package ``quicken_helper.orders``, which depends
on the core storage package, and its version 1 migration. The migration builds
its own ``MetaData`` and tables and never imports the live ``schema.py``, so a
later change of the live tables does not change what version 1 created.

Production registration: ``quicken_helper.storage.catalog.MIGRATION_PROVIDERS``
lists this module's ``register``. This module imports only the storage
migration primitives and the money type, never the catalog.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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

from quicken_helper.storage.migrations import (
    CORE_PACKAGE,
    Migration,
    MigrationRegistry,
)
from quicken_helper.storage.types import ExactDecimal

if TYPE_CHECKING:
    from sqlalchemy import Connection

__all__ = ["ORDERS_PACKAGE", "register"]

ORDERS_PACKAGE = "quicken_helper.orders"


def _money() -> ExactDecimal:
    """Return the version 1 money column type (precision 18, scale 2)."""
    return ExactDecimal(18, 2)


def _order_pk() -> Column[int]:
    """Return the version 1 ``order_pk`` foreign-key column."""
    return Column(
        "order_pk", Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )


def _create_orders_v1(connection: Connection) -> None:
    """Create the seven orders tables of version 1.

    Args:
        connection: The migration's connection.
    """
    metadata = MetaData()
    Table(
        "orders",
        metadata,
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
    Table(
        "order_items",
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        _order_pk(),
        Column("position", Integer, nullable=False),
        Column("description", String, nullable=False),
        Column("quantity", ExactDecimal(18, 4), nullable=False),
        Column("unit_price", _money(), nullable=True),
        Column("line_total", _money(), nullable=True),
        Column("item_tax", _money(), nullable=True),
        Column("returned", Boolean, nullable=False),
        UniqueConstraint("order_pk", "position", name="uq_order_items_position"),
    )
    Table(
        "order_charges",
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        _order_pk(),
        Column("position", Integer, nullable=False),
        Column("amount", _money(), nullable=False),
        Column("charge_date", Date, nullable=True),
        UniqueConstraint("order_pk", "position", name="uq_order_charges_position"),
    )
    Table(
        "order_refunds",
        metadata,
        Column("id", Integer, primary_key=True, autoincrement=True),
        _order_pk(),
        Column("position", Integer, nullable=False),
        Column("item_position", Integer, nullable=False),
        Column("amount", _money(), nullable=False),
        Column("refund_date", Date, nullable=True),
        UniqueConstraint("order_pk", "position", name="uq_order_refunds_position"),
    )
    Table(
        "order_matches",
        metadata,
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
            "order_pk",
            "target_kind",
            "target_position",
            name="uq_order_matches_target",
        ),
    )
    Table(
        "order_match_reviews",
        metadata,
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
    Table(
        "order_match_rejections",
        metadata,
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
    metadata.create_all(connection)


def register(registry: MigrationRegistry) -> None:
    """Register the orders package (after the core package) and its migrations.

    Args:
        registry: The registry to populate.
    """
    registry.register_package(ORDERS_PACKAGE, depends_on=(CORE_PACKAGE,))
    registry.register(
        Migration(ORDERS_PACKAGE, 1, "create orders tables", _create_orders_v1)
    )
