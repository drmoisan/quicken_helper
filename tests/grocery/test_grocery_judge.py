"""Tests for ``quicken_helper.grocery.judge``.

The judge runs over a recording fake model client, the in-memory credential
store, and the real categorization repository on an in-memory database built
from the upstream registry builder. Every value is synthetic; no request
leaves the process and no file is created.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import cast

import pytest

from quicken_helper.categorization.costing import TokenUsage, compute_cost
from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    classify_item,
)
from quicken_helper.categorization.llm_client import LlmFailure, LlmFailureStatus
from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.categorization.settings import CategorizationSettings, PriceEntry
from quicken_helper.credentials.store import CLAUDE_API_KEY, InMemoryCredentialStore
from quicken_helper.grocery.item_source import GroceryEligibility
from quicken_helper.grocery.judge import (
    ClaudeGroceryJudge,
    build_grocery_response_schema,
    parse_judgment_reply,
)
from quicken_helper.grocery.model import GroceryClass, JudgmentRequest, JudgmentResult
from tests.categorization.categorization_storage_support import make_repository
from tests.categorization.fakes import (
    FakeCategorizerLlm,
    Script,
    definition,
    llm_response,
    txn,
)
from tests.grocery.grocery_item_source_support import (
    make_item,
    make_order,
    make_storage,
)

MODEL = "synthetic-model-1"
API_KEY = "synthetic-api-key"
DESCRIPTION = "Synthetic sparkling cider"
MERCHANT = "example-grocer"
PURCHASE_DATE = date(2026, 1, 19)
USAGE = TokenUsage(input_tokens=120, output_tokens=30)
SETTINGS = CategorizationSettings(
    model=MODEL,
    price_table={
        MODEL: PriceEntry(
            Decimal("3"), Decimal("4"), Decimal("6"), Decimal("0.30"), Decimal("15")
        )
    },
)
LOW_CONFIDENCE = JudgmentResult(
    classification=GroceryClass.NECESSARY, low_confidence=True
)


def reply(
    classification: str = "discretionary",
    *,
    generic_name: str = "cider",
    low_confidence: bool = False,
    item_id: str = "i1",
) -> str:
    """Return the JSON reply text with one entry holding the four members."""
    return json.dumps(
        {
            "items": [
                {
                    "item_id": item_id,
                    "classification": classification,
                    "generic_name": generic_name,
                    "low_confidence": low_confidence,
                }
            ]
        }
    )


def eligibility(
    description: str = DESCRIPTION, merchant: str = MERCHANT
) -> GroceryEligibility:
    """Return the handle of an outflow item, built by the upstream exclusion."""
    item = classify_item(
        CandidateItem("example-grocer:SYN-ORDER-0042:item:0", description, merchant),
        txn(),
        frozenset(),
    )
    assert isinstance(item, EligibleItem)
    return GroceryEligibility(item=item, purchase_date=PURCHASE_DATE)


@dataclass
class Harness:
    """A judge with its recording collaborators.

    Attributes:
        judge: The judge under test.
        llm: The scripted model client, which records the requests it gets.
        repository: The real categorization repository.
        factory_calls: The API key of every model-client factory call.
        accessor_calls: The name of every accessor call, in call order.
    """

    judge: ClaudeGroceryJudge
    llm: FakeCategorizerLlm
    repository: CategorizationRepository
    factory_calls: list[str] = field(default_factory=list[str])
    accessor_calls: list[str] = field(default_factory=list[str])


def make_harness(
    *script: Script,
    store: InMemoryCredentialStore | None = None,
    repository: CategorizationRepository | None = None,
) -> Harness:
    """Return a judge over a scripted model client.

    Args:
        script: The answers of the fake model client, one per expected call.
        store: The credential store; one holding the synthetic key by default.
        repository: The categorization repository; a new one by default.

    Returns:
        Harness: The judge and its collaborators.
    """
    if store is None:
        store = InMemoryCredentialStore()
        store.set(CLAUDE_API_KEY, API_KEY)
    credentials = store
    target = repository if repository is not None else make_repository()[0]
    llm = FakeCategorizerLlm(*script)
    factory_calls: list[str] = []
    accessor_calls: list[str] = []

    def factory(api_key: str, settings: CategorizationSettings) -> FakeCategorizerLlm:
        """Record the key and return the scripted client."""
        assert settings is SETTINGS
        factory_calls.append(api_key)
        return llm

    def read_credentials() -> InMemoryCredentialStore:
        """Record the call and return the credential store."""
        accessor_calls.append("credentials")
        return credentials

    def read_settings() -> CategorizationSettings:
        """Record the call and return the synthetic settings."""
        accessor_calls.append("settings")
        return SETTINGS

    def read_repository() -> CategorizationRepository:
        """Record the call and return the repository."""
        accessor_calls.append("repository")
        return target

    judge = ClaudeGroceryJudge(
        credentials=read_credentials,
        settings=read_settings,
        repository=read_repository,
        definition=definition,
        llm_factory=factory,
    )
    return Harness(judge, llm, target, factory_calls, accessor_calls)


def request() -> JudgmentRequest:
    """Return the judgment request of the synthetic item."""
    return JudgmentRequest(description=DESCRIPTION, merchant=MERCHANT)


def test_judge_payload_carries_only_description_and_merchant() -> None:
    """The user message holds one group with the merchant and one description."""
    # Arrange
    storage = make_storage()
    storage.add_order(
        make_order(
            "SYN-ORDER-0042",
            make_item(DESCRIPTION, quantity="7", unit_price="5.83", line_total="40.81"),
            order_date=PURCHASE_DATE,
        )
    )
    storage.match("SYN-ORDER-0042", "key-1")
    storage.categorize("SYN-ORDER-0042", 0)
    item = storage.source().grocery_items(None, None, {"key-1": txn()})[0]
    harness = make_harness(
        llm_response(text=reply(), usage=USAGE), repository=storage.categorization
    )

    # Act
    harness.judge.judge(
        JudgmentRequest(description=item.description, merchant=item.merchant),
        item.eligibility,
    )

    # Assert
    assert len(harness.llm.calls) == 1
    messages = cast("list[dict[str, object]]", harness.llm.calls[0].kwargs["messages"])
    content = messages[0]["content"]
    assert isinstance(content, str)
    payload = cast("dict[str, object]", json.loads(content))
    assert set(payload) == {"groups"}
    groups = cast("list[dict[str, object]]", payload["groups"])
    assert len(groups) == 1
    assert set(groups[0]) == {"merchant", "children", "items"}
    assert groups[0]["children"] == []
    assert groups[0]["merchant"] == MERCHANT
    items = cast("list[dict[str, object]]", groups[0]["items"])
    assert len(items) == 1
    assert set(items[0]) == {"item_id", "description"}
    assert items[0]["description"] == DESCRIPTION
    # No identifier, date, price, or quantity of the source order is sent.
    for absent in ("0042", "2026", "5.83", "40.81", "7", "key-1"):
        assert absent not in content


def test_request_uses_grocery_instructions_and_schema() -> None:
    """The request carries the grocery response schema and the settings model."""
    # Arrange
    harness = make_harness(llm_response(text=reply(), usage=USAGE))

    # Act
    harness.judge.judge(request(), eligibility())

    # Assert
    kwargs = harness.llm.calls[0].kwargs
    assert kwargs["model"] == MODEL
    output_config = cast("dict[str, object]", kwargs["output_config"])
    response_format = cast("dict[str, object]", output_config["format"])
    assert response_format["schema"] == build_grocery_response_schema((), ())
    assert harness.factory_calls == [API_KEY]


def test_response_schema_is_closed_with_two_classes() -> None:
    """The response schema requires four members and admits two classes."""
    # Arrange / Act
    schema = build_grocery_response_schema(("Synthetic: Category",), ("child-1",))

    # Assert
    properties = cast("dict[str, object]", schema["properties"])
    entries = cast("dict[str, object]", properties["items"])
    entry = cast("dict[str, object]", entries["items"])
    assert entry["required"] == [
        "item_id",
        "classification",
        "generic_name",
        "low_confidence",
    ]
    assert entry["additionalProperties"] is False
    members = cast("dict[str, dict[str, object]]", entry["properties"])
    assert members["classification"]["enum"] == ["necessary", "discretionary"]


def test_answered_request_records_one_finished_run() -> None:
    """An answered request is one completed run with its usage and cost."""
    # Arrange
    harness = make_harness(llm_response(text=reply(), usage=USAGE))

    # Act
    harness.judge.judge(request(), eligibility())

    # Assert
    summary = harness.repository.cost_summary(10)
    assert len(summary.runs) == 1
    run = summary.runs[0]
    expected_cost = compute_cost(USAGE, SETTINGS.price_table, MODEL, "5m")
    assert expected_cost == Decimal("0.00081")
    assert run.status == "completed"
    assert run.model_id == MODEL
    assert run.request_count == 1
    assert run.usage.input_tokens == 120
    assert run.usage.output_tokens == 30
    assert run.cost == expected_cost
    assert summary.total_cost == expected_cost


@pytest.mark.parametrize(
    ("unavailable", "stored_key"),
    [(False, None), (True, None), (False, "")],
    ids=["absent", "store_unavailable", "empty"],
)
def test_absent_claude_key_sends_nothing(
    unavailable: bool, stored_key: str | None
) -> None:
    """Without a readable, non-empty key nothing is sent and no run is started."""
    # Arrange
    store = InMemoryCredentialStore()
    if stored_key is not None:
        store.set(CLAUDE_API_KEY, stored_key)
    store.unavailable = unavailable
    harness = make_harness(store=store)

    # Act
    result = harness.judge.judge(request(), eligibility())

    # Assert
    assert result == LOW_CONFIDENCE
    assert harness.llm.calls == []
    assert harness.factory_calls == []
    assert harness.repository.cost_summary(10).runs == ()
    assert "repository" not in harness.accessor_calls


def test_llm_failure_yields_low_confidence_without_raising(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A failed request is one run with the failure status and zero usage."""
    # Arrange
    harness = make_harness(LlmFailure(LlmFailureStatus.SERVICE_UNAVAILABLE))

    # Act
    with caplog.at_level(logging.WARNING, logger="quicken_helper.grocery.judge"):
        result = harness.judge.judge(request(), eligibility())

    # Assert
    assert result == LOW_CONFIDENCE
    summary = harness.repository.cost_summary(10)
    assert len(summary.runs) == 1
    run = summary.runs[0]
    assert run.status == "service_unavailable"
    assert run.request_count == 1
    assert run.usage.input_tokens == 0
    assert run.usage.output_tokens == 0
    assert run.cost == Decimal(0)
    assert len(caplog.records) == 1
    message = caplog.records[0].getMessage()
    assert "service_unavailable" in message
    assert DESCRIPTION not in message
    assert API_KEY not in message


@pytest.mark.parametrize(
    "handle",
    [
        None,
        object(),
        eligibility(description="Synthetic other item"),
        eligibility(merchant="other-grocer"),
    ],
    ids=["none", "foreign_object", "description_differs", "merchant_differs"],
)
def test_missing_or_mismatched_eligibility_sends_nothing(handle: object | None) -> None:
    """A missing, foreign, or mismatched handle gives the fallback result."""
    # Arrange
    harness = make_harness()

    # Act
    result = harness.judge.judge(request(), handle)

    # Assert
    assert result == LOW_CONFIDENCE
    assert harness.llm.calls == []
    assert harness.repository.cost_summary(10).runs == ()
    assert harness.accessor_calls == []


@pytest.mark.parametrize(
    ("classification", "generic_name", "low_confidence", "expected"),
    [
        (
            "discretionary",
            "cider",
            False,
            JudgmentResult(
                classification=GroceryClass.DISCRETIONARY, generic_name="cider"
            ),
        ),
        (
            "necessary",
            "  ",
            True,
            JudgmentResult(classification=GroceryClass.NECESSARY, low_confidence=True),
        ),
    ],
)
def test_valid_reply_maps_to_judgment_result(
    classification: str,
    generic_name: str,
    low_confidence: bool,
    expected: JudgmentResult,
) -> None:
    """The classification, generic name, and low-confidence flag are carried."""
    # Arrange
    text = reply(
        classification, generic_name=generic_name, low_confidence=low_confidence
    )
    harness = make_harness(llm_response(text=text, usage=USAGE))

    # Act
    result = harness.judge.judge(request(), eligibility())

    # Assert
    assert result == expected


@pytest.mark.parametrize(
    "text",
    [
        "this is not JSON",
        reply(item_id="i9"),
        reply("luxury"),
    ],
    ids=["not_json", "no_result_for_item", "unknown_classification"],
)
def test_malformed_reply_is_low_confidence_with_review_flag(
    text: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A malformed reply gives the fallback result and still records the run."""
    # Arrange
    harness = make_harness(llm_response(text=text, usage=USAGE))

    # Act
    with caplog.at_level(logging.WARNING, logger="quicken_helper.grocery.judge"):
        result = harness.judge.judge(request(), eligibility())

    # Assert
    assert result == LOW_CONFIDENCE
    assert result.low_confidence is True
    assert len(harness.repository.cost_summary(10).runs) == 1
    assert len(caplog.records) == 1
    assert DESCRIPTION not in caplog.records[0].getMessage()


@pytest.mark.parametrize(
    "text",
    [
        "[]",
        json.dumps({"items": "none"}),
        json.dumps({"items": ["text", {"item_id": "i1", "classification": 3}]}),
    ],
    ids=["not_an_object", "items_not_a_list", "non_string_classification"],
)
def test_parse_judgment_reply_rejects_other_document_shapes(text: str) -> None:
    """A document of another shape gives the fallback result."""
    # Arrange / Act
    result = parse_judgment_reply(text, "i1")

    # Assert
    assert result == LOW_CONFIDENCE


@pytest.mark.parametrize(
    ("member", "expected"),
    [(False, False), (True, True), ("no", True), (None, True)],
)
def test_parse_judgment_reply_reads_only_false_as_confident(
    member: object, expected: bool
) -> None:
    """A ``low_confidence`` member other than ``false`` means low confidence."""
    # Arrange
    text = json.dumps(
        {
            "items": [
                {
                    "item_id": "i1",
                    "classification": "necessary",
                    "generic_name": 5,
                    "low_confidence": member,
                }
            ]
        }
    )

    # Act
    result = parse_judgment_reply(text, "i1")

    # Assert
    assert result.low_confidence is expected
    assert result.generic_name is None
    assert result.classification is GroceryClass.NECESSARY


def test_construction_calls_no_accessor() -> None:
    """The accessors and the factory are called by ``judge`` only."""
    # Arrange / Act
    harness = make_harness()

    # Assert
    assert harness.accessor_calls == []
    assert harness.factory_calls == []
