"""Tests for ``quicken_helper.categorization.repository`` and its migrations."""

from __future__ import annotations

import os
from decimal import Decimal

import pytest
from categorization_storage_support import (
    FIXED_TIME,
    VERSION_ONE,
    VERSION_TWO,
    make_repository,
    tick,
)
from sqlalchemy import create_engine, inspect, text as sql_text

from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.migrations import (
    CATEGORIZATION_PACKAGE,
    TABLE_NAMES,
)
from quicken_helper.categorization.repository import (
    CachedDecision,
    CategorizationRepository,
    CorrectionRecord,
    ItemResult,
)
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database
from quicken_helper.storage.migrations import MigrationRunner, SchemaVersion

URL_ENV = "QUICKEN_HELPER_TEST_POSTGRES_URL"
DESCRIPTION = "Synthetic Widget"
MERCHANT = "Example Store"
HOME = "Household: Home"
TOYS = "Children: Toys"
DECISION = CachedDecision(
    category=TOYS,
    confidence=Decimal("0.875"),
    targeted_child="child-1",
    event_hosting_candidate=True,
    explanation="synthetic explanation",
    context_hash="hash-a",
    model_id="synthetic-model",
)
USAGE = TokenUsage(
    input_tokens=100,
    output_tokens=20,
    cache_creation_input_tokens=30,
    cache_read_input_tokens=40,
    ephemeral_5m_input_tokens=10,
    ephemeral_1h_input_tokens=20,
)


def finished_run(
    repository: CategorizationRepository,
    *,
    cost: Decimal | None,
    usage: TokenUsage = USAGE,
    requests: int = 1,
) -> str:
    """Start and finish one synthetic run.

    Args:
        repository: The repository under test.
        cost: The cost of the run, or ``None`` for an unpriced run.
        usage: The token counts of the run.
        requests: The request count of the run.

    Returns:
        str: The run identifier.
    """
    run_id = repository.start_run("synthetic-model")
    repository.finish_run(
        run_id,
        status="completed",
        usage=usage,
        request_count=requests,
        cost=cost,
        cache_ttl="5m",
    )
    return run_id


def test_registry_builder_creates_the_five_tables() -> None:
    """The upstream registry builder applies version 1 of this package."""
    # Arrange / Act
    _, database = make_repository()
    with database.transaction() as connection:
        names = set(inspect(connection).get_table_names())

    # Assert
    assert SchemaVersion(CATEGORIZATION_PACKAGE, 1) in build_registry().versions()
    assert set(TABLE_NAMES) <= names


def test_cache_round_trip_returns_the_stored_decision() -> None:
    """A stored decision reads back equal, with ``Decimal`` confidence."""
    # Arrange
    repository, _ = make_repository()

    # Act
    repository.put_cached(DESCRIPTION, MERCHANT, VERSION_ONE, DECISION)
    found = repository.get_cached(DESCRIPTION, MERCHANT, VERSION_ONE)

    # Assert
    assert found == DECISION
    assert found is not None
    assert isinstance(found.confidence, Decimal)


def test_cache_miss_for_unknown_key_and_other_version() -> None:
    """An unknown description, merchant, or definition version is a miss."""
    # Arrange
    repository, _ = make_repository()
    repository.put_cached(DESCRIPTION, MERCHANT, VERSION_ONE, DECISION)

    # Act
    other_version = repository.get_cached(DESCRIPTION, MERCHANT, VERSION_TWO)
    other_description = repository.get_cached("Other Item", MERCHANT, VERSION_ONE)
    other_merchant = repository.get_cached(DESCRIPTION, "Other Store", VERSION_ONE)

    # Assert
    assert other_version is None
    assert other_description is None
    assert other_merchant is None


def test_cache_put_replaces_the_entry_and_keeps_a_null_child() -> None:
    """A second put with the same key replaces the entry; no child stays ``None``."""
    # Arrange
    repository, _ = make_repository()
    replacement = CachedDecision(
        category=HOME,
        confidence=Decimal("1"),
        targeted_child=None,
        event_hosting_candidate=False,
        explanation="",
        context_hash="hash-b",
        model_id="synthetic-model",
    )
    repository.put_cached(DESCRIPTION, MERCHANT, VERSION_ONE, DECISION)

    # Act
    repository.put_cached(DESCRIPTION, MERCHANT, VERSION_ONE, replacement)

    # Assert
    assert repository.get_cached(DESCRIPTION, MERCHANT, VERSION_ONE) == replacement


def test_correction_creates_a_rule_with_normalized_keys() -> None:
    """Recording a correction stores it and creates one learned rule."""
    # Arrange
    repository, _ = make_repository()

    # Act
    record = repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)
    rules = repository.list_rules()

    # Assert
    assert record == CorrectionRecord("id-1", "id-2", "item-1", TOYS, FIXED_TIME)
    assert repository.corrections() == {"item-1": TOYS}
    assert len(rules) == 1
    assert rules[0].rule_id == "id-2"
    assert rules[0].description_key == "synthetic widget"
    assert rules[0].merchant_key == "example store"
    assert rules[0].category == TOYS
    assert rules[0].source_correction_id == "id-1"


def test_second_correction_replaces_the_correction_and_the_rule() -> None:
    """A new correction for the same item replaces the earlier one and its rule."""
    # Arrange
    repository, _ = make_repository()
    repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)

    # Act
    second = repository.record_correction("item-1", DESCRIPTION, MERCHANT, HOME)
    rules = repository.list_rules()

    # Assert
    assert repository.corrections() == {"item-1": HOME}
    assert [(rule.rule_id, rule.category) for rule in rules] == [(second.rule_id, HOME)]
    assert rules[0].source_correction_id == second.correction_id


def test_correction_of_another_item_with_the_same_key_replaces_the_rule() -> None:
    """Two items with equal normalized keys share one rule; both corrections stay."""
    # Arrange
    repository, _ = make_repository()
    repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)

    # Act
    repository.record_correction("item-2", "synthetic  WIDGET", " example store", HOME)
    rules = repository.list_rules()

    # Assert
    assert repository.corrections() == {"item-1": TOYS, "item-2": HOME}
    assert [rule.category for rule in rules] == [HOME]


def test_rule_deletion_keeps_the_correction() -> None:
    """Deleting a rule removes only the rule; an unknown rule deletes nothing."""
    # Arrange
    repository, _ = make_repository()
    record = repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)

    # Act
    deleted = repository.delete_rule(record.rule_id)
    deleted_again = repository.delete_rule(record.rule_id)

    # Assert
    assert deleted is True
    assert deleted_again is False
    assert repository.list_rules() == ()
    assert repository.corrections() == {"item-1": TOYS}


def test_run_cost_reads_back_equal_as_decimal() -> None:
    """A finished run reads back its usage, request count, and exact cost."""
    # Arrange
    repository, _ = make_repository()
    cost = Decimal("0.000123456789")

    # Act
    run_id = finished_run(repository, cost=cost, requests=3)
    summary = repository.cost_summary(5)

    # Assert
    run = summary.runs[0]
    assert run.run_id == run_id
    assert isinstance(run.cost, Decimal)
    assert run.cost == cost
    assert run.usage == USAGE
    assert run.request_count == 3
    assert run.status == "completed"
    assert run.model_id == "synthetic-model"


def test_run_without_reported_split_stores_the_ttl_split() -> None:
    """Cache-write tokens without a split are stored under the run's TTL."""
    # Arrange
    repository, _ = make_repository()
    usage = TokenUsage(input_tokens=1, cache_creation_input_tokens=7)
    run_id = repository.start_run("synthetic-model")

    # Act
    repository.finish_run(
        run_id,
        status="completed",
        usage=usage,
        request_count=1,
        cost=None,
        cache_ttl="1h",
    )

    # Assert
    stored = repository.cost_summary(1).runs[0].usage
    assert stored.ephemeral_5m_input_tokens == 0
    assert stored.ephemeral_1h_input_tokens == 7


def test_cost_summary_totals_cover_every_finished_run() -> None:
    """Totals cover every finished run; the list holds the newest ``limit`` runs."""
    # Arrange
    repository, _ = make_repository()
    first = finished_run(repository, cost=Decimal("0.10"))
    second = finished_run(repository, cost=None)
    third = finished_run(repository, cost=Decimal("0.0025"), requests=2)
    repository.start_run("synthetic-model")

    # Act
    summary = repository.cost_summary(2)

    # Assert
    assert [run.run_id for run in summary.runs] == [third, second]
    assert first not in [run.run_id for run in summary.runs]
    assert summary.total_cost == Decimal("0.1025")
    assert summary.unpriced_run_count == 1
    assert summary.total_usage == TokenUsage(
        input_tokens=300,
        output_tokens=60,
        cache_creation_input_tokens=90,
        cache_read_input_tokens=120,
        ephemeral_5m_input_tokens=30,
        ephemeral_1h_input_tokens=60,
    )


def test_cost_summary_of_no_runs_is_zero() -> None:
    """Without a finished run the summary is empty with a zero ``Decimal`` total."""
    # Arrange
    repository, _ = make_repository()

    # Act
    summary = repository.cost_summary(5)

    # Assert
    assert summary.runs == ()
    assert summary.total_cost == Decimal(0)
    assert summary.unpriced_run_count == 0
    assert summary.total_usage.input_tokens == 0


def test_generated_ids_and_timestamps_come_from_injected_sources() -> None:
    """Every identifier and timestamp is the exact value of the injected sources."""
    # Arrange
    repository, _ = make_repository()

    # Act
    record = repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)
    run_id = repository.start_run("synthetic-model")
    repository.finish_run(
        run_id,
        status="completed",
        usage=USAGE,
        request_count=1,
        cost=None,
        cache_ttl="5m",
    )
    rule = repository.list_rules()[0]
    run = repository.cost_summary(1).runs[0]

    # Assert
    assert record.correction_id == "id-1"
    assert record.rule_id == "id-2"
    assert rule.rule_id == "id-2"
    assert run_id == "id-3"
    assert run.run_id == "id-3"
    assert record.recorded_at == tick(0)
    assert rule.created_at == tick(0)
    assert run.started_at == tick(1)
    assert run.finished_at == tick(2)


def test_item_results_round_trip_and_replace_by_item_and_version() -> None:
    """The latest result per item and version is stored; other versions stay."""
    # Arrange
    repository, _ = make_repository()
    decided = ItemResult(
        item_ref="item-1",
        definition_version=VERSION_ONE,
        run_id="run-1",
        transaction_id="txn-1",
        category=TOYS,
        source="llm",
        confidence=Decimal("0.6"),
        flag_reason="low_confidence",
        explanation="synthetic explanation",
    )
    excluded = ItemResult(
        item_ref="item-2",
        definition_version=VERSION_ONE,
        run_id="run-1",
        transaction_id="txn-2",
        excluded_reason="transfer",
    )
    newer = ItemResult(
        item_ref="item-1",
        definition_version=VERSION_ONE,
        run_id="run-2",
        transaction_id="txn-1",
        category=HOME,
        source="manual",
    )
    other_version = ItemResult(
        item_ref="item-1",
        definition_version=VERSION_TWO,
        run_id="run-3",
        transaction_id="txn-1",
        category=TOYS,
        source="rule",
    )

    # Act
    repository.save_item_results([decided, excluded])
    first_read = repository.item_results(VERSION_ONE)
    repository.save_item_results([newer, other_version])

    # Assert
    assert first_read == (decided, excluded)
    assert repository.item_results(VERSION_ONE) == (newer, excluded)
    assert repository.item_results(VERSION_TWO) == (other_version,)
    assert repository.item_results(VERSION_ONE, transaction_id="txn-2") == (excluded,)
    assert repository.item_results(VERSION_ONE, transaction_id="txn-9") == ()


def test_saving_no_item_results_writes_nothing() -> None:
    """An empty result list is accepted and stores no row."""
    # Arrange
    repository, _ = make_repository()

    # Act
    repository.save_item_results([])

    # Assert
    assert repository.item_results(VERSION_ONE) == ()


def test_item_refs_without_result_are_reported_per_version() -> None:
    """The no-stored-result query answers for each definition version separately."""
    # Arrange
    repository, _ = make_repository()
    repository.save_item_results(
        [
            ItemResult("item-1", VERSION_ONE, "run-1", "txn-1", category=TOYS),
            ItemResult("item-2", VERSION_TWO, "run-2", "txn-1", category=HOME),
        ]
    )
    refs = ["item-3", "item-2", "item-1"]

    # Act
    missing_one = repository.item_refs_without_result(refs, VERSION_ONE)
    missing_two = repository.item_refs_without_result(refs, VERSION_TWO)

    # Assert
    assert missing_one == ("item-3", "item-2")
    assert missing_two == ("item-3", "item-1")


def test_default_clock_and_id_factory_produce_values() -> None:
    """Without injected sources the repository uses UTC time and a random id."""
    # Arrange
    _, database = make_repository()
    repository = CategorizationRepository(database)

    # Act
    first = repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)
    second = repository.record_correction("item-2", "Other Item", MERCHANT, HOME)

    # Assert
    assert first.recorded_at.utcoffset() is not None
    assert len({first.correction_id, first.rule_id, second.correction_id}) == 3


@pytest.mark.integration
def test_postgres_round_trip_of_every_table() -> None:
    """On PostgreSQL every table round-trips and cost reads back as ``Decimal``.

    The test runs only in the integration CI job, which sets the server URL.
    """
    # Arrange
    url = os.environ.get(URL_ENV, "")
    if not url:
        pytest.skip(f"{URL_ENV} is not set; the Postgres lane runs in CI")
    engine = create_engine(url, pool_pre_ping=True)
    with engine.begin() as connection:
        connection.execute(sql_text("DROP SCHEMA IF EXISTS public CASCADE"))
        connection.execute(sql_text("CREATE SCHEMA public"))
    database = Database(engine)
    MigrationRunner(clock=lambda: FIXED_TIME).apply(database, build_registry())
    repository, _ = make_repository(database)
    cost = Decimal("0.000123456789")
    result = ItemResult("item-1", VERSION_ONE, "run-1", "txn-1", category=TOYS)

    # Act
    repository.put_cached(DESCRIPTION, MERCHANT, VERSION_ONE, DECISION)
    record = repository.record_correction("item-1", DESCRIPTION, MERCHANT, TOYS)
    finished_run(repository, cost=cost)
    repository.save_item_results([result])
    cached = repository.get_cached(DESCRIPTION, MERCHANT, VERSION_ONE)
    rules = repository.list_rules()
    summary = repository.cost_summary(1)
    results = repository.item_results(VERSION_ONE)
    engine.dispose()

    # Assert
    assert database.dialect_name == "postgresql"
    assert cached == DECISION
    assert [rule.rule_id for rule in rules] == [record.rule_id]
    assert summary.runs[0].cost == cost
    assert isinstance(summary.runs[0].cost, Decimal)
    assert summary.total_cost == cost
    assert results == (result,)
