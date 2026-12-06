"""The grocery judge over the upstream classification request builder.

``ClaudeGroceryJudge`` implements the ``GroceryJudge`` port. For one item that
matches no list entry it sends at most one model request and records that
request as one finished run of the categorization storage, so its token usage
and cost appear in the upstream cost summary.

Data boundary: the request is built by the upstream
``ClassificationRequestBuilder`` with the empty family profile, so the user
message holds one group with the merchant, an empty ``children`` list, and one
item with a request-local ``item_id`` and the description. The builder runs the
upstream data-boundary guard before it returns a request.

Fallback: every case in which no judgment can be obtained returns the same
low-confidence result, which the analysis stores with the review flag. The
fallback class is ``necessary``, so that a line without a judgment is valued
at the price paid and no discretionary spend is reported without evidence.
The judge never prompts and never raises for a provider failure.

Logging (logger ``quicken_helper.grocery.judge``): a provider failure and an
unusable reply are logged at ``warning`` with the run status only. No record
holds a description, a merchant, a reply text, or the API key.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, cast

from quicken_helper.categories.profile import FamilyProfile
from quicken_helper.categorization.costing import TokenUsage, compute_cost
from quicken_helper.categorization.llm_client import LlmFailure
from quicken_helper.categorization.request_builder import (
    ClassificationRequestBuilder,
    RequestGroup,
)
from quicken_helper.categorization.request_round import RunStatus
from quicken_helper.credentials.store import (
    CLAUDE_API_KEY,
    CredentialStoreUnavailableError,
)
from quicken_helper.grocery.item_source import GroceryEligibility
from quicken_helper.grocery.model import GroceryClass, JudgmentRequest, JudgmentResult

if TYPE_CHECKING:
    from quicken_helper.categories.model import CategoryDefinition
    from quicken_helper.categorization.llm_client import CategorizerLlm
    from quicken_helper.categorization.repository import CategorizationRepository
    from quicken_helper.categorization.settings import CategorizationSettings
    from quicken_helper.credentials.store import CredentialStore

__all__ = [
    "GROCERY_INSTRUCTIONS",
    "ClaudeGroceryJudge",
    "build_grocery_response_schema",
    "parse_judgment_reply",
]

logger = logging.getLogger(__name__)

GROCERY_INSTRUCTIONS = (
    "You judge each purchased grocery item as necessary or discretionary. "
    "A necessary item is a household food or staple; a discretionary item is "
    "a treat, a snack, a soft drink, alcohol, or a similar optional purchase. "
    "For each item report: classification, exactly necessary or "
    "discretionary; generic_name, the plain generic name of the item without "
    "brand, size, or modifier, or an empty string when none applies; and "
    "low_confidence, true when the description does not identify the item "
    "well enough to judge.\n\n"
    "For reference only, the household category definition follows, one JSON "
    "object per line with name, description, and rule; do not return a "
    "category name:"
)

# The result of every case in which no judgment could be obtained.
_FALLBACK = JudgmentResult(classification=GroceryClass.NECESSARY, low_confidence=True)
_REQUEST_COUNT = 1


def build_grocery_response_schema(
    category_names: Sequence[str], child_labels: Sequence[str]
) -> dict[str, object]:
    """Return the response schema of a grocery judgment request.

    The signature is the upstream response-schema factory; a grocery judgment
    uses neither argument.

    Args:
        category_names: The active category names; not used.
        child_labels: The child labels of the request; not used.

    Returns:
        dict[str, object]: A JSON schema with every property required and no
        additional properties; ``classification`` is an enum of the two
        grocery classes.
    """
    del category_names, child_labels
    item_properties: dict[str, object] = {
        "item_id": {"type": "string"},
        # The two grocery classes, in declaration order.
        "classification": {
            "type": "string",
            "enum": [member.value for member in GroceryClass],
        },
        "generic_name": {"type": "string"},
        "low_confidence": {"type": "boolean"},
    }
    item_schema: dict[str, object] = {
        "type": "object",
        "properties": item_properties,
        "required": list(item_properties),
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"items": {"type": "array", "items": item_schema}},
        "required": ["items"],
        "additionalProperties": False,
    }


def _entry_for(text: str, item_id: str) -> dict[str, object] | None:
    """Return the reply entry of ``item_id``, or ``None``.

    Args:
        text: The reply text.
        item_id: The request-local item ID.

    Returns:
        dict[str, object] | None: The first entry of the ``items`` array that
        names ``item_id``; ``None`` when the text is not JSON, is not an
        object with an ``items`` array, or holds no such entry.
    """
    try:
        document = cast("object", json.loads(text))
    except ValueError:
        return None
    if not isinstance(document, dict):
        return None
    entries = cast("dict[str, object]", document).get("items")
    if not isinstance(entries, list):
        return None
    # Find the entry that answers the one item of the request.
    for entry in cast("list[object]", entries):
        if isinstance(entry, dict):
            candidate = cast("dict[str, object]", entry)
            if candidate.get("item_id") == item_id:
                return candidate
    return None


def parse_judgment_reply(text: str, item_id: str) -> JudgmentResult:
    """Return the judgment that a reply holds for ``item_id``.

    Args:
        text: The reply text of the model.
        item_id: The request-local ID of the judged item.

    Returns:
        JudgmentResult: The classification, the generic name (``None`` for a
        blank or missing name), and the low-confidence flag. The fallback
        result is returned when the reply is not valid JSON, names no result
        for ``item_id``, or carries a classification other than ``necessary``
        or ``discretionary``. A ``low_confidence`` member that is not the
        JSON value ``false`` is read as low confidence.
    """
    entry = _entry_for(text, item_id)
    if entry is None:
        return _FALLBACK
    raw_class = entry.get("classification")
    # Map the reply text to its grocery class; any other value is malformed.
    classes = {member.value: member for member in GroceryClass}
    if not isinstance(raw_class, str) or raw_class not in classes:
        return _FALLBACK
    raw_name = entry.get("generic_name")
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    return JudgmentResult(
        classification=classes[raw_class],
        generic_name=name or None,
        low_confidence=entry.get("low_confidence") is not False,
    )


class ClaudeGroceryJudge:
    """Grocery judge bound to the upstream request builder and run records.

    Purpose: obtain the necessary or discretionary judgment of one grocery
    item that no list entry matches.

    Responsibilities: the eligibility check, the API-key read, the request
    build, one model request, the run record with usage and cost, and the
    reply parse. It caches nothing; the analysis owns the judgment cache.

    Usage: construct with lazy accessors and a model-client factory; the
    analysis calls ``judge`` once per unlisted item. No accessor is called at
    construction.

    Flow of ``judge``: reject a missing or mismatched eligibility handle;
    read the API key; build the guarded request; start a run; send the
    request; finish the run with its status, usage, and cost; parse the reply.

    Invariants: nothing is sent, and no run is started, without an
    eligibility handle that matches the request and a stored API key.

    Side effects: one credential read, at most one model request, and at most
    two write transactions on the categorization run table.
    """

    def __init__(
        self,
        *,
        credentials: Callable[[], CredentialStore],
        settings: Callable[[], CategorizationSettings],
        repository: Callable[[], CategorizationRepository],
        definition: Callable[[], CategoryDefinition],
        llm_factory: Callable[[str, CategorizationSettings], CategorizerLlm],
    ) -> None:
        """Store the accessors without calling them.

        Args:
            credentials: Returns the credential store.
            settings: Returns the ``categorization`` settings.
            repository: Returns the categorization repository.
            definition: Returns the active category definition.
            llm_factory: Builds the model client from the API key and the
                settings; it has the signature of the ``llm_factory``
                parameter of ``CategorizationService``.

        Returns:
            None
        """
        self._credentials = credentials
        self._settings = settings
        self._repository = repository
        self._definition = definition
        self._llm_factory = llm_factory

    def _api_key(self) -> str | None:
        """Return the stored Claude API key, or ``None``.

        Returns:
            str | None: The key; ``None`` for an absent or empty key and for
            an unreachable credential store.
        """
        try:
            key = self._credentials().get(CLAUDE_API_KEY)
        except CredentialStoreUnavailableError:
            return None
        return key or None

    def judge(
        self, request: JudgmentRequest, eligibility: object | None
    ) -> JudgmentResult:
        """Return the judgment of one item.

        Args:
            request: The description and the merchant of the item.
            eligibility: The item's eligibility handle from the item source,
                or ``None``.

        Returns:
            JudgmentResult: The parsed judgment, or the low-confidence
            fallback when nothing was sent, the request failed, or the reply
            is unusable.

        Raises:
            DataBoundaryViolation: When the built request leaves the data
                boundary, which indicates a defect; nothing is sent.
            StorageUnavailableError: When the repository accessor cannot
                reach storage.

        Side effects:
            At most one model request and one finished run record.
        """
        # Rule 1: only an item that passed the upstream exclusion, and whose
        # handle describes the same item as the request, may be sent.
        if not isinstance(eligibility, GroceryEligibility):
            return _FALLBACK
        item = eligibility.item
        if item.description != request.description or item.merchant != request.merchant:
            return _FALLBACK
        # Rule 2: without a stored key nothing is sent and no run is started.
        api_key = self._api_key()
        if api_key is None:
            return _FALLBACK
        # Rule 3: build the guarded request, then record the round as one run.
        settings = self._settings()
        builder = ClassificationRequestBuilder(
            settings,
            instructions=GROCERY_INSTRUCTIONS,
            response_schema=build_grocery_response_schema,
        )
        built = builder.build(
            self._definition(),
            FamilyProfile.empty(),
            [RequestGroup(item.merchant, eligibility.purchase_date, (item,))],
        )
        repository = self._repository()
        run_id = repository.start_run(settings.model_id)
        answer = self._llm_factory(api_key, settings).send(built)
        # A failed request is recorded with its status and zero usage; an
        # answered request is recorded as completed with its usage.
        if isinstance(answer, LlmFailure):
            status = RunStatus(answer.status.value)
            usage = TokenUsage()
        else:
            status = RunStatus.COMPLETED
            usage = answer.usage
        repository.finish_run(
            run_id,
            status=status.value,
            usage=usage,
            request_count=_REQUEST_COUNT,
            cost=compute_cost(
                usage, settings.price_table, settings.model_id, settings.cache_ttl
            ),
            cache_ttl=settings.cache_ttl,
        )
        if isinstance(answer, LlmFailure):
            logger.warning(
                "Grocery judgment run %s ended with status %s; the item is "
                "flagged for review.",
                run_id,
                status.value,
            )
            return _FALLBACK
        result = parse_judgment_reply(answer.text, built.item_ids[0])
        if result is _FALLBACK:
            logger.warning(
                "Grocery judgment run %s returned an unusable reply; the item "
                "is flagged for review.",
                run_id,
            )
        return result
