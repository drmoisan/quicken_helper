"""Tests for ``quicken_helper.sidecar.context``.

Each production default of ``SidecarServices`` is called with its controller
attribute replaced by a recorder, and the test asserts the forwarded
arguments; no file is read or written. The ``SidecarState`` tests cover the
SD10 invalidation and the SD11 precondition helpers.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from orders_harness import FIXED_TIME, memory_backend

from quicken_helper.categories import binding
from quicken_helper.categorization.service import CategorizationService
from quicken_helper.controllers import conversion_pipeline, io_service, match_excel
from quicken_helper.controllers.category_match_session import CategoryMatchSession
from quicken_helper.controllers.conversion_pipeline import ConversionRequest
from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.match_session import MatchSession
from quicken_helper.credentials.store import InMemoryCredentialStore
from quicken_helper.grocery import wiring as grocery_wiring
from quicken_helper.grocery.analysis import GroceryAnalysisService
from quicken_helper.legacy import qdx_probe
from quicken_helper.orders.adapters.sync_history import SyncHistoryRepository
from quicken_helper.sidecar import context
from quicken_helper.sidecar.context import SidecarServices, SidecarState
from quicken_helper.sidecar.framing import RpcError
from quicken_helper.splits.repository import SplitReviewRepository
from quicken_helper.storage.catalog import build_registry
from quicken_helper.storage.database import create_memory_database
from quicken_helper.utilities.progress import NULL_PROGRESS, CancellationToken

# One forwarding case: given the monkeypatch and the call list, patch the
# controller attribute with a recorder and call the default; return the
# value the default returned and the call the recorder should have received.
type ForwardCase = Callable[
    [pytest.MonkeyPatch, list[tuple[Any, ...]]], tuple[Any, Any]
]

TOKEN = CancellationToken()
SESSION = DataSession()
MATCH = MatchSession([], [])
CATEGORIES = CategoryMatchSession([], [])


def recorder(calls: list[tuple[Any, ...]], result: object) -> Callable[..., object]:
    """Return a function that appends its arguments to ``calls`` and returns ``result``."""

    def record(*args: object, **kwargs: object) -> object:
        """Record positional and keyword arguments as one tuple."""
        calls.append((*args, kwargs))
        return result

    return record


def case_load_qif(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_load_qif`` forwards to ``DataSession.load_qif``."""
    m.setattr(DataSession, "load_qif", recorder(calls, ["txn"]))
    value = context.default_load_qif(
        SESSION, Path("a.qif"), "cp1252", NULL_PROGRESS, TOKEN
    )
    expected = (
        SESSION,
        Path("a.qif"),
        {"encoding": "cp1252", "progress": NULL_PROGRESS, "cancellation": TOKEN},
    )
    return value, expected


def case_load_excel(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_load_excel`` forwards to ``DataSession.load_excel``."""
    m.setattr(DataSession, "load_excel", recorder(calls, ["txn"]))
    value = context.default_load_excel(SESSION, Path("b.xlsx"), NULL_PROGRESS, TOKEN)
    expected = (
        SESSION,
        Path("b.xlsx"),
        {"progress": NULL_PROGRESS, "cancellation": TOKEN},
    )
    return value, expected


REQUEST = ConversionRequest(input_path=Path("in.qif"), output_path=Path("out.csv"))


def case_run_conversion(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_run_conversion`` forwards to ``run_conversion_pipeline``."""
    m.setattr(conversion_pipeline, "run_conversion_pipeline", recorder(calls, ["txn"]))
    value = context.default_run_conversion(REQUEST, NULL_PROGRESS, TOKEN)
    return value, (REQUEST, {"progress": NULL_PROGRESS, "cancellation": TOKEN})


def case_extract_qif(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_extract_qif_categories`` forwards to ``match_excel``."""
    m.setattr(match_excel, "extract_qif_categories", recorder(calls, ["txn"]))
    records: list[dict[str, Any]] = [{"category": "Food", "splits": []}]
    value = context.default_extract_qif_categories(records)
    return value, (records, {})


def case_extract_excel(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_extract_excel_categories`` forwards to ``match_excel``."""
    m.setattr(match_excel, "extract_excel_categories", recorder(calls, ["txn"]))
    value = context.default_extract_excel_categories(Path("b.xlsx"))
    return value, (Path("b.xlsx"), {})


def case_matched_only(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_build_matched_only_txns`` forwards to ``match_excel``."""
    m.setattr(match_excel, "build_matched_only_txns", recorder(calls, ["txn"]))
    value = context.default_build_matched_only_txns(MATCH)
    return value, (MATCH, {})


def case_write_qif(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_write_qif`` forwards to ``io_service.write_qif``."""
    m.setattr(io_service, "write_qif", recorder(calls, None))
    rows: list[object] = ["txn"]
    context.default_write_qif(rows, Path("m.qif"))
    return ["txn"], (rows, Path("m.qif"), {})


def case_path_exists(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_path_exists`` forwards to ``Path.exists``."""
    m.setattr(Path, "exists", recorder(calls, ["txn"]))
    value = context.default_path_exists(Path("out.csv"))
    return value, (Path("out.csv"), {})


def case_apply_to_excel(
    m: pytest.MonkeyPatch, calls: list[tuple[Any, ...]]
) -> tuple[Any, Any]:
    """``default_apply_categories_to_excel`` forwards to ``apply_to_excel``."""
    m.setattr(CategoryMatchSession, "apply_to_excel", recorder(calls, ["txn"]))
    value = context.default_apply_categories_to_excel(
        CATEGORIES, Path("b.xlsx"), Path("n.xlsx")
    )
    return value, (CATEGORIES, Path("b.xlsx"), Path("n.xlsx"), {})


@pytest.mark.parametrize(
    "case",
    [
        case_load_qif,
        case_load_excel,
        case_run_conversion,
        case_extract_qif,
        case_extract_excel,
        case_matched_only,
        case_write_qif,
        case_path_exists,
        case_apply_to_excel,
    ],
    ids=lambda case: case.__name__.removeprefix("case_"),
)
def test_default_services_forward_to_controllers(
    monkeypatch: pytest.MonkeyPatch, case: ForwardCase
) -> None:
    """Each production default forwards its arguments to its controller once."""
    # Arrange
    calls: list[tuple[Any, ...]] = []

    # Act
    value, expected = case(monkeypatch, calls)

    # Assert
    assert calls == [expected]
    assert value == ["txn"]


def test_default_apply_excel_splits_returns_controller_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``default_apply_excel_splits`` clears the top category and returns the count."""
    # Arrange
    calls: list[tuple[Any, ...]] = []
    monkeypatch.setattr(match_excel, "apply_excel_splits", recorder(calls, 3))

    # Act
    value = context.default_apply_excel_splits(MATCH)

    # Assert
    assert calls == [(MATCH, {"clear_top_category": True})]
    assert value == 3


def test_services_default_to_the_module_functions() -> None:
    """A default ``SidecarServices`` holds the production default functions."""
    # Arrange / Act
    services = SidecarServices()

    # Assert
    assert services.load_qif is context.default_load_qif
    assert services.path_exists is context.default_path_exists
    assert services.apply_categories_to_excel is (
        context.default_apply_categories_to_excel
    )
    assert services.open_category_services is binding.open_category_services
    assert services.review_repository is context.default_review_repository
    assert services.run_probe is qdx_probe.run_probe
    assert services.grocery_service is grocery_wiring.default_grocery_service


def test_default_review_repository_builds_over_orders_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default review repository is built over the orders database."""
    # Arrange
    database = create_memory_database(build_registry(), clock=lambda: FIXED_TIME)
    monkeypatch.setattr(context, "default_orders_database", lambda: database)

    # Act
    repository = context.default_review_repository()
    database.engine.dispose()

    # Assert
    assert isinstance(repository, SplitReviewRepository)


def test_grocery_service_factory_not_called_on_construction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Constructing ``SidecarServices`` calls no grocery factory and no foundation accessor."""
    # Arrange
    calls: list[str] = []

    def factory() -> GroceryAnalysisService:
        """Record a factory call; the test fails when construction makes one."""
        calls.append("grocery_service")
        raise AssertionError("the grocery factory was called at construction")

    def foundation() -> object:
        """Record a foundation request made by the default factory."""
        calls.append("default_foundation")
        raise AssertionError("the foundation was read at construction")

    monkeypatch.setattr(grocery_wiring, "default_foundation", foundation)

    # Act
    default_services = SidecarServices()
    injected_services = SidecarServices(grocery_service=factory)

    # Assert
    assert default_services.grocery_service is grocery_wiring.default_grocery_service
    assert injected_services.grocery_service is factory
    assert calls == []


def test_order_sync_services_have_production_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The credential store and sync-history fields default to lazy production factories."""
    # Arrange
    store = InMemoryCredentialStore()
    foundation_calls: list[str] = []

    class FakeFoundation:
        """Stands in for the production foundation services."""

        def credential_store(self) -> InMemoryCredentialStore:
            """Record the call and return the in-memory store."""
            foundation_calls.append("credential_store")
            return store

    monkeypatch.setattr(context, "default_foundation", FakeFoundation)
    memory = memory_backend()
    services = SidecarServices()

    # Act
    built_store = context.default_credential_store()
    history = context.default_sync_history(
        database=lambda: memory.database, clock=lambda: FIXED_TIME
    )
    entries = history.read_all()

    # Assert
    assert services.credential_store is context.default_credential_store
    assert services.sync_history is context.default_sync_history
    assert built_store is store
    assert foundation_calls == ["credential_store"]
    assert isinstance(history, SyncHistoryRepository)
    assert [entry.retailer for entry in entries] == ["target", "walmart"]
    memory.database.engine.dispose()


class FoundationRecorder:
    """Stand-in for ``FoundationServices`` that records each accessor call.

    Attributes:
        calls: Shared call log; each accessor appends its own name.
    """

    def __init__(self, calls: list[str]) -> None:
        """Record into ``calls``."""
        self.calls = calls

    def selector(self) -> object:
        """Record a storage selector request."""
        self.calls.append("selector")
        return object()

    def credential_store(self) -> object:
        """Record a credential store request."""
        self.calls.append("credential_store")
        return object()

    def read_settings(self) -> object:
        """Record a settings read."""
        self.calls.append("read_settings")
        return object()


def test_default_services_build_categorizer_lazily(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default ``categorization`` field builds a service without any I/O."""
    # Arrange
    calls: list[str] = []
    constructions: list[tuple[Any, ...]] = []

    def foundation() -> FoundationRecorder:
        """Record the foundation lookup and return the recording foundation."""
        calls.append("default_foundation")
        return FoundationRecorder(calls)

    monkeypatch.setattr(context, "default_foundation", foundation)
    monkeypatch.setattr(
        context, "AnthropicCategorizerLlm", recorder(constructions, None)
    )

    # Act
    services = SidecarServices()
    calls_after_construction = list(calls)
    service = services.categorization()

    # Assert
    assert services.categorization is context.default_categorization_service
    assert calls_after_construction == []
    assert isinstance(service, CategorizationService)
    assert calls == ["default_foundation"]
    assert constructions == []


def test_default_categorizer_accessors_read_the_foundation_on_use(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The lazy accessors of the default service forward to the foundation."""
    # Arrange
    database = object()
    section = object()
    foundation = SimpleNamespace(
        selector=lambda: SimpleNamespace(database=lambda: database),
        credential_store=object,
        read_settings=lambda: SimpleNamespace(
            settings=SimpleNamespace(categorization=section)
        ),
    )
    monkeypatch.setattr(context, "default_foundation", lambda: foundation)
    service = context.default_categorization_service()
    accessors = vars(service)

    # Act
    read_database = cast("Callable[[], object]", accessors["_database"])()
    read_settings = cast("Callable[[], object]", accessors["_settings"])()

    # Assert
    assert read_database is database
    assert read_settings is section


def test_successful_load_drops_match_sessions() -> None:
    """Dropping the match sessions clears both, so later requests see -32002."""
    # Arrange
    state = SidecarState(match_session=MATCH, category_session=CATEGORIES)

    # Act
    state.drop_match_sessions()

    # Assert
    assert state.match_session is None
    assert state.category_session is None
    with pytest.raises(RpcError) as caught:
        state.require_match_session()
    assert caught.value.code == -32002
    assert caught.value.data == {"required": "match_session"}


def test_drop_orders_backend_rebuilds_on_next_require() -> None:
    """Dropping the orders backend clears it, so the next require builds a new one once."""
    # Arrange
    cached = memory_backend()
    rebuilt = memory_backend()
    builds: list[object] = []

    def factory() -> context.OrdersBackend:
        """Record the build and return the second backend."""
        builds.append(rebuilt.backend)
        return rebuilt.backend

    state = SidecarState(orders_backend=cached.backend)

    # Act
    state.drop_orders_backend()
    dropped = state.orders_backend
    first = state.require_orders(factory)
    second = state.require_orders(factory)

    # Assert
    assert dropped is None
    assert first is rebuilt.backend
    assert second is rebuilt.backend
    assert builds == [rebuilt.backend]
    cached.database.engine.dispose()
    rebuilt.database.engine.dispose()


def test_state_requirements_report_invalid_state() -> None:
    """Each SD11 helper raises -32002 naming the missing state and returns it when present."""
    # Arrange
    empty = SidecarState()
    loaded = SidecarState(match_session=MATCH, category_session=CATEGORIES)
    loaded.data.qif_path = Path("a.qif")
    only_qif = SidecarState()
    only_qif.data.qif_path = Path("a.qif")

    # Act
    missing: list[object] = []
    # Collect the error data of each requirement that the empty states lack.
    for check in (
        empty.require_category_session,
        empty.require_both_loaded,
        only_qif.require_both_loaded,
    ):
        with pytest.raises(RpcError) as caught:
            check()
        missing.append(caught.value.data)
    loaded.data.excel_path = Path("b.xlsx")

    # Assert
    assert missing == [
        {"required": "category_session"},
        {"required": "qif_loaded"},
        {"required": "excel_loaded"},
    ]
    assert loaded.require_match_session() is MATCH
    assert loaded.require_category_session() is CATEGORIES
    assert loaded.require_both_loaded() == Path("b.xlsx")
