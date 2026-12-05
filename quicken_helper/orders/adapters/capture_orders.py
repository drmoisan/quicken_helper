"""Mapping of captured retailer payloads to orders (spec rules P1 to P4, P7, P8).

The Target and Walmart adapters differ only in their key names and capture
rules, which each retailer holds in its own ``keys.py``. This module holds the
retailer-neutral steps shared by both:

- ``Capture``: one response body accepted by a capture rule, ``{kind, rule, body}``.
- ``CaptureRule``: how a rule's body is decoded and where its orders are.
- ``OrderKeys``: the key names of one retailer's order object.
- ``parse_order``: reads one order object through the strict readers and
  builds it with ``build_order_or_report`` per the P8 amount mapping.
- ``CaptureOrderAdapter``: an ``OrderSourceAdapter`` that parses every capture
  at construction and exposes the orders that were reported, not built.

Every capture is parsed before any order is returned (P4), so one
``UnknownShapeError`` or ``UnknownRuleError`` fails the whole construction.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from quicken_helper.orders.adapters.not_imported import (
    NotImportedOrder,
    StatedAmounts,
    build_order_or_report,
)
from quicken_helper.orders.adapters.strict_readers import (
    ROOT_PATH,
    UnknownShapeError,
    as_mapping,
    decode_json,
    extract_embedded_json,
    index_path,
    optional_date,
    optional_decimal,
    optional_list,
    require_date,
    require_decimal,
    require_enum,
    require_list,
    require_mapping,
    require_str,
)
from quicken_helper.orders.model import Order, OrderCharge, OrderItem
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
    check_cancelled,
)

__all__ = [
    "KIND_HTML",
    "KIND_JSON",
    "Capture",
    "CaptureOrderAdapter",
    "CaptureRule",
    "OrderKeys",
    "UnknownRuleError",
    "parse_captures",
    "parse_order",
]

KIND_JSON = "json"
KIND_HTML = "html"


@dataclass(frozen=True, kw_only=True)
class Capture:
    """One response body accepted by a capture rule of the main process.

    Attributes:
        kind: ``json`` or ``html``.
        rule: The capture rule identifier of the retailer profile.
        body: The response body text.
    """

    kind: str
    rule: str
    body: str


class UnknownRuleError(ValueError):
    """Raised when a capture names a rule that the retailer does not define.

    Attributes:
        rule: The capture rule identifier as submitted (set by the main process
            from its own profile, so it holds no retailer content).
    """

    def __init__(self, rule: str) -> None:
        """Create the error.

        Args:
            rule: The unknown capture rule identifier.
        """
        super().__init__(f"unknown capture rule {rule!r}")
        self.rule = rule


@dataclass(frozen=True, kw_only=True)
class CaptureRule:
    """How one capture rule's body is decoded and where its orders are.

    Attributes:
        kind: The body kind the rule accepts (``json`` or ``html``).
        container_key: Key of the decoded object that holds the orders.
        many: ``True`` when the key holds an array of orders, ``False`` when it
            holds one order object.
        marker: For an ``html`` rule, the fixed text that opens the embedded
            JSON block; ``None`` for a ``json`` rule.
    """

    kind: str
    container_key: str
    many: bool
    marker: str | None = None


@dataclass(frozen=True, kw_only=True)
class OrderKeys:
    """Key names of one retailer's order object (P8).

    Attributes:
        order_id: Order identifier (required string).
        order_date: Order date (required date).
        status: Order status (required enumerated string).
        statuses: Accepted status values.
        items: Item array (required).
        item_description: Item text (required string).
        item_quantity: Item quantity (required decimal).
        item_unit_price: Item unit price (optional decimal).
        item_line_total: Item line total (optional decimal).
        item_tax: Item tax (optional decimal).
        summary: Amount summary object (required).
        subtotal: Stated subtotal (optional decimal).
        tax: Stated tax (optional decimal).
        shipping: Stated shipping or delivery charge (optional decimal).
        fee_keys: Fee-type amounts summed into ``fees`` (service fee, bag fee,
            bottle deposit, tip).
        discount_keys: Discount and promotion amounts summed into ``discounts``.
        total: Stated total (optional decimal).
        payments: Payment array (optional).
        payment_amount: Payment amount (required decimal).
        payment_date: Payment date (optional date).
    """

    order_id: str
    order_date: str
    status: str
    statuses: frozenset[str]
    items: str
    item_description: str
    item_quantity: str
    item_unit_price: str
    item_line_total: str
    item_tax: str
    summary: str
    subtotal: str
    tax: str
    shipping: str
    fee_keys: tuple[str, ...]
    discount_keys: tuple[str, ...]
    total: str
    payments: str
    payment_amount: str
    payment_date: str


def _sum_present(
    container: Mapping[str, object],
    keys: tuple[str, ...],
    path: str,
    *,
    absolute: bool,
) -> Decimal | None:
    """Return the sum of every present amount among ``keys``, or ``None``.

    Args:
        container: The summary object.
        keys: The amount keys to sum.
        path: Path of the summary object.
        absolute: Whether each amount is added as its absolute value.

    Returns:
        Decimal | None: The sum; ``None`` when every key is absent or null.

    Raises:
        UnknownShapeError: When a present amount is not a finite decimal.
    """
    total: Decimal | None = None
    # Add each present amount; an absent key contributes nothing and is not 0.
    for key in keys:
        amount = optional_decimal(container, key, path)
        if amount is None:
            continue
        addend = abs(amount) if absolute else amount
        total = addend if total is None else total + addend
    return total


def _parse_items(
    order: Mapping[str, object], path: str, keys: OrderKeys
) -> tuple[OrderItem, ...]:
    """Read the item lines of an order.

    Args:
        order: The order object.
        path: Path of the order object.
        keys: The retailer's key names.

    Returns:
        tuple[OrderItem, ...]: One item per payload item line.

    Raises:
        UnknownShapeError: For a missing or mistyped item value.
    """
    items_path = f"{path}.{keys.items}"
    items: list[OrderItem] = []
    # Read every item element in payload order through the strict readers.
    for index, element in enumerate(require_list(order, keys.items, path)):
        item_path = index_path(items_path, index)
        item = as_mapping(element, item_path)
        items.append(
            OrderItem(
                description=require_str(item, keys.item_description, item_path),
                quantity=require_decimal(item, keys.item_quantity, item_path),
                unit_price=optional_decimal(item, keys.item_unit_price, item_path),
                line_total=optional_decimal(item, keys.item_line_total, item_path),
                item_tax=optional_decimal(item, keys.item_tax, item_path),
            )
        )
    return tuple(items)


def _parse_charges(
    order: Mapping[str, object], path: str, keys: OrderKeys
) -> tuple[tuple[OrderCharge, ...], bool]:
    """Read the payments of an order.

    Args:
        order: The order object.
        path: Path of the order object.
        keys: The retailer's key names.

    Returns:
        tuple[tuple[OrderCharge, ...], bool]: The charges and whether they are
        complete (``True`` when the payload lists payments).

    Raises:
        UnknownShapeError: For a mistyped payment value.
    """
    payments = optional_list(order, keys.payments, path)
    # A payload without a payment list states no charge, so none is complete.
    if payments is None:
        return (), False
    payments_path = f"{path}.{keys.payments}"
    charges: list[OrderCharge] = []
    # Read every payment element in payload order.
    for index, element in enumerate(payments):
        payment_path = index_path(payments_path, index)
        payment = as_mapping(element, payment_path)
        charges.append(
            OrderCharge(
                amount=require_decimal(payment, keys.payment_amount, payment_path),
                charge_date=optional_date(payment, keys.payment_date, payment_path),
            )
        )
    return tuple(charges), True


def parse_order(
    value: object, path: str, *, retailer: str, keys: OrderKeys
) -> Order | NotImportedOrder:
    """Read one order object and build it, or report it (P2, P3, P7, P8).

    Args:
        value: The decoded order object.
        path: Its key path.
        retailer: The retailer identifier of the order.
        keys: The retailer's key names.

    Returns:
        Order | NotImportedOrder: The built order, or an entry naming the failed
        construction check with the six stated amounts.

    Raises:
        UnknownShapeError: For a missing required key or a mistyped value.
    """
    order = as_mapping(value, path)
    order_id = require_str(order, keys.order_id, path)
    order_date = require_date(order, keys.order_date, path)
    require_enum(order, keys.status, path, keys.statuses)
    items = _parse_items(order, path, keys)
    summary_path = f"{path}.{keys.summary}"
    summary = require_mapping(order, keys.summary, path)
    # The six P8 amounts, as stated; the stated values are also the report.
    stated = StatedAmounts(
        subtotal=optional_decimal(summary, keys.subtotal, summary_path),
        tax=optional_decimal(summary, keys.tax, summary_path),
        shipping=optional_decimal(summary, keys.shipping, summary_path),
        fees=_sum_present(summary, keys.fee_keys, summary_path, absolute=False),
        discounts=_sum_present(
            summary, keys.discount_keys, summary_path, absolute=True
        ),
        total=optional_decimal(summary, keys.total, summary_path),
    )
    charges, charges_complete = _parse_charges(order, path, keys)
    return build_order_or_report(
        retailer=retailer,
        order_id=order_id,
        order_date=order_date,
        items=items,
        charges=charges,
        subtotal=stated.subtotal,
        tax=stated.tax,
        shipping=stated.shipping,
        fees=stated.fees,
        discounts=stated.discounts,
        total=stated.total,
        charges_complete=charges_complete,
        stated=stated,
    )


def _decode_capture(capture: Capture, rule: CaptureRule) -> object:
    """Decode a capture body as its rule requires (P1).

    Args:
        capture: The capture.
        rule: The rule the capture names.

    Returns:
        object: The decoded payload.

    Raises:
        UnknownShapeError: When the capture kind differs from the rule's kind,
            or the body cannot be decoded.
    """
    if capture.kind != rule.kind:
        raise UnknownShapeError(ROOT_PATH, f"{rule.kind} capture", capture.kind)
    # An html rule reads its single embedded block; a json rule is the body.
    if rule.marker is not None:
        return extract_embedded_json(capture.body, rule.marker)
    return decode_json(capture.body)


def parse_captures(
    captures: Sequence[Capture],
    *,
    retailer: str,
    rules: Mapping[str, CaptureRule],
    keys: OrderKeys,
) -> tuple[tuple[Order, ...], tuple[NotImportedOrder, ...]]:
    """Parse every capture of a submission into built and reported orders.

    Args:
        captures: The captures in submission order.
        retailer: The retailer identifier.
        rules: The retailer's capture rules by identifier.
        keys: The retailer's key names.

    Returns:
        tuple[tuple[Order, ...], tuple[NotImportedOrder, ...]]: The built
        orders and the not-imported entries, each in capture order.

    Raises:
        UnknownRuleError: When a capture names a rule outside ``rules``.
        UnknownShapeError: When any capture has an unknown shape.
    """
    orders: list[Order] = []
    reported: list[NotImportedOrder] = []
    # Parse every capture first (P4); any error propagates before a return.
    for capture in captures:
        rule = rules.get(capture.rule)
        if rule is None:
            raise UnknownRuleError(capture.rule)
        root = as_mapping(_decode_capture(capture, rule), ROOT_PATH)
        container_path = f"{ROOT_PATH}.{rule.container_key}"
        values: list[tuple[object, str]]
        # A list rule holds many order objects; a detail rule holds one.
        if rule.many:
            elements = require_list(root, rule.container_key, ROOT_PATH)
            # Pair every order element with its own indexed path.
            values = [
                (element, index_path(container_path, index))
                for index, element in enumerate(elements)
            ]
        else:
            values = [
                (require_mapping(root, rule.container_key, ROOT_PATH), container_path)
            ]
        # Build each order of the capture and sort it into built or reported.
        for value, path in values:
            built = parse_order(value, path, retailer=retailer, keys=keys)
            if isinstance(built, Order):
                orders.append(built)
            else:
                reported.append(built)
    return tuple(orders), tuple(reported)


class CaptureOrderAdapter:
    """An ``OrderSourceAdapter`` over the captures of one retailer submission.

    Usage: a retailer adapter subclasses it and passes its retailer identifier,
    capture rules, and key names. Construction parses every capture (P4), so
    an unknown rule or shape raises before any order can be read. ``read``
    returns the built orders; ``not_imported`` holds the orders that failed a
    construction check (D14). The adapter performs no I/O.

    Attributes:
        not_imported: The reported orders, in capture order.
    """

    def __init__(
        self,
        captures: Sequence[Capture],
        *,
        retailer: str,
        rules: Mapping[str, CaptureRule],
        keys: OrderKeys,
    ) -> None:
        """Parse every capture.

        Args:
            captures: The captures of the submission.
            retailer: The retailer identifier.
            rules: The retailer's capture rules by identifier.
            keys: The retailer's key names.

        Raises:
            UnknownRuleError: When a capture names an unknown rule.
            UnknownShapeError: When any capture has an unknown shape.
        """
        self._retailer = retailer
        self._orders, self.not_imported = parse_captures(
            captures, retailer=retailer, rules=rules, keys=keys
        )

    @property
    def retailer(self) -> str:
        """Return the retailer identifier of every order of this adapter."""
        return self._retailer

    def read(
        self,
        *,
        progress: ProgressReporter = NULL_PROGRESS,
        cancellation: CancellationToken | None = None,
    ) -> Sequence[Order]:
        """Return the built orders in capture order.

        Args:
            progress: Reporter of the read (unused; parsing ran at construction).
            cancellation: Token checked before the orders are returned.

        Returns:
            Sequence[Order]: The built orders.
        """
        del progress
        check_cancelled(cancellation)
        return self._orders
