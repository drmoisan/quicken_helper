"""``ReviewService``: builds, stores, and edits the splits of matched transactions.

The service joins the upstream sources (stored orders and matches, the
categorization results and corrections, the category list, and the
record-correction function), the pure builder, and the review repository:

- ``build_transaction`` adapts one match, builds its splits, and saves them;
  an unchanged input fingerprint writes nothing (SB22). The caller passes the
  split mode and, for a first build, the date and payee of the loaded QIF
  transaction; a rebuild reuses the stored date and payee, so no QIF is needed.
- ``approve`` and ``approve_unflagged`` apply the SB21 approval rules.
- ``set_category`` records a manual correction through the categorizer and
  rebuilds (SB23); ``set_tag`` sets or clears the tag override of the items
  behind one split and rebuilds (SB19, SB20). A tag edit creates no learned
  rule.
- ``list_rows`` and ``row`` return the stored builds with their item details.

The value types ``ReviewSources``, ``ReviewInputs``, ``ReviewItemView``, and
``ReviewRow`` live in ``quicken_helper.splits.review_records`` and are
re-exported here.

Flag reasons are logged at INFO with the transaction key only; no payee,
description, or amount reaches a log line.
"""

from __future__ import annotations

import logging
import unicodedata
from typing import TYPE_CHECKING, Literal

from quicken_helper.splits.builder import build_splits
from quicken_helper.splits.errors import ReviewStateError, ReviewValidationError
from quicken_helper.splits.fingerprint import compute_input_fingerprint
from quicken_helper.splits.flags import SplitMode
from quicken_helper.splits.repository import BuildWrite, SplitReviewRepository
from quicken_helper.splits.review_records import (
    ReviewInputs,
    ReviewItemView,
    ReviewRow,
    ReviewSources,
)
from quicken_helper.splits.upstream import (
    TransactionDetails,
    build_input_for_match,
    item_categories,
)

if TYPE_CHECKING:
    from quicken_helper.orders.match_repository import MatchRow
    from quicken_helper.orders.model import Order
    from quicken_helper.splits.model import BuildInput
    from quicken_helper.splits.review_records import SplitBuildRecord

__all__ = [
    "BuildOutcome",
    "ReviewInputs",
    "ReviewItemView",
    "ReviewRow",
    "ReviewService",
    "ReviewSources",
]

_LOGGER = logging.getLogger(__name__)
_FORBIDDEN_TAG_CHARACTERS = frozenset("/:")

type BuildOutcome = Literal["built", "unchanged", "flagged"]


def _validated_tag(tag: str) -> str:
    """Strip a tag and reject the characters SB20 forbids.

    Args:
        tag: The requested tag.

    Returns:
        The stripped tag; empty when the override is to be cleared.

    Raises:
        ReviewValidationError: When the tag holds ``/``, ``:``, or a control
            character (reason ``invalid_tag``).
    """
    stripped = tag.strip()
    # A slash or colon would collide with the QIF category and class
    # separators; a control character would break the QIF line format.
    if any(
        character in _FORBIDDEN_TAG_CHARACTERS
        or unicodedata.category(character) == "Cc"
        for character in stripped
    ):
        raise ReviewValidationError(
            "A tag must not contain '/', ':', or a control character.",
            reason="invalid_tag",
        )
    return stripped


class ReviewService:
    """Builds, stores, approves, and edits the splits of matched transactions.

    Usage: construct per request over a ``SplitReviewRepository`` and the
    ``ReviewSources``; the sidecar handlers call one method per request. Each
    method reads the sources it needs once; ``load_inputs`` lets a caller share
    one read across the builds of a task.

    Side effects: writes the review tables through the repository and, for a
    category edit, records a manual correction through the categorizer.
    """

    def __init__(
        self, repository: SplitReviewRepository, sources: ReviewSources
    ) -> None:
        """Create the service.

        Args:
            repository: The split review store.
            sources: The upstream reads and the correction call.
        """
        self._repository = repository
        self._sources = sources

    def load_inputs(self) -> ReviewInputs:
        """Read the orders, matches, results, and corrections once.

        Returns:
            The indexed inputs of every build.
        """
        # Index the orders by identity and the matches by transaction key.
        orders = {
            (order.retailer, order.order_id): order for order in self._sources.orders()
        }
        matches = {row.transaction_key: row for row in self._sources.matches()}
        categories = item_categories(
            self._sources.results(), self._sources.corrections()
        )
        return ReviewInputs(orders=orders, matches=matches, categories=categories)

    def _match_and_order(
        self, transaction_key: str, inputs: ReviewInputs
    ) -> tuple[MatchRow, Order]:
        """Return the stored match of a transaction and its order.

        Args:
            transaction_key: The transaction key.
            inputs: The indexed inputs.

        Returns:
            The match and the matched order.

        Raises:
            ReviewStateError: When the transaction or its order is not stored.
        """
        match = inputs.matches.get(transaction_key)
        if match is None:
            raise ReviewStateError("The transaction is not matched to an order.")
        order = inputs.orders.get((match.target.retailer, match.target.order_id))
        if order is None:
            raise ReviewStateError("The matched order is not stored.")
        return match, order

    def _build_input(
        self,
        transaction_key: str,
        *,
        mode: SplitMode,
        details: TransactionDetails,
        inputs: ReviewInputs,
    ) -> BuildInput:
        """Adapt the stored match of one transaction to a builder input.

        Args:
            transaction_key: The transaction key.
            mode: The split mode.
            details: The transaction date and payee.
            inputs: The indexed inputs.

        Returns:
            The builder input with the order's stored tag overrides.

        Raises:
            ReviewStateError: When the match, its order, or its target is not
                stored.
        """
        match, order = self._match_and_order(transaction_key, inputs)
        overrides = self._repository.tag_overrides(order.retailer, order.order_id)
        try:
            return build_input_for_match(
                match,
                order,
                inputs.categories,
                details=details,
                mode=mode,
                tag_overrides=overrides,
            )
        except ValueError as error:
            raise ReviewStateError(
                "The matched target is not part of the order."
            ) from error

    def _stored(self, transaction_key: str) -> SplitBuildRecord:
        """Return the stored build of a transaction.

        Args:
            transaction_key: The transaction key.

        Returns:
            The stored build.

        Raises:
            ReviewStateError: When no build is stored for the key.
        """
        record = self._repository.get(transaction_key)
        if record is None:
            raise ReviewStateError("No split build is stored for the transaction.")
        return record

    def build_transaction(
        self,
        transaction_key: str,
        *,
        mode: SplitMode,
        details: TransactionDetails | None = None,
        inputs: ReviewInputs | None = None,
    ) -> BuildOutcome:
        """Build and store the splits of one matched transaction.

        Args:
            transaction_key: The transaction key.
            mode: The split mode chosen by the caller.
            details: The date and payee of the loaded QIF transaction, or
                ``None`` to reuse the values of the stored build.
            inputs: A shared read of the sources, or ``None`` to read them now.

        Returns:
            ``unchanged`` when the input fingerprint is unchanged, otherwise
            ``flagged`` or ``built`` by whether the build carries a flag.

        Raises:
            ReviewStateError: When the match is unknown, or no details are given
                and no build is stored.
        """
        shared = inputs if inputs is not None else self.load_inputs()
        # A rebuild reuses the stored date and payee, so it needs no QIF file.
        if details is None:
            stored = self._stored(transaction_key)
            details = TransactionDetails(
                date=stored.transaction_date, payee=stored.payee
            )
        build_input = self._build_input(
            transaction_key, mode=mode, details=details, inputs=shared
        )
        result = build_splits(build_input)
        written = self._repository.save_build(
            BuildWrite(
                transaction_key=transaction_key,
                retailer=build_input.order.retailer,
                order_id=build_input.order.order_id,
                transaction_amount=build_input.transaction.amount,
                transaction_date=details.date,
                payee=details.payee,
                split_mode=mode,
                input_fingerprint=compute_input_fingerprint(build_input),
                result=result,
            )
        )
        if not written:
            return "unchanged"
        # Only the key and the reason codes are logged (no personal data).
        if result.flags:
            codes = ",".join(flag.value for flag in result.flags)
            _LOGGER.info("Split build %s flagged: %s", transaction_key, codes)
            return "flagged"
        return "built"

    def approve(self, transaction_key: str) -> ReviewRow:
        """Approve one build per the SB21 table.

        Args:
            transaction_key: The transaction key.

        Returns:
            The row after approval; an approved row is returned unchanged.

        Raises:
            ReviewStateError: When no build is stored or the build is flagged
                without splits.
        """
        record = self._stored(transaction_key)
        # A flagged build without splits is never given splits by approval.
        if record.review_state == "flagged" and not record.has_splits:
            raise ReviewStateError(
                "A flagged transaction without splits cannot be approved."
            )
        self._repository.approve(transaction_key)
        return self.row(transaction_key)

    def approve_unflagged(self) -> int:
        """Approve every pending build; flagged and approved builds stay.

        Returns:
            The number of approved builds.
        """
        return self._repository.approve_unflagged()

    def set_category(
        self, transaction_key: str, item_key: str, category: str, *, mode: SplitMode
    ) -> ReviewRow:
        """Record a manual category for one item and rebuild (SB23).

        Args:
            transaction_key: The transaction key.
            item_key: The item reference of the edited item.
            category: The new category name.
            mode: The split mode of the rebuild.

        Returns:
            The rebuilt row, ``pending`` or ``flagged`` when its inputs changed.

        Raises:
            ReviewValidationError: For an empty or unknown category or a refund
                item.
            ReviewStateError: For an unknown transaction or item key.
        """
        if not category.strip():
            raise ReviewValidationError(
                "A category is required.", reason="empty_category"
            )
        record = self._stored(transaction_key)
        inputs = self.load_inputs()
        build_input = self._build_input(
            transaction_key,
            mode=mode,
            details=TransactionDetails(
                date=record.transaction_date, payee=record.payee
            ),
            inputs=inputs,
        )
        refund_keys = build_input.refund_item_keys or ()
        # A refund item inherits the category of its purchase and is never
        # corrected directly; any other item must be a purchase item of this
        # transaction (a refund transaction has no other item in scope).
        if item_key in refund_keys:
            raise ReviewValidationError(
                "A refund item cannot be corrected.", reason="refund_item"
            )
        if refund_keys or item_key not in {
            entry.item_key for entry in build_input.order.items
        }:
            raise ReviewStateError("The item is not part of the transaction.")
        if category not in self._sources.category_names():
            raise ReviewValidationError(
                "The category is not defined.", reason="unknown_category"
            )
        description = build_input.order.item(item_key).description
        self._sources.record_correction(
            item_key, description, build_input.order.retailer, category
        )
        self.build_transaction(transaction_key, mode=mode)
        return self.row(transaction_key)

    def set_tag(
        self, transaction_key: str, position: int, tag: str, *, mode: SplitMode
    ) -> ReviewRow:
        """Set or clear the tag of the items behind one split and rebuild (SB19).

        The override applies to every item behind the split: the whole
        (category, tag) group in ``per_category_tag`` mode, the one item in
        ``per_item`` mode. No learned rule is created.

        Args:
            transaction_key: The transaction key.
            position: The split position.
            tag: The new tag; an empty or whitespace-only tag clears it.
            mode: The split mode of the rebuild.

        Returns:
            The rebuilt row.

        Raises:
            ReviewValidationError: For a tag with a forbidden character.
            ReviewStateError: For an unknown transaction key or position.
        """
        cleaned = _validated_tag(tag)
        record = self._stored(transaction_key)
        split = next(
            (entry for entry in record.splits if entry.position == position), None
        )
        if split is None:
            raise ReviewStateError("The split position is not part of the transaction.")
        self._repository.set_tag_override(
            record.retailer, record.order_id, split.item_keys, cleaned
        )
        self.build_transaction(transaction_key, mode=mode)
        return self.row(transaction_key)

    def row(
        self, transaction_key: str, inputs: ReviewInputs | None = None
    ) -> ReviewRow:
        """Return the stored build of one transaction with its items.

        Args:
            transaction_key: The transaction key.
            inputs: A shared read of the sources, or ``None`` to read them now.

        Returns:
            The review row.

        Raises:
            ReviewStateError: When no build is stored for the key.
        """
        record = self._stored(transaction_key)
        return self._row(record, inputs if inputs is not None else self.load_inputs())

    def list_rows(self) -> tuple[ReviewRow, ...]:
        """Return every stored build with its items in the SB24 order.

        Returns:
            The review rows.
        """
        inputs = self.load_inputs()
        # The repository orders the builds; each gets its item details.
        return tuple(
            self._row(record, inputs) for record in self._repository.list_rows()
        )

    def _row(self, record: SplitBuildRecord, inputs: ReviewInputs) -> ReviewRow:
        """Join a stored build with the items of its current build input.

        Args:
            record: The stored build.
            inputs: The indexed inputs.

        Returns:
            The row; its items are empty when the match or order is gone.
        """
        details = TransactionDetails(date=record.transaction_date, payee=record.payee)
        try:
            build_input = self._build_input(
                record.transaction_key,
                mode=SplitMode(record.split_mode),
                details=details,
                inputs=inputs,
            )
        except ReviewStateError:
            return ReviewRow(record=record, items=())
        # The allocation of each item behind a stored split.
        amounts = {
            allocation.item_key: allocation.amount
            for split in record.splits
            for allocation in split.items
        }
        refund_keys = build_input.refund_item_keys
        # List the items in scope: the returned items of a refund, else all.
        items = tuple(
            ReviewItemView(
                item_key=entry.item_key,
                description=entry.description,
                category=build_input.categories[entry.item_key].category,
                amount=amounts.get(entry.item_key),
                flags=tuple(
                    sorted(
                        flag.value
                        for flag in build_input.categories[entry.item_key].flags
                    )
                ),
            )
            for entry in build_input.order.sorted_items()
            if refund_keys is None or entry.item_key in refund_keys
        )
        return ReviewRow(record=record, items=items)
