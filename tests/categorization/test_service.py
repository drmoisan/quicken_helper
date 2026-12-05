"""Tests for ``quicken_helper.categorization.service``: requests and statuses."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import cast

import pytest
from categorization_storage_support import VERSION_ONE, memory_database
from fakes import (
    HOME,
    MERCHANT,
    PURCHASE_DATE,
    TOYS,
    FakeCategorizerLlm,
    Script,
    answer_all,
    candidate,
    llm_response,
)
from pipeline_support import cached_decision, context_hash, pipeline_item
from service_support import (
    SENTINEL_KEY,
    descriptions_per_call,
    make_rig,
    run_inputs,
    widgets,
)

from quicken_helper.categorization.llm_client import LlmFailure, LlmFailureStatus
from quicken_helper.categorization.pipeline import DecisionSource
from quicken_helper.categorization.response_parser import FlagReason
from quicken_helper.categorization.service import CategorizationService, RunStatus
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.credentials.store import InMemoryCredentialStore

SENTINEL_DESCRIPTION = "SENTINEL-DESCRIPTION-0001"
TRUNCATED = llm_response(text='{"items": [', stop_reason="max_tokens")


def sized(items_per_request: int) -> CategorizationSettings:
    """Return settings with the given chunk size."""
    return CategorizationSettings(items_per_request=items_per_request)


def test_five_items_at_size_two_make_three_ordered_calls() -> None:
    """Five eligible items at chunk size 2 are sent in three calls in item order."""
    # Arrange
    rig = make_rig(answer_all(), answer_all(), answer_all(), settings=sized(2))

    # Act
    result = rig.service.run(run_inputs(widgets(5)))

    # Assert
    assert descriptions_per_call(rig.llm) == [
        ["Widget 0", "Widget 1"],
        ["Widget 2", "Widget 3"],
        ["Widget 4"],
    ]
    assert result.status == RunStatus.COMPLETED
    assert result.decided["llm"] == 5
    assert result.flagged == 0


def test_client_is_built_once_from_the_key_and_the_settings() -> None:
    """The factory receives the stored key and the settings with retries and timeout."""
    # Arrange
    settings = CategorizationSettings(
        items_per_request=1, max_retries=4, request_timeout_seconds=30
    )
    rig = make_rig(answer_all(), answer_all(), settings=settings)

    # Act
    rig.service.run(run_inputs(widgets(2)))

    # Assert
    assert len(rig.llm.calls) == 2
    assert rig.factory_calls == [(SENTINEL_KEY, settings)]
    assert rig.factory_calls[0][1].max_retries == 4
    assert rig.factory_calls[0][1].request_timeout_seconds == 30


def test_construction_and_a_run_without_requests_build_no_client() -> None:
    """Construction opens nothing; a run without pending items builds no client."""
    # Arrange
    rig = make_rig()
    before = (list(rig.database_calls), list(rig.factory_calls))

    # Act
    result = rig.service.run(run_inputs([]))

    # Assert
    assert before == ([], [])
    assert rig.database_calls == [1]
    assert rig.factory_calls == []
    assert result.status == RunStatus.COMPLETED
    assert result.items_total == 0


def test_production_defaults_give_a_utc_time_and_a_hex_identifier() -> None:
    """Without injected sources the clock is UTC-aware and identifiers are 32 hex digits."""
    # Arrange
    service = CategorizationService(
        database=memory_database,
        credentials=InMemoryCredentialStore,
        settings=CategorizationSettings,
        llm_factory=lambda key, settings: FakeCategorizerLlm(),
    )
    sources = vars(service)

    # Act
    now = cast("Callable[[], datetime]", sources["_clock"])()
    first = cast("Callable[[], str]", sources["_id_factory"])()
    second = cast("Callable[[], str]", sources["_id_factory"])()

    # Assert
    assert now.utcoffset() == timedelta(0)
    assert len(first) == 32
    assert int(first, 16) >= 0
    assert first != second


@pytest.mark.parametrize("failure", list(LlmFailureStatus))
def test_failure_stops_requests_and_keeps_earlier_results(
    failure: LlmFailureStatus,
) -> None:
    """Each D4 status ends the requests; earlier results stay; the rest are flagged."""
    # Arrange
    rig = make_rig(
        answer_all(category=TOYS),
        LlmFailure(failure, "req-synthetic-0002"),
        settings=sized(2),
    )

    # Act
    result = rig.service.run(run_inputs(widgets(5)))

    # Assert
    assert result.status == RunStatus(failure.value)
    assert len(rig.llm.calls) == 2
    assert [item.source for item in result.resolutions] == [
        DecisionSource.LLM,
        DecisionSource.LLM,
        None,
        None,
        None,
    ]
    assert [item.flag_reason for item in result.resolutions[2:]] == [
        FlagReason.RUN_STOPPED
    ] * 3
    stored = rig.repository.item_results(VERSION_ONE)
    assert [row.category for row in stored] == [TOYS, TOYS, None, None, None]
    assert rig.repository.cost_summary(1).runs[0].status == failure.value


def test_max_tokens_splits_the_chunk_and_flags_a_half_cut_off_again() -> None:
    """A cut-off chunk is sent as two halves once; a half cut off again is flagged."""
    # Arrange
    rig = make_rig(TRUNCATED, answer_all(category=HOME), TRUNCATED, settings=sized(4))

    # Act
    result = rig.service.run(run_inputs(widgets(4)))

    # Assert
    assert descriptions_per_call(rig.llm) == [
        ["Widget 0", "Widget 1", "Widget 2", "Widget 3"],
        ["Widget 0", "Widget 1"],
        ["Widget 2", "Widget 3"],
    ]
    assert result.status == RunStatus.COMPLETED
    assert [item.category for item in result.resolutions] == [HOME, HOME, None, None]
    assert [item.flag_reason for item in result.resolutions] == [
        None,
        None,
        FlagReason.OUTPUT_TRUNCATED,
        FlagReason.OUTPUT_TRUNCATED,
    ]
    assert rig.repository.cost_summary(1).runs[0].request_count == 3


def test_max_tokens_split_of_an_odd_chunk_sends_the_larger_half_first() -> None:
    """Three items are split into two items and one item."""
    # Arrange
    rig = make_rig(TRUNCATED, answer_all(), answer_all(), settings=sized(3))

    # Act
    result = rig.service.run(run_inputs(widgets(3)))

    # Assert
    assert descriptions_per_call(rig.llm)[1:] == [
        ["Widget 0", "Widget 1"],
        ["Widget 2"],
    ]
    assert result.decided["llm"] == 3
    assert result.flagged == 0


def test_max_tokens_on_a_single_item_is_flagged_without_another_call() -> None:
    """A cut-off chunk of one item cannot be split and is flagged at once."""
    # Arrange
    rig = make_rig(TRUNCATED)

    # Act
    result = rig.service.run(run_inputs(widgets(1)))

    # Assert
    assert len(rig.llm.calls) == 1
    assert result.resolutions[0].flag_reason == FlagReason.OUTPUT_TRUNCATED
    assert result.resolutions[0].category is None


def test_failure_in_the_first_half_of_a_split_sends_no_second_half() -> None:
    """A stopping status inside a split ends the requests of the run."""
    # Arrange
    rig = make_rig(
        TRUNCATED, LlmFailure(LlmFailureStatus.SERVICE_UNAVAILABLE), settings=sized(4)
    )

    # Act
    result = rig.service.run(run_inputs(widgets(4)))

    # Assert
    assert len(rig.llm.calls) == 2
    assert result.status == RunStatus.SERVICE_UNAVAILABLE
    assert [item.flag_reason for item in result.resolutions] == [
        FlagReason.RUN_STOPPED
    ] * 4


@pytest.mark.parametrize("unavailable", [False, True], ids=["no-key", "no-vault"])
def test_missing_key_applies_deterministic_steps_and_sends_nothing(
    unavailable: bool,
) -> None:
    """Without a key the status is ``api_key_missing`` and no client is built."""
    # Arrange
    rig = make_rig(key=None)
    items = [
        pipeline_item(candidate(0, "Manual widget")),
        pipeline_item(candidate(1, "Rule widget")),
        pipeline_item(candidate(2, "Cache widget")),
        pipeline_item(candidate(3, "Model widget")),
    ]
    rig.repository.record_correction(
        items[0].candidate.item_ref, "Manual widget", MERCHANT, HOME
    )
    rig.repository.record_correction(
        "synthetic:other:item:0", "Rule widget", MERCHANT, HOME
    )
    rig.repository.put_cached(
        "Cache widget",
        MERCHANT,
        VERSION_ONE,
        cached_decision(TOYS, context_hash(PURCHASE_DATE)),
    )
    rig.credentials.unavailable = unavailable

    # Act
    result = rig.service.run(run_inputs(items))

    # Assert
    assert result.status == RunStatus.API_KEY_MISSING
    assert rig.factory_calls == []
    assert rig.llm.calls == []
    assert [(item.category, item.source) for item in result.resolutions[:3]] == [
        (HOME, DecisionSource.MANUAL),
        (HOME, DecisionSource.RULE),
        (TOYS, DecisionSource.CACHE),
    ]
    assert result.resolutions[3].category is None
    assert result.resolutions[3].flag_reason == FlagReason.RUN_STOPPED


def test_empty_key_is_treated_as_missing() -> None:
    """An empty stored key sends nothing."""
    # Arrange
    rig = make_rig(key="")

    # Act
    result = rig.service.run(run_inputs(widgets(1)))

    # Assert
    assert result.status == RunStatus.API_KEY_MISSING
    assert rig.factory_calls == []


def test_cancellation_between_requests_keeps_the_results_so_far() -> None:
    """Cancellation seen before the second request ends the run as ``cancelled``."""
    # Arrange
    rig = make_rig(answer_all(category=TOYS), settings=sized(2))

    def is_cancelled() -> bool:
        """Report cancellation once the first request was sent."""
        return len(rig.llm.calls) >= 1

    # Act
    result = rig.service.run(run_inputs(widgets(5)), is_cancelled=is_cancelled)

    # Assert
    assert result.status == RunStatus.CANCELLED
    assert len(rig.llm.calls) == 1
    assert [item.category for item in result.resolutions] == [
        TOYS,
        TOYS,
        None,
        None,
        None,
    ]
    assert [item.flag_reason for item in result.resolutions[2:]] == [
        FlagReason.RUN_STOPPED
    ] * 3
    assert rig.repository.cost_summary(1).runs[0].status == "cancelled"


def test_progress_reports_answered_items_after_each_chunk() -> None:
    """Progress starts at zero and reports the answered items after each chunk."""
    # Arrange
    rig = make_rig(answer_all(), answer_all(), settings=sized(2))
    reports: list[tuple[int, int]] = []

    def progress(done: int, total: int) -> None:
        """Record one progress report."""
        reports.append((done, total))

    # Act
    rig.service.run(run_inputs(widgets(3)), progress=progress)

    # Assert
    assert reports == [(0, 3), (2, 3), (3, 3)]


@pytest.mark.parametrize(
    ("script", "key", "status"),
    [
        ((answer_all(),), SENTINEL_KEY, RunStatus.COMPLETED),
        ((), None, RunStatus.API_KEY_MISSING),
    ],
    ids=["completed", "api-key-missing"],
)
def test_finish_without_a_provider_failure_is_logged_at_info(
    caplog: pytest.LogCaptureFixture,
    script: tuple[Script, ...],
    key: str | None,
    status: RunStatus,
) -> None:
    """A run that no provider failure stopped logs its finish as a routine summary."""
    # Arrange
    rig = make_rig(*script, key=key)

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.categorization"):
        result = rig.service.run(run_inputs(widgets(1)))

    # Assert
    assert result.status == status
    assert [record.levelno for record in caplog.records] == [
        logging.INFO,
        logging.INFO,
    ]


def test_run_logs_hold_neither_request_content_nor_the_key(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The run logs its start, finish, and status without content or the key."""
    # Arrange
    rig = make_rig(
        answer_all(category=TOYS, explanation="SENTINEL-EXPLANATION-0001"),
        LlmFailure(LlmFailureStatus.REQUEST_REJECTED, "req-synthetic-0002"),
        settings=sized(1),
    )
    items = [
        pipeline_item(candidate(0, SENTINEL_DESCRIPTION)),
        pipeline_item(candidate(1, "Second widget")),
    ]

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.categorization"):
        result = rig.service.run(run_inputs(items))

    # Assert
    messages = [record.getMessage() for record in caplog.records]
    text = "\n".join(messages)
    assert len(messages) == 2
    assert f"run {result.run_id} started with 2 items" in messages[0]
    assert "status request_rejected" in messages[1]
    # The start is routine; a finish after a provider failure is a warning.
    assert [record.levelno for record in caplog.records] == [
        logging.INFO,
        logging.WARNING,
    ]
    # None of the sentinels, the merchant, or a child label may be logged.
    for forbidden in (
        SENTINEL_KEY,
        SENTINEL_DESCRIPTION,
        "SENTINEL-EXPLANATION-0001",
        "Second widget",
        MERCHANT,
        "child-1",
    ):
        assert forbidden not in text
