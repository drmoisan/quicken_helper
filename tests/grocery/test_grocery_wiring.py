"""Tests of ``quicken_helper.grocery.wiring``.

The service is composed over recording accessors: an in-memory database with
every migration applied, a settings store over an in-memory file system, the
in-memory credential store, fake category services, and an in-memory file
store. Every value is synthetic; no file is created and no request leaves the
process.
"""

from __future__ import annotations

import ast
import json
from collections.abc import Iterator
from datetime import date
from importlib import resources
from pathlib import Path

import pytest

from quicken_helper.categorization.exclusion import (
    CandidateItem,
    EligibleItem,
    classify_item,
)
from quicken_helper.credentials.store import CLAUDE_API_KEY
from quicken_helper.grocery import wiring
from quicken_helper.grocery.analysis import STATUS_COMPLETED, GroceryAnalysisService
from quicken_helper.grocery.bls import BlsPriceSource
from quicken_helper.grocery.item_source import (
    GroceryEligibility,
    OrdersGroceryItemSource,
)
from quicken_helper.grocery.judge import ClaudeGroceryJudge
from quicken_helper.grocery.lists_store import BACKUP_SUFFIX, FileGroceryListStore
from quicken_helper.grocery.model import GroceryClass, JudgmentRequest
from quicken_helper.grocery.overrides import OverrideTable
from quicken_helper.grocery.repository import SqlGroceryRepository
from quicken_helper.grocery.wiring import TextFileSeams, default_grocery_service
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import Database, create_memory_database
from quicken_helper.storage.errors import StorageUnavailableError
from tests.categories.categories_support import MemoryFileStore
from tests.categorization.fakes import FakeCategorizerLlm, llm_response, txn
from tests.grocery.grocery_wiring_support import (
    API_KEY,
    CONTENT_HASH,
    DATA_DIR,
    DENIED_MODULES,
    DESCRIPTION,
    FIXED_TIME,
    MERCHANT,
    OUTAGE,
    PURE_MODULES,
    Accessors,
    RecordingFoundation,
)


@pytest.fixture
def database() -> Iterator[Database]:
    """Yield a new in-memory database with every migration applied."""
    memory = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    yield memory
    memory.dispose()


def imported_modules(source: str) -> set[str]:
    """Return the dotted name of every module a source text imports.

    Args:
        source: The text of one Python module.

    Returns:
        set[str]: For ``import a.b`` the name ``a.b``; for ``from a import b``
        both ``a`` and ``a.b``, so that a submodule import is seen in either
        form.
    """
    names: set[str] = set()
    # Walk every node, so that an import inside a function or a
    # ``TYPE_CHECKING`` block is collected too.
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def is_denied(name: str) -> bool:
    """Return whether ``name`` is a denied module or lies inside one."""
    # A name is denied when it equals a denied module or is one of its members.
    return any(
        name == denied or name.startswith(f"{denied}.") for denied in DENIED_MODULES
    )


def test_build_grocery_service_calls_no_accessor_on_construction(
    database: Database,
) -> None:
    """Composition calls no accessor; the first repository read calls one."""
    # Arrange
    accessors = Accessors(database)

    # Act
    service = accessors.service()
    ports = accessors.ports()
    calls_after_construction = list(accessors.calls)
    corrections = ports.repository.corrections()

    # Assert
    assert isinstance(service, GroceryAnalysisService)
    assert calls_after_construction == []
    assert list(corrections) == []
    assert accessors.calls == ["database"]


def test_composed_ports_are_the_adapters(database: Database) -> None:
    """Every port of the composed service is its production adapter."""
    # Arrange
    accessors = Accessors(database)

    # Act
    ports = accessors.ports()

    # Assert
    assert isinstance(ports.item_source, OrdersGroceryItemSource)
    assert isinstance(ports.judge, ClaudeGroceryJudge)
    assert isinstance(ports.repository, SqlGroceryRepository)
    assert isinstance(ports.list_store, FileGroceryListStore)
    assert isinstance(ports.overrides, OverrideTable)


def test_build_grocery_service_price_sources_are_override_and_bls(
    database: Database,
) -> None:
    """The baseline chain holds exactly the override source, then the BLS source."""
    # Arrange
    ports = Accessors(database).ports()

    # Act
    sources = ports.resolver.sources

    # Assert
    assert len(sources) == 2
    assert sources[0] is ports.overrides
    assert isinstance(sources[0], OverrideTable)
    assert isinstance(sources[1], BlsPriceSource)


def test_definition_version_is_active_content_hash(database: Database) -> None:
    """The item source's version callable returns the active content hash."""
    # Arrange
    accessors = Accessors(database)
    ports = accessors.ports()

    # Act
    version = ports.definition_version()

    # Assert
    assert version == CONTENT_HASH
    assert accessors.calls == ["category_services"]


def test_service_operations_run_through_the_adapters(database: Database) -> None:
    """Run, report, lists, and override status work over the composed adapters."""
    # Arrange
    accessors = Accessors(database)
    service = accessors.service()
    lists_path = DATA_DIR / "grocery" / "grocery-lists.json"
    overrides_path = DATA_DIR / "grocery" / "baseline-overrides.json"

    # Act
    result = service.run()
    report = service.report()
    lists = service.lists()
    status = service.overrides_status()
    reloaded = service.lists()

    # Assert
    assert result.status == STATUS_COMPLETED
    assert result.items_analyzed == 0
    assert list(report.transactions) == []
    assert lists.error is None
    assert reloaded.version == lists.version
    # The working list file and its backup are the only written files.
    assert {path for path, _ in accessors.files.writes} == {
        lists_path,
        lists_path.with_name(lists_path.name + BACKUP_SUFFIX),
    }
    assert Path(status.path) == overrides_path
    assert status.present is False
    assert "category_services" in accessors.calls


def test_judge_port_sends_through_the_factory(database: Database) -> None:
    """The judge port reads the key, the settings, and the active definition."""
    # Arrange
    reply = json.dumps(
        {
            "items": [
                {
                    "item_id": "i1",
                    "classification": "discretionary",
                    "generic_name": "cider",
                    "low_confidence": False,
                }
            ]
        }
    )
    accessors = Accessors(database, llm=FakeCategorizerLlm(llm_response(text=reply)))
    accessors.credential_store.set(CLAUDE_API_KEY, API_KEY)
    item = classify_item(
        CandidateItem("example-grocer:SYN-ORDER-0042:item:0", DESCRIPTION, MERCHANT),
        txn(),
        frozenset(),
    )
    assert isinstance(item, EligibleItem)
    eligibility = GroceryEligibility(item=item, purchase_date=date(2026, 1, 19))

    # Act
    result = accessors.ports().judge.judge(
        JudgmentRequest(description=DESCRIPTION, merchant=MERCHANT), eligibility
    )

    # Assert
    assert result.classification is GroceryClass.DISCRETIONARY
    assert len(accessors.llm.calls) == 1


def test_storage_unavailable_propagates_from_service_operation() -> None:
    """A database accessor that raises makes the report operation raise it."""
    # Arrange
    accessors = Accessors(None)
    service = accessors.service()

    # Act / Assert
    with pytest.raises(StorageUnavailableError) as raised:
        service.report()
    assert raised.value.status is OUTAGE
    assert accessors.calls == ["database"]


def test_default_grocery_service_reads_no_foundation_accessor_on_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Building the default service calls no foundation accessor."""
    # Arrange
    foundation = RecordingFoundation()
    monkeypatch.setattr(wiring, "default_foundation", lambda: foundation)

    # Act
    service = default_grocery_service()

    # Assert
    assert isinstance(service, GroceryAnalysisService)
    assert foundation.calls == []


def test_default_grocery_service_reads_database_through_selector(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default database accessor reads the selector when an operation runs."""
    # Arrange
    foundation = RecordingFoundation()
    monkeypatch.setattr(wiring, "default_foundation", lambda: foundation)
    service = default_grocery_service()

    # Act / Assert
    with pytest.raises(StorageUnavailableError):
        service.report()
    assert foundation.calls == ["selector"]


def test_text_file_seams_read_write_and_exists() -> None:
    """The text seams decode, encode, and report presence through the store."""
    # Arrange
    store = MemoryFileStore()
    seams = TextFileSeams(store)
    location = str(DATA_DIR / "grocery" / "synthetic.json")

    # Act
    absent = (seams.exists(location), seams.read_optional(location))
    seams.write_text(location, "synthetic text")
    present = (seams.exists(location), seams.read_text(location))

    # Assert
    assert absent == (False, None)
    assert present == (True, "synthetic text")
    assert store.files[Path(location)] == b"synthetic text"


def test_text_file_seams_read_text_of_absent_file_raises() -> None:
    """Reading the text of an absent file raises ``FileNotFoundError``."""
    # Arrange
    seams = TextFileSeams(MemoryFileStore())

    # Act / Assert
    with pytest.raises(FileNotFoundError):
        seams.read_text("/synthetic/absent.json")


def test_pure_grocery_modules_import_no_io_module() -> None:
    """No pure grocery module imports an I/O module or an upstream package."""
    # Arrange
    package = resources.files("quicken_helper.grocery")

    # Act
    # Collect, per pure module, the denied names among its imports.
    offenders = {
        name: sorted(
            filter(
                is_denied,
                imported_modules(package.joinpath(name).read_text(encoding="utf-8")),
            )
        )
        for name in PURE_MODULES
    }

    # Assert
    assert offenders == {name: [] for name in PURE_MODULES}
    assert is_denied("quicken_helper.grocery.bls")
    assert is_denied("quicken_helper.storage.database")
    assert not is_denied("quicken_helper.grocery.model")


def test_wiring_module_level_runs_no_call() -> None:
    """Importing ``wiring`` runs no call, so it touches no file or connection."""
    # Arrange
    source = (
        resources.files("quicken_helper.grocery")
        .joinpath("wiring.py")
        .read_text(encoding="utf-8")
    )
    # Module-level statements other than definitions; a definition body runs
    # only when it is called.
    statements = [
        node
        for node in ast.parse(source).body
        if not isinstance(node, ast.FunctionDef | ast.ClassDef)
    ]

    # Act
    # Collect every call expression inside those statements.
    calls = [
        inner
        for node in statements
        for inner in ast.walk(node)
        if isinstance(inner, ast.Call)
    ]

    # Assert
    assert statements
    assert calls == []
