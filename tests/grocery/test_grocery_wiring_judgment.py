"""Tests that a judgment request is sent in the delivered grocery wiring.

The service is the one ``build_grocery_service`` composes, over an in-memory
database with every migration applied, an in-memory credential store, and a
recording fake model client. A run receives the default empty transactions
mapping, which is what the ``grocery.analysis.run`` handler passes when no
QIF is loaded. Every value is synthetic; no file is created and no request
leaves the process.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest

from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.credentials.store import CLAUDE_API_KEY
from quicken_helper.grocery.model import ClassSource, GroceryClass, GroceryLine
from quicken_helper.orders.match_repository import MatchRepository
from quicken_helper.orders.repository import OrderRepository
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database
from tests.categorization.fakes import FakeCategorizerLlm, llm_response
from tests.grocery.grocery_item_source_support import (
    Storage,
    make_item,
    make_order,
)
from tests.grocery.grocery_wiring_support import (
    API_KEY,
    CONTENT_HASH,
    DESCRIPTION,
    FIXED_TIME,
    MERCHANT,
    Accessors,
)

_REPLY = json.dumps(
    {
        "items": [
            {
                "item_id": "i1",
                "classification": "discretionary",
                "generic_name": "",
                "low_confidence": False,
            }
        ]
    }
)


@pytest.fixture
def database() -> Iterator[Database]:
    """Yield a new in-memory database with every migration applied."""
    memory = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    yield memory
    memory.dispose()


def _accessors(database: Database) -> Accessors:
    """Return accessors over a database that holds one matched grocery item.

    The stored order has one item that matches no list entry, a stored match
    of its charge, and a stored categorizer result ``Food: Groceries`` for the
    active definition version. The model client is scripted with one reply.
    """
    storage = Storage(
        orders=OrderRepository(database, clock=lambda: FIXED_TIME),
        matches=MatchRepository(database),
        categorization=CategorizationRepository(database),
        version_calls=[],
    )
    storage.add_order(make_order("SYN-0001", make_item(DESCRIPTION)))
    storage.match("SYN-0001", "key-1")
    storage.categorize("SYN-0001", 0, version=CONTENT_HASH)
    return Accessors(database, llm=FakeCategorizerLlm(llm_response(text=_REPLY)))


def _stored_line(accessors: Accessors) -> GroceryLine:
    """Return the one stored grocery line."""
    lines = accessors.ports().repository.item_lines()
    assert len(lines) == 1
    return lines[0]


def test_run_without_loaded_qif_sends_one_judgment_request(
    database: Database,
) -> None:
    """A run without a loaded QIF sends one request and stores the judged class."""
    # Arrange
    accessors = _accessors(database)
    accessors.credential_store.set(CLAUDE_API_KEY, API_KEY)
    service = accessors.service()

    # Act
    result = service.run()
    line = _stored_line(accessors)
    summary = CategorizationRepository(database).cost_summary(10)

    # Assert
    assert len(accessors.llm.calls) == 1
    request = accessors.llm.calls[0]
    assert accessors.llm.sent_descriptions() == [DESCRIPTION]
    assert request.items[0].item.merchant == MERCHANT
    payload = json.dumps(dict(request.kwargs), default=str)
    assert DESCRIPTION in payload
    assert MERCHANT in payload
    assert result.items_analyzed == 1
    assert line.classification is GroceryClass.DISCRETIONARY
    assert line.class_source is ClassSource.JUDGMENT
    assert "low_confidence" not in line.flags
    assert len(summary.runs) == 1


def test_fallback_line_is_judged_after_a_key_is_stored(database: Database) -> None:
    """A line stored as the fallback is judged by the run after a key is stored."""
    # Arrange
    accessors = _accessors(database)
    service = accessors.service()
    service.run()
    requests_without_key = len(accessors.llm.calls)
    fallback = _stored_line(accessors)
    accessors.credential_store.set(CLAUDE_API_KEY, API_KEY)

    # Act
    second = service.run(reanalyze=False)
    line = _stored_line(accessors)

    # Assert
    assert requests_without_key == 0
    assert fallback.classification is GroceryClass.NECESSARY
    assert fallback.flags == ("review", "low_confidence")
    assert len(accessors.llm.calls) == 1
    assert second.items_analyzed == 1
    assert line.classification is GroceryClass.DISCRETIONARY
    assert "low_confidence" not in line.flags
