"""Synthetic builders and fakes for the categorization tests.

This is a plain helper module, not a ``conftest.py``; it defines no fixture.
Every value is synthetic. No helper creates a file, a thread, a network
connection, or a child process.

- ``txn``: a QIF bank transaction with an amount, a category, and splits.
- ``candidate`` and ``refund_candidate``: items of a matched transaction.
- ``eligible``: an ``EligibleItem`` obtained through ``classify_item``.
- ``definition``, ``profile``, ``group``: a category definition, a family
  profile, and a request group of one order.
- ``RecordingSender``: a fake SDK callable that records its keyword arguments.
- ``entry``, ``llm_response``, ``answer_all``: model response builders.
- ``FakeCategorizerLlm``: a scripted model client that records its calls.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import date
from decimal import Decimal

from quicken_helper.categories.model import (
    BIRTHDAY_CATEGORY,
    CHRISTMAS_CATEGORY,
    Category,
    CategoryDefinition,
    CategoryGroup,
)
from quicken_helper.categories.profile import (
    SCHEMA_VERSION,
    ChildProfile,
    FamilyProfile,
    Gender,
)
from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    classify_item,
)
from quicken_helper.categorization.llm_client import LlmFailure, LlmResponse
from quicken_helper.categorization.request_builder import (
    ClassificationRequest,
    RequestGroup,
)
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.data_model.q_wrapper import QAccount, QSplit, QTransaction

MERCHANT = "Example Retailer"
ORDER_REF = "example-retailer:SYN-ORDER-0001"
HOME = "Home: Supplies"
TOYS = "Kids: Toys"
PURCHASE_DATE = date(2025, 3, 4)


def txn(
    amount: str = "-25.00",
    *,
    category: str = "",
    split_categories: tuple[str, ...] = (),
) -> ITransaction:
    """Return a QIF transaction of account ``Checking``.

    Args:
        amount: Signed amount as decimal text.
        category: The transaction category.
        split_categories: One split line per category, each of amount -1.

    Returns:
        ITransaction: The transaction.
    """
    transaction = QTransaction(
        account=QAccount(name="Checking", type="Bank"),
        amount=Decimal(amount),
        payee="Synthetic Store",
        category=category,
    )
    # One split line per given category.
    for split_category in split_categories:
        transaction.splits.append(QSplit(category=split_category, amount=Decimal(-1)))
    return transaction


def candidate(
    position: int = 0, description: str = "Synthetic widget"
) -> CandidateItem:
    """Return an ordinary item of the synthetic order.

    Args:
        position: The item position in the order.
        description: The item description.

    Returns:
        CandidateItem: The item.
    """
    return CandidateItem(f"{ORDER_REF}:item:{position}", description, MERCHANT)


def refund_candidate(position: int = 0, item_position: int = 0) -> CandidateItem:
    """Return a refund linked to the item at ``item_position``.

    Args:
        position: The refund position in the order.
        item_position: The position of the returned item.

    Returns:
        CandidateItem: The refund item.
    """
    return CandidateItem(
        f"{ORDER_REF}:refund:{position}",
        "Synthetic widget",
        MERCHANT,
        returned_item_ref=f"{ORDER_REF}:item:{item_position}",
    )


def eligible(position: int = 0, description: str = "Synthetic widget") -> EligibleItem:
    """Return an eligible item produced by the exclusion function.

    Args:
        position: The item position in the order.
        description: The item description.

    Returns:
        EligibleItem: The item of an outflow without a transfer or income category.
    """
    result = classify_item(candidate(position, description), txn(), frozenset())
    assert isinstance(result, EligibleItem)
    return result


def definition(*extra_names: str) -> CategoryDefinition:
    """Return a synthetic definition with the two date-rule targets.

    Args:
        extra_names: Further category names appended to the ``Extra`` group.

    Returns:
        CategoryDefinition: ``Home: Supplies``, ``Kids: Toys``, the birthday
        and Christmas categories, and the extra names, in that order.
    """
    groups = [
        CategoryGroup("Home", (Category(HOME, "Household goods", "Use for supplies"),)),
        CategoryGroup("Kids", (Category(TOYS, "Toys and games", "Use for toys"),)),
        CategoryGroup(
            "Celebrations",
            (
                Category(BIRTHDAY_CATEGORY, "Birthday purchases", "Use near birthdays"),
                Category(CHRISTMAS_CATEGORY, "Christmas purchases", "Use in December"),
            ),
        ),
    ]
    if extra_names:
        # One synthetic category per extra name.
        extras = tuple(Category(name, "Extra", "Extra rule") for name in extra_names)
        groups.append(CategoryGroup("Extra", extras))
    return CategoryDefinition(tuple(groups))


def profile(*children: ChildProfile) -> FamilyProfile:
    """Return a synthetic family profile.

    Args:
        children: The children; by default ``child-1`` (female, born
            2018-06-15) and ``child-2`` (male, born 2021-01-10).

    Returns:
        FamilyProfile: The profile with no celebration dates.
    """
    default = (
        ChildProfile("child-1", Gender.FEMALE, date(2018, 6, 15)),
        ChildProfile("child-2", Gender.MALE, date(2021, 1, 10)),
    )
    return FamilyProfile(SCHEMA_VERSION, children or default, ())


def group(
    *items: EligibleItem,
    merchant: str = MERCHANT,
    purchase_date: date = PURCHASE_DATE,
) -> RequestGroup:
    """Return a request group of one synthetic order.

    Args:
        items: The eligible items; one default item when none is given.
        merchant: The retailer name.
        purchase_date: The order date.

    Returns:
        RequestGroup: The group.
    """
    return RequestGroup(merchant, purchase_date, items or (eligible(),))


class RecordingSender:
    """A fake SDK callable that records the keyword arguments of each call.

    Attributes:
        calls: The keyword arguments of every call, in call order.
    """

    def __init__(self) -> None:
        """Create a sender with no recorded call."""
        self.calls: list[dict[str, object]] = []

    def __call__(self, **kwargs: object) -> str:
        """Record one call and return a fixed marker.

        Args:
            kwargs: The keyword arguments of the request.

        Returns:
            str: The text ``sent``.
        """
        self.calls.append(kwargs)
        return "sent"


def entry(
    item_id: str,
    *,
    category: str = TOYS,
    confidence: float = 0.9,
    targeted_child: str = "none",
    event_hosting_candidate: bool = False,
    explanation: str = "Synthetic explanation",
) -> dict[str, object]:
    """Return one valid response entry for ``item_id``.

    Args:
        item_id: The request-local item ID.
        category: The category name.
        confidence: The confidence (not money, so a float literal is used).
        targeted_child: A child label or ``none``.
        event_hosting_candidate: The event-hosting attribute.
        explanation: The explanation text.

    Returns:
        dict[str, object]: The entry with the six members of the schema.
    """
    return {
        "item_id": item_id,
        "category": category,
        "confidence": confidence,
        "targeted_child": targeted_child,
        "event_hosting_candidate": event_hosting_candidate,
        "explanation": explanation,
    }


def llm_response(
    *entries: Mapping[str, object],
    text: str | None = None,
    stop_reason: str = "end_turn",
    usage: TokenUsage | None = None,
    request_id: str = "req-synthetic-0001",
) -> LlmResponse:
    """Return a model response holding ``entries``.

    Args:
        entries: The response entries of the ``items`` array.
        text: The raw response text; replaces ``entries`` when given.
        stop_reason: The stop reason.
        usage: The token counts; 10 input and 5 output tokens by default.
        request_id: The synthetic provider request ID.

    Returns:
        LlmResponse: The response.
    """
    body = json.dumps({"items": list(entries)}) if text is None else text
    counts = TokenUsage(input_tokens=10, output_tokens=5) if usage is None else usage
    return LlmResponse(body, stop_reason, counts, request_id)


Answer = LlmResponse | LlmFailure
Script = Answer | Callable[[ClassificationRequest], Answer]


def answer_all(
    usage: TokenUsage | None = None, **fields: object
) -> Callable[[ClassificationRequest], LlmResponse]:
    """Return a scripted step that answers every item of a request.

    Args:
        usage: The token counts of the response.
        fields: Members that replace the defaults of ``entry`` for every item.

    Returns:
        Callable: A step for ``FakeCategorizerLlm``.
    """

    def step(request: ClassificationRequest) -> LlmResponse:
        """Answer each item of ``request`` with the configured members."""
        # One entry per requested item, each with the same members.
        entries = [{**entry(item_id), **fields} for item_id in request.item_ids]
        return llm_response(*entries, usage=usage)

    return step


class FakeCategorizerLlm:
    """A scripted ``CategorizerLlm`` that records its calls per instance.

    Each call consumes the next script step: a response or a failure is
    returned as it is, and a callable step is called with the request. A call
    after the script is exhausted fails the test.

    Attributes:
        calls: The requests received, in call order.
    """

    def __init__(self, *script: Script) -> None:
        """Create a fake with the given script.

        Args:
            script: The steps, one per expected call.
        """
        self.calls: list[ClassificationRequest] = []
        self._script = list(script)

    def send(self, request: ClassificationRequest) -> Answer:
        """Record ``request`` and return the next scripted answer.

        Args:
            request: The request to answer.

        Returns:
            LlmResponse | LlmFailure: The scripted answer.

        Raises:
            AssertionError: When no script step is left.
        """
        self.calls.append(request)
        if len(self.calls) > len(self._script):
            raise AssertionError("the fake CategorizerLlm received an unscripted call")
        step = self._script[len(self.calls) - 1]
        if isinstance(step, LlmResponse | LlmFailure):
            return step
        return step(request)

    def sent_descriptions(self) -> list[str]:
        """Return the description of every item of every recorded call."""
        # Flatten the items of all calls in call order.
        return [item.item.description for call in self.calls for item in call.items]
