"""Service test helpers: a service over in-memory collaborators.

``make_rig`` builds a ``CategorizationService`` over an in-memory database,
the in-memory credential store, a scripted model client, a stepping clock,
and a counting id factory. Every value is synthetic; the API key is a
sentinel that no real service accepts.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from categorization_storage_support import (
    VERSION_ONE,
    counting_ids,
    memory_database,
    stepping_clock,
)
from fakes import (
    FakeCategorizerLlm,
    Script,
    candidate,
    definition,
    entry,
    llm_response,
    profile,
)
from pipeline_support import pipeline_item

from quicken_helper.categorization.costing import TokenUsage
from quicken_helper.categorization.llm_client import CategorizerLlm, LlmResponse
from quicken_helper.categorization.pipeline import PipelineItem
from quicken_helper.categorization.repository import CategorizationRepository
from quicken_helper.categorization.request_builder import ClassificationRequest
from quicken_helper.categorization.service import CategorizationService, RunInputs
from quicken_helper.categorization.settings import CategorizationSettings
from quicken_helper.credentials.store import CLAUDE_API_KEY, InMemoryCredentialStore
from quicken_helper.storage.database import Database

SENTINEL_KEY = "SENTINEL-API-KEY-0001"


@dataclass
class ServiceRig:
    """A service with its in-memory collaborators.

    Attributes:
        service: The service under test.
        llm: The scripted model client the factory returns.
        credentials: The in-memory credential store.
        settings: The categorization settings of every run.
        factory_calls: The (API key, settings) of every client construction.
        database_calls: One entry per call of the database provider.
    """

    service: CategorizationService
    llm: FakeCategorizerLlm
    credentials: InMemoryCredentialStore
    settings: CategorizationSettings
    factory_calls: list[tuple[str, CategorizationSettings]] = field(
        default_factory=list[tuple[str, CategorizationSettings]]
    )
    database_calls: list[int] = field(default_factory=list[int])

    @property
    def repository(self) -> CategorizationRepository:
        """Return the repository of the service."""
        return self.service.repository


def make_rig(
    *script: Script,
    settings: CategorizationSettings | None = None,
    key: str | None = SENTINEL_KEY,
) -> ServiceRig:
    """Return a service whose model client follows ``script``.

    Args:
        script: The scripted answers, one per expected request.
        settings: The categorization settings; the defaults when omitted.
        key: The stored API key, or ``None`` to store none.

    Returns:
        ServiceRig: The service and its collaborators.
    """
    llm = FakeCategorizerLlm(*script)
    credentials = InMemoryCredentialStore()
    if key is not None:
        credentials.set(CLAUDE_API_KEY, key)
    chosen = settings if settings is not None else CategorizationSettings()
    factory_calls: list[tuple[str, CategorizationSettings]] = []
    database_calls: list[int] = []
    database = memory_database()

    def provide_database() -> Database:
        """Record the call and return the in-memory database."""
        database_calls.append(1)
        return database

    def llm_factory(api_key: str, used: CategorizationSettings) -> CategorizerLlm:
        """Record the construction and return the scripted client."""
        factory_calls.append((api_key, used))
        return llm

    service = CategorizationService(
        database=provide_database,
        credentials=lambda: credentials,
        settings=lambda: chosen,
        llm_factory=llm_factory,
        clock=stepping_clock(),
        id_factory=counting_ids(),
    )
    return ServiceRig(service, llm, credentials, chosen, factory_calls, database_calls)


def widgets(count: int) -> list[PipelineItem]:
    """Return ``count`` eligible items ``Widget 0`` to ``Widget count-1``.

    Args:
        count: The number of items.

    Returns:
        list[PipelineItem]: One item per position, each with its own
        transaction ``txn-<position>``.
    """
    # One outflow item per position.
    return [
        pipeline_item(
            candidate(position, f"Widget {position}"),
            transaction_id=f"txn-{position}",
        )
        for position in range(count)
    ]


def run_inputs(
    items: Sequence[PipelineItem],
    *,
    version: str = VERSION_ONE,
    income: frozenset[str] = frozenset(),
) -> RunInputs:
    """Return run inputs over the synthetic definition and profile.

    Args:
        items: Every item of every matched transaction.
        version: The active definition version.
        income: The income set.

    Returns:
        RunInputs: The inputs.
    """
    return RunInputs(items, definition(), version, profile(), income)


def answer_by_description(
    answers: Mapping[str, Mapping[str, object]],
    *,
    usage: TokenUsage | None = None,
) -> Callable[[ClassificationRequest], LlmResponse]:
    """Return a scripted step that answers each item by its description.

    Args:
        answers: The members that replace the defaults of ``entry`` per item
            description; an item without an entry gets the defaults.
        usage: The token counts of the response.

    Returns:
        Callable: A step for ``FakeCategorizerLlm``.
    """

    def step(request: ClassificationRequest) -> LlmResponse:
        """Answer every item of ``request`` from the mapping."""
        # One entry per requested item, with the members of its description.
        entries = [
            {**entry(sent.item_id), **answers.get(sent.item.description, {})}
            for sent in request.items
        ]
        return llm_response(*entries, usage=usage)

    return step


def descriptions_per_call(llm: FakeCategorizerLlm) -> list[list[str]]:
    """Return the item descriptions of each recorded request, in call order."""
    # One list per call, in the item order of the request.
    return [[sent.item.description for sent in call.items] for call in llm.calls]
