# llm-categorizer-rules — Spec

- **Issue:** #66
- **Parent (optional):** #62
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T18-30
- **Status:** Draft
- **Version:** 0.2
- Epic: #62 (all-in-one-helper), integration branch epic/all-in-one-helper-integration

## Overview

Retailer orders matched to Quicken transactions (epic decision E6) carry itemized descriptions, but nothing assigns each item a category from the owner's category definition (E4). Manual categorization of multi-category merchant purchases is slow and inconsistent. This feature is child 5 of epic #62 (wave 2, complexity C4). It adds an automated categorizer in `quicken_helper/categorization/` (E1) that applies, in order, manual corrections, learned rules, the date rules (E5), and the Claude API (E8), records token usage and cost, and keeps every personal field out of every request to the model.

Epic decisions implemented by this child: E8 (categorizer and rules store), E12 (additive sidecar methods), E13 (`anthropic` dependency), E14 (learned-rules list and cost display), E1 (`quicken_helper/categorization/` package). Epic decisions consumed: E2 (storage and migrations), E3 (settings and credential store), E4 (category definition and family profile), E5 (date-rule engine), E6 (order model, refunds, and matches). Nothing in this spec contradicts a decision; D9 is a stated refinement of E8 fields, which E8 permits ("a child may refine fields in its spec").

Research record: `.dev/active/0066-llm-categorizer-rules/research/2026-12-03T17-10-llm-categorizer-rules-research.md`.

## Behavior

### Categorization run

1. A run is started on demand through the sidecar method `categorize.run`. It selects items of matched transactions (E6), as stated in `## API / CLI Surface`.
2. Each selected item first passes the exclusion function (D6). An excluded item is recorded with its excluded reason and never reaches the model.
3. Each eligible item is resolved by the precedence pipeline (D5):
   1. Manual correction recorded for that exact item (`item_ref`) -> category, source `manual`.
   2. Learned rule whose key equals the item's normalized description and normalized merchant -> category, source `rule`.
   3. LLM attributes (`targeted_child`, `event_hosting_candidate`) and the LLM category are obtained from the decision cache (D9) or, on a miss, from a model request.
   4. The date-rule engine (E5) evaluates the purchase date, the family profile, and the LLM attributes. A category outcome replaces the LLM category (source `date_rule`); a review outcome keeps the LLM category and flags the item `date_rule_review`; no decision keeps the LLM category (source `cache` or `llm`).
4. Items resolved at step 3.1 or 3.2 are never sent to the model. A manual correction or learned rule whose category is absent from the active category definition is not applied; the item continues to the next step and a warning is logged.
5. The model always assigns the best existing category of the active definition. It never creates a category and the categorizer never substitutes a default category such as "Other".
6. Items are flagged for review, never blocked, under the closed set of flag reasons in D11. Every result, flagged or not, is stored and visible through `categorize.results.list` (E8: every review decision in the first batches is visible).
7. A stopping condition (D4) ends model requests for the run; results already obtained are kept, and undecided eligible items are flagged `run_stopped`. Deterministic steps (manual, rule, cache with a matching children-context hash, date rules over cached attributes) still run.
8. Cancellation through `task.cancel` is checked between model requests. The run ends with status `cancelled` and keeps the results obtained so far.
9. Token usage and cost (D1, D3) are recorded per run and summed over all runs.

### Learned rules

- Recording a manual correction for an item creates a learned rule keyed by the normalized description and normalized merchant of that item, or replaces the existing rule with the same key (D10).
- Rules are listed and deleted through the sidecar and the renderer. Deleting a rule does not delete the manual correction that created it; that correction still applies to its exact item.

### No prompt blocks processing

- A missing API key, a rejected key, a spend limit, or a service failure yields a run status (D4) and flagged items. No dialog, prompt, or exception reaches the user from the categorizer.

## Inputs / Outputs

- Inputs:
  - Matched orders and transactions from child 3 (E6): order retailer name (merchant), order date (purchase date), items with description and returned flag, refunds linked to the returned item, the matched QIF transaction with category, splits, and amount.
  - The active, validated category definition and its `version` from child 2 (E4).
  - The local family profile from child 2 (E4): per child an anonymous label, gender, and birth date; ages are computed at the purchase date.
  - The date-rule engine from child 2 (E5).
  - The Claude API key from the child-1 `CredentialStore` (E3).
  - The QIF category list (`!Type:Cat`, `QCategory.income_category`) when present, for the income set.
- Outputs:
  - Stored item results, decision-cache entries, learned rules, manual corrections, and runs with usage and cost (E2 tables, D13).
  - Sidecar results and `task.progress` / `task.finished` notifications (E12).
  - Log records through `logging.getLogger(__name__)`: run start and finish, counts per source, run status, and the provider request ID on a rejected request. Log records never contain request content, item descriptions, profile data, or the API key.
- Config keys and defaults (a `categorization` section registered through the child-1 typed settings accessors; every key is validated on load):

| Key | Type | Default | Validation |
|---|---|---|---|
| `categorization.model_id` | string | `claude-fable-5-2` | non-empty |
| `categorization.price_table` | object keyed by model ID; each value has `input`, `cache_write_5m`, `cache_write_1h`, `cache_read`, `output` as decimal strings in USD per million tokens | see below | every value parses as a non-negative `Decimal` |
| `categorization.confidence_threshold` | number | `0.7` | 0 to 1 inclusive |
| `categorization.items_per_request` | integer | `25` | 1 to 100 |
| `categorization.max_retries` | integer | `2` | 0 to 10 |
| `categorization.request_timeout_seconds` | integer | `300` | 1 to 600 |
| `categorization.max_tokens` | integer | `16000` | 1 to 128000 |
| `categorization.effort` | string | `high` | `low`, `medium`, `high` |
| `categorization.cache_ttl` | string | `5m` | `5m`, `1h` |

Default price table (research section 1, Claude API first-party, global routing, read 2026-12-03):

| Model ID | `input` | `cache_write_5m` | `cache_write_1h` | `cache_read` | `output` |
|---|---|---|---|---|---|
| `claude-fable-5-2` | `"8"` | `"10"` | `"16"` | `"0.20"` | `"40"` |
| `claude-opus-5-5` | `"4"` | `"5"` | `"8"` | `"0.20"` | `"20"` |
| `claude-sonnet-5-5` | `"2"` | `"2.50"` | `"4"` | `"0.10"` | `"10"` |
| `claude-haiku-5-5` | `"0.10"` | `"0.125"` | `"0.20"` | `"0.01"` | `"0.50"` |

- Credential: the Claude API key is read from the child-1 `CredentialStore` under one fixed credential name defined by this child (proposed `claude_api_key`, reconciled with child 1). The key is never written to settings, logs, the database, or the protocol.
- Versioning or backward-compatibility constraints: all sidecar additions are additive; no existing method, schema, or example changes meaning; `protocol_version` stays `1.0` (E12). Storage changes are new migrations only (E2).

## API / CLI Surface

There is no CLI. The surface is six additive sidecar methods under `contracts/sidecar-protocol/v1/methods/`, each with a schema (`$defs` `params`, `result`, `request`, `response`, and for `categorize.run` also `finished_result` and `finished`), request and response examples, and for `categorize.run` a `.finished.json` example. All examples are synthetic. Money and cost values are decimal strings matching `^-?[0-9]+(\.[0-9]+)?$` (no exponent); `null` means unpriced.

| Method | Kind | Params | Result |
|---|---|---|---|
| `categorize.run` | long-running (`TaskRunner`, progress and cancellation) | `{"transaction_ids"?: [string]}` | `{"task_id": string}`; finished result `{run_id, status, items_total, decided: {manual, rule, date_rule, cache, llm}, flagged, excluded: {transfer, income, refund_inherited}, usage: {input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens, cost}}` |
| `categorize.results.list` | sync | `{"transaction_id": string}` | `{transaction_id, items: [{item_ref, description, category, source, confidence, flagged, flag_reason, explanation, excluded_reason}]}` |
| `categorize.correction.record` | sync | `{"item_ref": string, "category": string}` | `{correction_id, rule_id, category}` |
| `categorize.rules.list` | sync | `{}` | `{rules: [{rule_id, description_key, merchant_key, category, created_at}]}` |
| `categorize.rules.delete` | sync | `{"rule_id": string}` | `{deleted: true}` |
| `categorize.cost.summary` | sync | `{"limit"?: integer}` (1 to 100, default 20) | `{runs: [{run_id, started_at, finished_at, status, model_id, usage: {...}, cost}], total: {input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens, cost, unpriced_run_count}}` |

Field rules:

- `transaction_ids` omitted: every item of every matched transaction that has no stored result for the active category-definition version. Present: every item of the listed transactions is evaluated again (manual corrections and learned rules still take precedence; cache entries are reused under D9).
- `status` is one of `completed`, `cancelled`, `api_key_missing`, `api_key_rejected`, `spend_limit_reached`, `service_unavailable`, `request_rejected`.
- `source` is one of `manual`, `rule`, `date_rule`, `cache`, `llm`, `refund_inherited`, or `null` for an undecided or excluded item.
- `flag_reason` is one of the D11 values or `null`; `excluded_reason` is `transfer`, `income`, or `null`.
- `confidence` is a JSON number from 0 to 1 or `null` (not money).
- `total.cost` is the exact sum of priced runs; `unpriced_run_count` counts runs whose cost is `null`.
- Timestamps are ISO 8601 UTC strings.

Validation errors (existing D4 codes, no new code): an unknown `transaction_id`, `item_ref`, or `rule_id`, a category absent from the active definition, a correction for an excluded item, or a malformed parameter raises `RpcError` invalid params (-32602) synchronously. Run statuses are result data, not errors.

Synthetic example (`categorize.correction.record`):

```json
{"jsonrpc": "2.0", "id": 7, "method": "categorize.correction.record",
 "params": {"item_ref": "item-0001", "category": "Example Group: Example Category"}}
```

```json
{"jsonrpc": "2.0", "id": 7,
 "result": {"correction_id": "corr-0001", "rule_id": "rule-0001", "category": "Example Group: Example Category"}}
```

Contracts and validation rules:

- Python: `tests/sidecar/test_sidecar_contract.py` validates every new request, response, and finished message against its schema; the method-set pins (`D3_METHODS`, `LONG_RUNNING`, `drive_all_methods`) include the new names.
- TypeScript: `desktop/shared/protocol/v1-methods.ts` (`MethodMap`, `methodNameRecord`) types the new methods; `tests/desktop/contracts/protocol-v1.contract.test.ts` holds a fixture per new method.
- Acceptance is stated by membership: the handshake `methods` list contains each `categorize.*` name. Absolute totals are not asserted in this spec because sibling children add methods concurrently; count assertions in shared tests are recomputed from the integration branch at execution time.

## Data & State

- Data transformations and invariants:
  - Normalization (D9): `normalize(text) = collapse_whitespace(casefold(NFKC(text))).strip()`. The same function produces decision-cache keys and learned-rule keys. It is idempotent.
  - Exclusion (D6) runs before precedence and returns either an excluded reason or an `EligibleItem`; only the exclusion function constructs `EligibleItem`, and the request builder accepts only `EligibleItem`.
  - Request content (D7) is limited to item descriptions, merchant names, the category definition, per child an anonymous label `child-N`, integer age at purchase, and gender from a closed set, plus the request-local token `item_id` (`^i[0-9]+$`). A request group is one order; ages are computed at its purchase date, and a child not yet born at the purchase date is omitted. The purchase date, amounts, order identifiers, payees, accounts, names, and birth dates are never present.
  - Response validation (D2): category matched case-insensitively to a canonical active name; `item_id` must belong to the request; confidence must lie in 0 to 1; `targeted_child` must be a request label or `none`.
  - Cost (D1): exact `Decimal`, `cost = (input_tokens * input + ephemeral_5m_input_tokens * cache_write_5m + ephemeral_1h_input_tokens * cache_write_1h + cache_read_input_tokens * cache_read + output_tokens * output) / 1000000`. When `cache_creation` is absent, `cache_creation_input_tokens` is charged at the write price of the TTL the request used. A model absent from the price table records tokens and cost `null`.
- Caching or persistence details:
  - Decision cache (E8, D9): key (normalized description, normalized merchant, category-definition version); value: category, confidence, `targeted_child`, `event_hosting_candidate`, explanation, children-context hash, model ID, created time. Only validated model results are cached (not refusals or invalid output). A version change makes every older entry a miss. Cached attributes are reused only when the stored children-context hash equals the hash of the current group's anonymized children context (SHA-256 of canonical JSON of the sorted `label`, `age`, `gender` list); otherwise the item is requested again and the entry replaced.
  - Prompt cache (D3): system block 1 (fixed instructions plus serialized category definition) carries `cache_control` `{"type": "ephemeral", "ttl": <categorization.cache_ttl>}`; effort and output format are constant within a run.
- Storage (E2, D13): tables registered by this child as new ordered migrations through the child-1 migration registry, accessed only through `CategorizationRepository` in `quicken_helper/categorization/repository.py`:
  - `categorization_decision_cache` (primary key description key, merchant key, definition version).
  - `categorization_learned_rules` (`rule_id`, unique description key plus merchant key, category, source correction, created time).
  - `categorization_manual_corrections` (`correction_id`, unique `item_ref`, category, recorded time; a new correction for an item replaces the earlier one).
  - `categorization_runs` (`run_id`, start and finish times, status, model ID, token counts including 5-minute and 1-hour cache-write counts, request count, cost as `NUMERIC` on PostgreSQL and decimal text on SQLite, nullable).
  - `categorization_item_results` (latest result per `item_ref` and definition version, with `run_id`, transaction ID, category, source, confidence, flag reason, explanation, excluded reason).
- Migration or backfill requirements: new tables only; no backfill. No existing table changes.

## Upstream Contract

Children 1, 2, and 3 are prepared concurrently and are not merged on this branch. This child depends only on the surface below (research `## Assumed Upstream Interfaces`). Names are reconciled at execution time against the `.dev/active/` specs and the code of children 1, 2, and 3 on the integration branch `epic/all-in-one-helper-integration`; where a name differs, the merged upstream name is used and this spec's behavior is unchanged. A reconciliation that would change behavior stated here is raised as a plan deviation, not absorbed silently.

| Child | Assumed interface | Decision |
|---|---|---|
| 1 | `CredentialStore` protocol with `get(name) -> str or None` and `set(name, value)`; an in-memory fake for tests. | E3 |
| 1 | Typed settings accessors that let a child register a section with defaults and validation. | E3 |
| 1 | Storage interface on SQLAlchemy 2.x Core with SQLite and PostgreSQL engines, ordered versioned migrations registered per child, money as `Decimal`, in-memory SQLite for unit tests. | E2 |
| 2 | `CategoryDefinition` loader returning the active validated definition with ordered categories (`name`, `description`, `rule`, group) and a `version` (content hash). | E4 |
| 2 | `FamilyProfile` with per child anonymous label, gender (closed set), birth date, and `age_at(label, purchase_date) -> int`. | E4 |
| 2 | Pure date-rule engine `evaluate(purchase_date, profile, attributes) -> DateRuleOutcome` (category, review flag, or no decision). | E5 |
| 3 | `Order`, `OrderItem` (description, quantity, unit price, line total, item tax, returned flag), refunds linked to the returned item, retailer name, order date. | E6 |
| 3 | Persisted matches from order charges to QIF transactions, with stable local identifiers for transactions and items usable on the protocol. | E6 |

Until upstream code is present, tests use in-repository fakes of these interfaces under `tests/categorization/`, which are replaced by the real types during reconciliation.

### Surface provided to downstream children

- Child 6 (splits and review, E9): per-item results (`categorize.results.list` and `CategorizationRepository` reads), the manual-correction API (`categorize.correction.record` and the repository method behind it), and the run method `categorize.run`. The review view is child 6's; it records per-item edits through the correction API.
- Child 8 (grocery, E11): the `CategorizerLlm` protocol and its result types, the SDK adapter `AnthropicCategorizerLlm`, and the classification-request builder parameterized by instructions and response schema. The data-boundary guard is applied to every request the builder produces and the adapter sends; the request payload shape (D7) is fixed and not parameterizable.

## Decisions

- **D1 Model and price table are settings.** `categorization.model_id` defaults to `claude-fable-5-2` (research section 1: the most capable generally available model). `categorization.price_table` is seeded with the four current models as decimal strings per million tokens (`input`, `cache_write_5m`, `cache_write_1h`, `cache_read`, `output`). No model ID or price is a constant in production code outside the settings defaults. An unknown model records tokens and cost `null` ("unpriced"). Cost uses exact `Decimal` per the research section 3 formula.
- **D2 Structured output.** Requests use `output_config.format` `{"type": "json_schema", "schema": ...}`. `tool_choice` and `tools` are never sent; `temperature`, `top_p`, and `top_k` are omitted. The response schema is `{"items": [{"item_id", "category" (enum of active names), "confidence" (number), "targeted_child" (enum of request labels plus "none"), "event_hosting_candidate" (boolean), "explanation" (string)}]}` with every property required and `additionalProperties: false`. The response is validated locally (category case-insensitively mapped to the canonical name, `item_id` from the request, confidence 0 to 1).
- **D3 Prompt caching.** `system` holds two text blocks; block 1 (fixed instructions plus the serialized definition, one line per category with `name`, `description`, `rule` in document order) carries `cache_control` ephemeral with TTL from `categorization.cache_ttl` (default `5m`). Effort and format stay constant within a run.
- **D4 Transport and error policy.** Synchronous Messages API; `items_per_request` 25; request concurrency 1 (sequential, not a setting in this child); SDK `max_retries` 2; request timeout 300 s; `max_tokens` 16000; effort `high`. The Message Batches API is not used. The categorizer has no transport retry loop of its own; the SDK performs all transport retries. Mapping after SDK retries:

| Condition | Behavior | Run status |
|---|---|---|
| No API key in the `CredentialStore` | No request sent; deterministic steps run | `api_key_missing` |
| `AuthenticationError`, `PermissionDeniedError` | Stop requests; keep results | `api_key_rejected` |
| `RateLimitError` with `enforced_spend_limit_reached`, or HTTP 402 | Stop requests; keep results | `spend_limit_reached` |
| `RateLimitError`, `OverloadedError`, `InternalServerError`, `APITimeoutError`, `APIConnectionError` | Stop requests; keep results | `service_unavailable` |
| `BadRequestError` | Log the provider request ID; stop requests | `request_rejected` |
| `stop_reason` `max_tokens` | Split the chunk in half and send each half once; still-truncated items flagged | per-item `output_truncated` |
| `stop_reason` `refusal`, unparseable JSON, unknown category, unknown or missing `item_id`, confidence out of range | Affected items flagged; never defaulted | per-item `refusal` or `invalid_response` |

  The chunk split on `max_tokens` is a content-size rule, not a transport retry.
- **D5 Precedence.** Manual correction (exact item) -> learned rule (normalized description and merchant) -> date rules (E5) applied to the LLM attributes `targeted_child` and `event_hosting_candidate` from the cache or a request -> LLM category. Items decided by a manual correction or a learned rule are never sent. The LLM always assigns the best existing category, never a new one, and never "Other" by default.
- **D6 Exclusion.** A pure function evaluated before precedence: (1) the matched transaction holds a transfer (`holds_transfer`: bracketed category on the transaction or any split) -> `transfer`; (2) the transaction or any split category is in the income set (`QCategory.income_category` from the loaded category list when present) -> `income`; (3) the transaction amount is greater than zero and the item is not an E6 refund -> `income`; (4) an E6 refund linked to a returned item is never sent and takes the returned item's resolved category (`refund_inherited`); a refund whose returned item has no category is flagged `refund_unresolved`. The function returns an excluded reason or an `EligibleItem`, which only it constructs.
- **D7 Data boundary.** Permitted request content is exactly: item descriptions, merchant names, the category definition, per child an anonymous label (`child-N`), integer age at purchase, and gender from a closed set, plus the request-local opaque correlation token `item_id` (`i<n>`). A production guard `assert_within_data_boundary` runs inside the adapter before the SDK call: the top-level keyword set equals `{model, max_tokens, system, messages, output_config}`; `output_config` holds only `effort` and `format`; the system blocks equal the builder's instructions plus the serialized definition; `messages` is a single user message whose parsed JSON has only the key paths `groups[].merchant`, `groups[].children[].label|age|gender`, `groups[].items[].item_id|description`. Any other key or value form raises `DataBoundaryViolation` and nothing is sent. Tests: an allowlist test over the serialized request with sentinel values in excluded fields, a failure test per forbidden key, and a `hypothesis` property test; a wire-level transport test runs when `httpx2.MockTransport` is available, with the injected SDK-callable seam as the fallback.
- **D8 API key.** The key is read from the child-1 `CredentialStore`. A missing key yields status `api_key_missing`; deterministic steps still run; there is no crash and no prompt.
- **D9 Decision cache.** Keyed per E8 by normalized description, normalized merchant, and category-definition version; a version change invalidates. Refinement of E8 fields, not a contradiction: each entry also stores a hash of the anonymized children context, and the cached `targeted_child` and `event_hosting_candidate` are reused only when that hash matches; otherwise the item is requested again. Normalization is NFKC, casefold, whitespace collapse, and strip; the same function produces learned-rule keys.
- **D10 Learned rules.** A recorded manual correction creates or replaces a learned rule automatically; rules are listed and deletable. Auto-approval is out of scope (E8 names it a later setting).
- **D11 Flagging.** Closed set of flag reasons: `low_confidence` (confidence strictly below `categorization.confidence_threshold`, default 0.7, owner-tunable), `date_rule_review`, `refusal`, `invalid_response`, `output_truncated`, `refund_unresolved`, `run_stopped` (undecided after a stopping status or cancellation). An item decided by a date-rule category outcome is not flagged `low_confidence`.
- **D12 Sidecar.** Six additive methods (`categorize.run`, `categorize.results.list`, `categorize.correction.record`, `categorize.rules.list`, `categorize.rules.delete`, `categorize.cost.summary`) with the shapes in `## API / CLI Surface`; schemas, examples, and contract tests on the Python and TypeScript sides; `protocol_version` stays `1.0`; acceptance by membership. New modules `quicken_helper/sidecar/handlers_categorize.py` (`CATEGORIZE_HANDLERS`) and `quicken_helper/sidecar/payloads_categorize.py`; `quicken_helper/sidecar/payloads.py` does not grow.
- **D13 Storage.** E2 migrations registered by this child for the decision cache, learned rules, manual corrections, runs (usage and cost), and item results; repository class in `quicken_helper/categorization/`. Money and cost are `Decimal` in Python and decimal strings on the protocol.
- **D14 Renderer.** `desktop/renderer/categorize/` holds a learned-rules list (list and delete) and a cost display (per run and total), mounted in `desktop/renderer/app.tsx`, following the D6 layer rules. Decimal strings are rendered without floating-point arithmetic. The run action and per-item edits belong to child 6's review view (E9, E14).
- **D15 Dependency.** `anthropic = "^2.16.0"` under `[tool.poetry.dependencies]` with a regenerated `poetry.lock` (E13). The sidecar imports the SDK adapter at start through the production wiring in `quicken_helper/sidecar/__main__.py`, so `Desktop packaging smoke` exercises the frozen import.
- **D16 Reusable surface.** `CategorizerLlm` protocol, `AnthropicCategorizerLlm` adapter, and a classification-request builder parameterized by response schema and instructions, with the data-boundary guard applied to every request; consumed by child 8.

## Constraints & Risks

- Owner privacy rule: public repository; every fixture, example, test value, and evidence file is synthetic; the LLM data boundary (D7) is binding; the privacy scanner (`Privacy scan`) stays green.
- Exact decimal arithmetic for cost and amounts; binary floating point never holds money or cost, in Python or TypeScript.
- No network, temporary files, or real waits in tests; the SDK is reached only through `CategorizerLlm` (fake in tests) or an in-memory transport with `max_retries=0`.
- New runtime dependency `anthropic` brings `httpx2`, `pydantic`, `pydantic-core`, `jiter`, `anyio`; compiled extensions may be missed by PyInstaller. Mitigation: D15 import at sidecar start; add hidden imports to the packaging specification if the smoke job fails.
- Not verified: whether `httpx2` exposes `MockTransport`. Mitigation: the wire test is conditional; the injected SDK-callable seam covers the adapter otherwise.
- Shared edit points with sibling children (method lists, schema counts, handshake example, `methodNameRecord`, TypeScript method fixtures). Mitigation: membership assertions; rebase onto the integration branch and recompute counts before final QA.
- Upstream interfaces are assumed (`## Upstream Contract`); reconciliation may rename types.
- The confidence threshold default 0.7 and effort `high` are not validated against real data; both are settings the owner may tune after merge.
- File size: `payloads.py` (489 lines) and the contract test modules near 400 lines; new code goes in new modules, and fixtures move to helper modules if a test file approaches 500 lines.
- Cost figures reflect the provider price list of 2026-12-03; a price change requires a settings edit, not a code change.

## Implementation Strategy

- Implementation scope: new package `quicken_helper/categorization/`; sidecar handlers, payloads, dispatcher merge, services, and production wiring; six method schemas and their examples plus the handshake example; TypeScript method map and renderer view; dependency declaration; tests mirrored under `tests/categorization/`, `tests/sidecar/`, and `tests/desktop/`.
- New classes/functions (names proposed; reconciled with upstream at execution):
  - `quicken_helper/categorization/normalize.py`: `normalize_key`.
  - `quicken_helper/categorization/exclusion.py`: `ExclusionReason`, `EligibleItem`, `classify_item`.
  - `quicken_helper/categorization/settings.py`: `CategorizationSettings`, `PriceEntry`, section registration and validation.
  - `quicken_helper/categorization/costing.py`: `TokenUsage`, `compute_cost`.
  - `quicken_helper/categorization/boundary.py`: `DataBoundaryViolation`, `assert_within_data_boundary`.
  - `quicken_helper/categorization/request_builder.py`: `ClassificationRequestBuilder` (instructions and response schema parameters), `build_category_response_schema`, children-context hash.
  - `quicken_helper/categorization/llm_client.py`: `CategorizerLlm` protocol, `LlmResponse` and `LlmFailure` frozen dataclasses.
  - `quicken_helper/categorization/anthropic_adapter.py`: `AnthropicCategorizerLlm` (narrows SDK responses into the dataclasses; maps SDK exceptions to D4 statuses; no suppressions).
  - `quicken_helper/categorization/response_parser.py`: response validation and canonical-name mapping.
  - `quicken_helper/categorization/pipeline.py`: precedence and flagging.
  - `quicken_helper/categorization/service.py`: `CategorizationService` (run orchestration, chunking, progress, cancellation, usage aggregation).
  - `quicken_helper/categorization/repository.py` and `migrations.py`: `CategorizationRepository` and the E2 migrations.
  - `quicken_helper/sidecar/handlers_categorize.py`, `quicken_helper/sidecar/payloads_categorize.py`; edits to `dispatcher.py` (merge table, reword the method-count docstring), `context.py` (service fields with production defaults), `__main__.py` (wiring and adapter import).
  - `desktop/renderer/categorize/`: `categorizeApi.ts` (narrow port over `callMethod`), `LearnedRulesList.tsx`, `CostSummary.tsx`, `CategorizeView.tsx`; edit `desktop/renderer/app.tsx` and `desktop/shared/protocol/v1-methods.ts`.
- Dependency changes: add `anthropic = "^2.16.0"` (official Claude SDK required by E8 and E13); regenerate `poetry.lock`. No new TypeScript dependency.
- Logging/telemetry: module loggers in `service.py`, `anthropic_adapter.py`, and `handlers_categorize.py`; run summaries at `info`, stopping statuses at `warning`, rejected requests at `error` with the provider request ID; no request content or credential in any record.
- Rollout plan: no feature flag. Without an API key the categorizer runs deterministic steps only (`api_key_missing`). Nothing is exported to Quicken in this epic.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (README, .dev/active/... links)
- [ ] Telemetry/logging added or updated (if applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)

- [ ] Unit coverage of precedence, cache invalidation, learned rules, cost computation, and the request data boundary
- [ ] Contract tests for the new sidecar methods on the Python and TypeScript sides
- [ ] Fake LLM client scenarios: low confidence, missing key, rate limit, retry exhaustion

## Acceptance Criteria

### Precedence, exclusion, and flagging

- [ ] Precedence follows D5: `tests/categorization/test_pipeline.py` proves, for one item with a manual correction, a matching learned rule, a date-rule category outcome, and an LLM category, that each higher step wins over every lower step, and the fake `CategorizerLlm` records no call for items decided by a manual correction or a learned rule.
- [ ] Date rules consume LLM attributes: `tests/categorization/test_pipeline.py` proves that a date-rule category outcome replaces the LLM category with source `date_rule`, a review outcome keeps the LLM category and flags `date_rule_review`, and no decision keeps the LLM category, using a synthetic family profile and the `targeted_child` and `event_hosting_candidate` values from the fake response.
- [ ] A manual correction or learned rule whose category is absent from the active definition is not applied and the item continues to the next precedence step, proven in `tests/categorization/test_pipeline.py`.
- [ ] Exclusion follows D6: `tests/categorization/test_exclusion.py` covers a bracketed transfer category on the transaction, a transfer on a split, an income category from the income set, a positive non-refund inflow, and a linked refund, and `tests/categorization/test_pipeline.py` proves that no excluded item appears in any fake `CategorizerLlm` call.
- [ ] A linked refund takes the returned item's resolved category with source `refund_inherited`, and a refund whose returned item has no category is flagged `refund_unresolved`, proven in `tests/categorization/test_pipeline.py`.
- [ ] `EligibleItem` is constructed only by the exclusion function and the request builder accepts only `EligibleItem`; `tests/categorization/test_exclusion.py` proves that direct construction outside the exclusion function raises.
- [ ] Low-confidence flagging uses `categorization.confidence_threshold`: `tests/categorization/test_pipeline.py` proves that a confidence strictly below a non-default threshold is flagged `low_confidence` and a confidence equal to it is not.
- [ ] Response validation follows D2: `tests/categorization/test_response_parser.py` proves case-insensitive mapping to the canonical category name, and that an unknown category, an unknown or missing `item_id`, a confidence outside 0 to 1, unparseable JSON, and a refusal each flag the affected items (`invalid_response` or `refusal`) with category `null` and never a default category.

### Data boundary

- [ ] Allowlist test: `tests/categorization/test_boundary.py` builds a request from synthetic orders whose excluded fields hold sentinel values (amount, order identifier, payee, account, birth date, child name, purchase date), serializes the keyword arguments the fake SDK callable receives with sorted keys, asserts the set of key paths equals the D7 allowlist, and asserts that no sentinel text occurs in the serialized request.
- [ ] Failure test: `tests/categorization/test_boundary.py` adds a forbidden key (`amount`, `date`, `order_id`, `name`, `account`) at each payload level and at the top level and asserts that `DataBoundaryViolation` names the key and that the fake SDK callable records no call.
- [ ] Property test: a `hypothesis` test in `tests/categorization/test_boundary.py` proves that generated orders and synthetic profiles always yield key paths within the allowlist, `label` values matching `^child-[0-9]+$`, integer ages, and genders from the closed set.
- [ ] Wire-level test: when `httpx2.MockTransport` is available, `tests/categorization/test_anthropic_adapter.py` captures the HTTP request body of the real SDK client in memory and applies the allowlist to it; when it is not available, the plan records that fact and the adapter is covered through the injected SDK-callable seam.
- [ ] Children context: `tests/categorization/test_request_builder.py` proves that ages are computed at the order's purchase date, that a child not yet born at the purchase date is omitted, and that the purchase date, names, and birth dates are absent from the request.

### Model request, settings, and errors

- [x] Settings follow D1 and `## Inputs / Outputs`: `tests/categorization/test_settings.py` proves each `categorization.*` default (model `claude-fable-5-2` and the seeded price table as decimal strings) and that an invalid value is rejected on load.
- [ ] The model ID is read from settings: `tests/categorization/test_anthropic_adapter.py` proves that a non-default `categorization.model_id` reaches the SDK call unchanged.
- [ ] Request shape follows D2 and D3: `tests/categorization/test_request_builder.py` proves `output_config.format` is `json_schema` with a category enum equal to the active definition's names, `output_config.effort` and `max_tokens` come from settings, system block 1 carries `cache_control` ephemeral with the TTL from `categorization.cache_ttl`, and `tool_choice`, `tools`, `temperature`, `top_p`, and `top_k` are absent.
- [ ] Chunking: `tests/categorization/test_service.py` proves that with `items_per_request` set to 2, five eligible items produce three sequential fake calls in item order, and that the SDK client is constructed with `max_retries` and timeout from settings.
- [ ] Error-to-status mapping follows D4: `tests/categorization/test_anthropic_adapter.py` and `tests/categorization/test_service.py` prove, for each listed exception and for HTTP 402, the resulting run status, that results obtained before the failure are kept, that undecided items are flagged `run_stopped`, and that the categorizer issues no further call after a stopping status.
- [ ] A `max_tokens` stop reason splits the chunk in half and sends each half once, and items still truncated are flagged `output_truncated`, proven in `tests/categorization/test_service.py`.
- [ ] Missing API key: `tests/categorization/test_service.py` proves, with the in-memory `CredentialStore` fake holding no key, run status `api_key_missing`, no SDK call, no raised exception, and that manual corrections, learned rules, and cache hits with a matching children-context hash are still applied.
- [ ] Log records of a run contain neither request content nor the API key, proven with `caplog` in `tests/categorization/test_service.py` using sentinel values.

### Cost and usage

- [x] Cost follows D1: `tests/categorization/test_costing.py` proves the exact `Decimal` formula on synthetic usage, the TTL write price when `cache_creation` is absent, and tokens with cost `None` for a model absent from the price table; a `hypothesis` test proves the cost equals the sum of its per-category terms.
- [ ] Usage and cost are recorded per run and in total: `tests/categorization/test_repository.py` proves that run usage is persisted and read back with cost equal as `Decimal`, and `tests/sidecar/test_sidecar_handlers_categorize.py` proves that `categorize.cost.summary` returns per-run rows and a total whose cost is the exact sum of priced runs with `unpriced_run_count` counting unpriced runs.

### Cache, normalization, and learned rules

- [ ] Cache key follows E8 and D9: `tests/categorization/test_pipeline.py` proves that a cache hit makes no fake call and that a category-definition version change turns the same description and merchant into a miss that is requested again.
- [ ] Children-context refinement: `tests/categorization/test_pipeline.py` proves that a matching children-context hash reuses the cached attributes without a call and a differing hash causes a new request that replaces the entry.
- [ ] Normalization: `tests/categorization/test_normalize.py` proves NFKC, casefold, whitespace collapse, and strip on synthetic text, a `hypothesis` idempotence property, and that learned-rule keys and cache keys use the same function.
- [ ] Corrections become learned rules: `tests/categorization/test_repository.py` and `tests/sidecar/test_sidecar_handlers_categorize.py` prove that `categorize.correction.record` creates a rule, a second correction with the same key replaces it, `categorize.rules.list` returns it, `categorize.rules.delete` removes it, a later run no longer applies the deleted rule, and the manual correction still applies to its exact item.
- [ ] Correction validation: `tests/sidecar/test_sidecar_handlers_categorize.py` proves invalid params (-32602) for an unknown `item_ref`, a category absent from the active definition, and an excluded item, and for an unknown `rule_id` on delete.
- [ ] Storage follows D13: the migrations are registered through the child-1 registry, `tests/categorization/test_repository.py` round-trips every table on in-memory SQLite, and an integration-marked PostgreSQL test runs in CI only (pending integration CI).

### Sidecar protocol

- [ ] The handshake `methods` list contains `categorize.run`, `categorize.results.list`, `categorize.correction.record`, `categorize.rules.list`, `categorize.rules.delete`, and `categorize.cost.summary`, and `protocol_version` remains `1.0`, proven in `tests/sidecar/test_sidecar_dispatcher.py` by membership.
- [ ] `categorize.run` runs through `TaskRunner`: `tests/sidecar/test_sidecar_handlers_categorize.py` proves progress notifications, a finished result matching the `finished_result` schema, and that `task.cancel` between requests yields status `cancelled` with results so far kept.
- [ ] Each new method has a schema, request and response examples, and for `categorize.run` a finished example; `tests/sidecar/test_sidecar_contract.py` validates them and every new dispatcher message, and no existing method schema or example changes meaning.
- [ ] TypeScript side: `desktop/shared/protocol/v1-methods.ts` types each new method, and `tests/desktop/contracts/protocol-v1.contract.test.ts` holds a fixture per new method validated against its schema.
- [ ] Cost and price values on the protocol are decimal strings or `null`: the schemas type them as strings with the decimal pattern, and `tests/sidecar/test_sidecar_payloads_categorize.py` proves serialization without exponent or float conversion.
- [ ] Handlers live in `quicken_helper/sidecar/handlers_categorize.py` and readers in `quicken_helper/sidecar/payloads_categorize.py`, and the logical line count of `quicken_helper/sidecar/payloads.py` does not increase on the branch.

### Renderer

- [ ] Learned-rules list: `tests/desktop/renderer/categorize/LearnedRulesList.test.tsx` proves that rules from `categorize.rules.list` are rendered, that delete calls `categorize.rules.delete` and refreshes the list, and that a failed call shows an error message.
- [ ] Cost display: `tests/desktop/renderer/categorize/CostSummary.test.tsx` proves per-run and total costs are rendered verbatim from decimal strings, including a string with more significant digits than a binary float holds, and that `null` renders as "Unpriced"; no production file under `desktop/renderer/categorize/` converts a cost string with `Number`, `parseFloat`, or arithmetic.
- [ ] The categorize view is mounted in `desktop/renderer/app.tsx`, proven by the app test, and `npm run lint:arch` reports no layer violation.

### Dependency, reuse, and quality gates

- [ ] `pyproject.toml` declares `anthropic = "^2.16.0"`, `poetry check --lock` passes, and the sidecar imports `quicken_helper.categorization.anthropic_adapter` at start, so the CI job `Desktop packaging smoke` handshake succeeds with the frozen import (pending integration CI).
- [ ] Reusable surface follows D16: `tests/categorization/test_request_builder.py` builds a request with non-default instructions and a non-default response schema and proves that the guard still rejects a forbidden key and accepts the permitted payload.
- [ ] Every production file added or modified on the branch meets the `CLAUDE.md` line and branch coverage thresholds per file in Python and TypeScript, the Python and TypeScript toolchains of `CLAUDE.md` pass in a single clean pass, the CI job `Privacy scan` passes (pending integration CI), and no test uses network access, temporary files, or real waits.
