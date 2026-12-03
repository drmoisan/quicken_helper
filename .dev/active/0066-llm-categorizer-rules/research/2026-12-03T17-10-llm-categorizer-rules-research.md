# Research: llm-categorizer-rules (Issue #66, epic #62 child 5)

- Research path: `.dev/active/0066-llm-categorizer-rules/research/2026-12-03T17-10-llm-categorizer-rules-research.md`
- Branch: `feature/llm-categorizer-rules-66`
- Mode: preparation. Children 1, 2, and 3 are not on this branch; their interfaces are stated as assumptions in `## Assumed Upstream Interfaces`.
- Inputs read: `.dev/epics/all-in-one-helper/epic.md` (Owner Rules, E1 to E14), `.dev/active/0066-llm-categorizer-rules/issue.md`, `spec.md` (template draft), `.claude/skills/execution-environment/SKILL.md`.
- Privacy: every example in this file is synthetic. No content of the category definition is reproduced beyond element names and counts.

## 1. Claude Model Identifier and Pricing (Research Question 1)

Sources, all read on 2026-12-03 through WebFetch:

- Models overview: https://platform.claude.com/docs/en/about-claude/models/overview
- Pricing: https://platform.claude.com/docs/en/about-claude/pricing
- Claude Fable 5.2 page: https://platform.claude.com/docs/en/models/fable-5-2/overview

Verified facts:

- The models overview lists four current models: Claude Fable 5.2 (`claude-fable-5-2`), Claude Opus 5.5 (`claude-opus-5-5`), Claude Sonnet 5.5 (`claude-sonnet-5-5`), and Claude Haiku 5.5 (`claude-haiku-5-5`). Its guidance: start with Opus 5.5 for most workloads, and "Use Claude Fable 5.2 for demanding reasoning and long-horizon agentic work, or when your evals on Claude Opus 5.5 at higher effort still fall short." Claude Mythos 5.2 has the same capabilities but is "limited availability" (verified organizations only), so it is not available to an ordinary API key.
- The Fable 5.2 page states "Latest. Released November 9, 2026", status "Active (latest)", retirement "Not sooner than November 9, 2027".
- Every Claude model ID from the 4.6 generation on is a dateless pinned snapshot; the alias equals the ID.

Conclusion: the most capable Claude model generally available through the Messages API as of 2026-12-03 is **`claude-fable-5-2`**. This is the E8 default for the model-identifier setting.

Prices per million tokens (USD), Claude API first-party, global routing:

| Model ID | Input | 5m cache write | 1h cache write | Cache read (hit/refresh) | Output | Batch input | Batch output |
|---|---|---|---|---|---|---|---|
| `claude-fable-5-2` | 8 | 10 | 16 | 0.20 | 40 | 4 | 20 |
| `claude-opus-5-5` | 4 | 5 | 8 | 0.20 | 20 | 2 | 10 |
| `claude-sonnet-5-5` | 2 | 2.50 | 4 | 0.10 | 10 | 1 | 5 |
| `claude-haiku-5-5` (prompt up to 100,000 tokens) | 0.10 | 0.125 | 0.20 | 0.01 | 0.50 | 0.05 | 0.25 |

Pricing modifiers recorded from the pricing page:

- Batch API: 50% discount on input and output.
- Cache write multipliers: 1.25x base input (5-minute), 2x base input (1-hour). Cache read: 0.025x on Fable 5.2, 0.05x on Opus 5.5 and Sonnet 5.5, 0.1x elsewhere. The multipliers stack with the batch discount and data residency.
- `inference_geo: "us"` applies a 1.1x multiplier to every token category; the default global routing uses standard prices. The categorizer does not set `inference_geo`.
- Haiku 5.5 has a second price row for prompts over 100,000 tokens; the categorizer's prompts are far below that, so only the first row is relevant.
- Thinking: Fable 5.2 and Opus 5.5 have "Adaptive (always on)" thinking that "can't be turned off". Thinking counts toward `max_tokens` ("It's a hard limit on total output (thinking plus response text)", effort page), so thinking is billed as output tokens.

These figures become setting defaults (a price table keyed by model ID), not constants.

## 2. Structured Output (Research Question 2)

Sources: https://platform.claude.com/docs/en/build-with-claude/structured-outputs, https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools, https://platform.claude.com/docs/en/api/errors.

Candidates:

- **A. Tool use with forced `tool_choice`.** Verified as unusable for the default model. The define-tools page and the errors page (`### Forced tool use not supported`) state that Claude Fable 5.2, Mythos 5.2, Opus 5.5, Sonnet 5.5, Fable 5.1, and Mythos 5.1 return a 400 `invalid_request_error` with the message `tool_choice: type "tool" and "any" are not supported for this model.` The pricing page's tool-use system prompt table also leaves the `any, tool` column empty for Opus 5.5 and Sonnet 5.5.
- **B. JSON structured outputs (`output_config.format`).** Supported on every current model including `claude-fable-5-2` (feature metadata list), status stable, no beta header. The page states the documented fallback for models that reject forced tool use: "structured outputs when you need a response in a fixed JSON shape."

Request shape (Python SDK v2, `messages.create`):

```python
client.messages.create(
    model=model_id,
    max_tokens=max_tokens,
    system=[...],            # see section 3
    messages=[{"role": "user", "content": request_json_text}],
    output_config={
        "effort": effort,
        "format": {"type": "json_schema", "schema": RESPONSE_SCHEMA},
    },
)
```

The response text is the first `text` content block; it is parsed with `json.loads`. The SDK also offers `client.messages.parse(..., output_format=PydanticModel)`; the repository does not use Pydantic, so the raw-schema form keeps the wrapper free of Pydantic models.

Schema constraints that shape the response schema (structured-outputs page):

- Every object needs `"additionalProperties": false` and should list every property in `required` (optional parameters are limited to 24 per request and reorder the output).
- `enum` of strings is supported; `minimum`, `maximum`, `minLength`, `maxLength`, `oneOf`, `not`, recursion, and `minItems` other than 0 or 1 are not supported. Union-typed parameters are limited to 16; avoid `"type": ["string", "null"]`.
- Enum casing is not guaranteed ("Compare enum values case-insensitively").
- A property that asks for "thinking or step-by-step reasoning" can cause a `reasoning_extraction` refusal; ask for "a short explanation instead".
- `stop_reason: "refusal"` (HTTP 200, billed) and `stop_reason: "max_tokens"` can yield output that does not match the schema.
- Changing `output_config.format` invalidates the prompt cache for that thread; compiled grammars are cached for 24 hours.
- Fable 5.2: "Omit `temperature`, `top_p`, and `top_k`" (a 400 error otherwise).

Recommendation: **B, `output_config.format` with a JSON schema.** Rejected alternative: A returns 400 on the default model and on Opus 5.5 and Sonnet 5.5.

## 3. Prompt Caching (Research Question 3)

Source: https://platform.claude.com/docs/en/build-with-claude/prompt-caching.

- Minimum cacheable length: 512 tokens for Fable 5.2, Opus 5.5, Sonnet 5.5, and Haiku 5.5. "Any requests to cache fewer than this number of tokens are processed without caching, and no error is returned."
- TTL: 5 minutes by default; 1 hour with `"cache_control": {"type": "ephemeral", "ttl": "1h"}`; no beta header; `ephemeral` is the only type. A cache read refreshes the entry.
- Prefix order: `tools`, then `system`, then `messages`, up to and including the block with `cache_control`. Up to 4 breakpoints.
- Invalidation: changing tool definitions invalidates everything; changing `tool_choice`, the thinking configuration, or `output_config.effort` invalidates message blocks; changing `output_config.format` invalidates the cache (structured-outputs page). Effort and format must therefore stay constant within one run.
- Concurrency: "a cache entry only becomes available after the first response starts."
- Usage fields on the response `usage` object: `input_tokens` (tokens after the last breakpoint), `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`, and the object `cache_creation` with `ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens`, whose sum equals `cache_creation_input_tokens`. Total input is `cache_read_input_tokens + cache_creation_input_tokens + input_tokens`.

Cost formula (exact `Decimal`, prices per million tokens from the price-table setting):

```
cost = ( input_tokens                 * price.input
       + ephemeral_5m_input_tokens    * price.cache_write_5m
       + ephemeral_1h_input_tokens    * price.cache_write_1h
       + cache_read_input_tokens      * price.cache_read
       + output_tokens                * price.output ) / 1_000_000
```

When `cache_creation` is absent, `cache_creation_input_tokens` is charged at the write price of the TTL the request used. A model ID missing from the price table records the tokens and a cost of `null` ("unpriced"), never a guessed price.

Prompt layout: `system` is a list of two text blocks. Block 1 holds the fixed instructions and the serialized category definition and carries `cache_control` (`ttl` from a setting, default `5m`). The variable data (merchant, items, children context) is in the single user message after the breakpoint. Section 8 estimates the definition at several thousand tokens, well above the 512-token minimum.

## 4. Batching, Rate Limits, Retries, Timeouts, and Exceptions (Research Question 4)

Sources: https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python, https://platform.claude.com/docs/en/api/errors, https://platform.claude.com/docs/en/api/rate-limits, https://platform.claude.com/docs/en/build-with-claude/batch-processing.

Verified SDK behavior (`anthropic` 2.x):

- Retries: "By default, the SDK retries certain errors up to two times (three attempts in all). It retries connection errors, timeouts, 408 Request Timeout, 409 Conflict, 429 Too Many Requests, and 5xx server errors." It follows `x-should-retry` when present and waits "as long as the `retry-after` header says, or it uses a short exponential backoff." Configured by `Anthropic(max_retries=...)` or `client.with_options(max_retries=...)`.
- Timeouts: default 10 minutes; `timeout` accepts a float or an `httpx2.Timeout`; a timeout raises `APITimeoutError` and is retried. The SDK raises `ValueError` when a non-streaming request is expected to exceed about 10 minutes unless `stream=True` or an explicit `timeout` is set.
- The SDK's HTTP library is `httpx2` ("an API-compatible fork of `httpx`"); a client from the separate `httpx` package raises `TypeError`.
- Exception classes (Python tab of `## SDK error types`): `BadRequestError` 400, `AuthenticationError` 401, `PermissionDeniedError` 403, `NotFoundError` 404, `ConflictError` 409, `ContentTooLargeError` 413, `UnprocessableEntityError` 422, `RateLimitError` 429 (also catches `EnforcedSpendLimitReachedError`), `GatewayTimeoutError` 504, `OverloadedError` 529, `InternalServerError` every 5xx, `APIStatusError` every error response, `APITimeoutError` client timeout, `APIConnectionError` every connection failure, `APIError` the base. A 402 billing error has no class; it is an `APIStatusError` with `status_code` 402.
- Rate limits: RPM, ITPM, and OTPM per model; `cache_read_input_tokens` do not count toward ITPM. Start tier for Fable 5.2: 4,000 RPM, 500,000 ITPM, 100,000 OTPM. A 429 carries `retry-after` except the monthly spend-cap 429 (`error.details.error_code` `enforced_spend_limit_reached`), which "keeps failing until access resumes". Ramp limits (`ramp_limit_exceeded`) can return 429 under the limits after a sharp increase.
- Message Batches API: "most batches completing within 1 hour"; results available when complete or after 24 hours; batches can expire after 24 hours; results retained 29 days; not eligible for zero data retention.

Candidate batching approaches:

- **A. Several items per synchronous Messages request, requests sent sequentially.** Results arrive in seconds to minutes, cancellation is checked between requests, and progress maps to `TaskRunner` progress.
- **B. Message Batches API.** 50% cheaper but up to 24 hours of latency, an on-disk poll state across application restarts, and 29-day result retention on the provider side.

Recommendation: **A.** An on-demand desktop run needs results in the same session, and E6 sync volume (orders from 2025-01-01, one household) is small. Rejected: B, because a run may not finish within the session and adds a polling state machine for a cost saving that prompt caching already approaches on the cached prefix.

Concrete policy for the spec (all values are settings with these defaults):

| Setting | Default | Basis |
|---|---|---|
| `items_per_request` | 25 | Keeps one response small; one schema per request; the cached prefix is reused across requests. |
| Request concurrency | 1 (sequential) | The cache entry exists only after the first response starts; sequential requests also stay below ramp limits. |
| `max_retries` (SDK) | 2 | SDK default; honors `retry-after` and `x-should-retry`. |
| `request_timeout_seconds` | 300 | An explicit timeout also disables the SDK's 10-minute `ValueError` check. |
| `max_tokens` | 16000 | Hard limit on thinking plus response text. |
| `effort` | `high` | Vendor guidance for Fable 5.2: "Start with `high`"; step down only where evaluations show quality holds. |
| `cache_ttl` | `5m` | Sequential requests refresh the entry well within 5 minutes. |

Error handling per outcome (no prompt blocks processing, per the Owner Rules):

| Condition | Run behavior | Run status |
|---|---|---|
| No API key in the credential store | Deterministic steps (manual, rule, date rule needing no LLM attributes, cache) still run; no request is sent; remaining items stay uncategorized and flagged. | `api_key_missing` |
| `AuthenticationError`, `PermissionDeniedError` | Stop sending; keep results so far. | `api_key_rejected` |
| `RateLimitError` with `enforced_spend_limit_reached`, or HTTP 402 | Stop sending. | `spend_limit_reached` |
| `RateLimitError`, `OverloadedError`, `InternalServerError`, `APITimeoutError`, `APIConnectionError` after SDK retries | Stop sending; keep results so far. | `service_unavailable` |
| `BadRequestError` | Log with the request ID; stop. | `request_rejected` |
| `stop_reason` `max_tokens` | Split the chunk in half and retry each half once; items still unresolved are flagged. | per-item flag |
| `stop_reason` `refusal`, unparseable JSON, unknown category, unknown `item_id` | Affected items flagged for review; never defaulted. | per-item flag |

The SDK performs all transport retries; the categorizer adds no retry loop of its own, so no wait exists outside the SDK.

## 5. The `anthropic` Package and Dependency Fit (Research Question 5)

Sources: https://pypi.org/project/anthropic/ and https://github.com/anthropics/anthropic-sdk-python/blob/main/pyproject.toml (both read 2026-12-03).

- Latest release: `anthropic` 2.16.0, released 2026-12-01; `requires-python = ">= 3.10"`; classifiers 3.10 to 3.14. API version: SDK major 2 sends `anthropic-version: 2026-10-21`.
- Runtime dependencies: `httpx2>=2.0.0,<3`, `opentelemetry-api>=1.1.0,<2`, `pydantic>=1.10.0,<3`, `typing-extensions>=4.14,<5`, `anyio>=4.1.0,<5`, `sniffio>=1,<2`, `jiter>=0.4.0,<1`, `docstring-parser>=0.15,<1`.
- Repository fit (`pyproject.toml`, `poetry.lock`): `requires-python = ">=3.12"` and Pyright `pythonVersion = "3.12"`, so Python 3.11 is outside this repository's range; CI tests 3.13. The lock holds `typing-extensions` 4.15.0, which satisfies `>=4.14`. No `httpx`, `httpx2`, `pydantic`, `anyio`, or `jiter` entry exists in the lock, so no version conflict was found. Runtime dependencies today are `pandas`, `pyparsing`, and `openpyxl`.
- Declaration: `anthropic = "^2.16.0"` under `[tool.poetry.dependencies]` (E13), followed by `poetry lock`; the `Python 3.13 static` job runs `poetry check --lock`.
- Packaging risk: `pydantic-core` and `jiter` ship compiled extensions, and the frozen sidecar is built by PyInstaller in `Desktop packaging smoke`. The smoke check only performs a handshake, so a missing hidden import would surface only if the categorizer module is imported at sidecar start. Recommendation: the sidecar imports the SDK adapter at start (through the production service wiring in `quicken_helper/sidecar/__main__.py`), so the packaging smoke handshake exercises the import.
- Not verified: whether `httpx2` exposes `MockTransport` as `httpx` does. The test design in section 9 depends on it; the planner must confirm it after `poetry install` and fall back to the injected-callable seam otherwise.

## 6. Repository Survey (Research Question 6)

### Sidecar

- `quicken_helper/sidecar/dispatcher.py` (276 lines): `Dispatcher.__init__` builds `self._handlers` from the four control methods plus `**SESSION_HANDLERS` and `**MATCH_HANDLERS`; `method_names` returns the sorted keys; `_handshake` returns `{"protocol_version", "sidecar_version", "methods": self.method_names}`. `CONTROL_METHODS` are exempt from the busy gate (-32007). The module docstring says "16 D3 names" and must be reworded.
- `quicken_helper/sidecar/handlers_match.py` (275 lines): the pattern to follow. Handlers read params through `payloads.read_*`, check state synchronously (raising `RpcError`), and a long-running method returns `context.tasks.begin(operation)` where `operation(progress, token) -> JsonObject`. The module exports one table, `MATCH_HANDLERS: dict[str, Handler]`.
- `quicken_helper/sidecar/tasks.py` (413 lines): `TaskManager.begin`, `NotificationProgressReporter` (`start(total, label=)`, `advance(count)`), `error_for_exception` (SD8 mapping: `RpcError` as raised, `OSError` -32003, otherwise -32603).
- `quicken_helper/sidecar/context.py` (283 lines): `SidecarServices` (frozen dataclass of injected callables with production defaults), `SidecarState`, `HandlerContext(state, services, tasks)`, and the `Handler` type alias.
- `quicken_helper/sidecar/payloads.py` (489 lines): `invalid_param`, `read_no_params`, and the per-method readers. At 489 lines it is near the 500-line guidance tier; new readers belong in a new module.
- `quicken_helper/sidecar/framing.py`: error codes and `ERROR_NAMES`; no new D4 code is needed (run statuses are result data, not errors).

### Protocol contract

- `contracts/sidecar-protocol/v1/`: 3 root schemas (`common`, `envelope`, `errors`), 16 method schemas under `methods/`, 2 notification schemas, and examples named `<method>.request.json`, `<method>.response.json`, and for long-running methods `<method>.finished.json`. Each method schema has `$defs` `params`, `result`, `request`, `response`, and for long-running methods `finished_result` (and `finished`).
- `system.handshake.schema.json` types `methods` as an array of unique strings; it does not enumerate names. `examples/system.handshake.response.json` lists the 16 names and should be updated to keep the example accurate.

### Tests that pin the method set (each must change when a method is added)

| File | Symbol | What it pins |
|---|---|---|
| `tests/sidecar/sidecar_harness.py` | `D3_METHODS` | The sorted method list; comment "The 16 D3 request methods". |
| `tests/sidecar/test_sidecar_dispatcher.py` | handshake test | `result["methods"] == D3_METHODS`. |
| `tests/sidecar/test_sidecar_contract.py` | `LONG_RUNNING` | Methods that need `finished_result` and a `.finished.json` example. |
| `tests/sidecar/test_sidecar_contract.py` | `test_contract_completeness` | Expected example names equal the files exactly (`unexpected == set()`), and `len(rglob("*.schema.json")) == 21`. |
| `tests/sidecar/test_sidecar_contract.py` | `drive_all_methods`, `test_dispatcher_messages_validate` | Every method is sent once; `answered == set(D3_METHODS)`. The `Session` fakes must supply the categorizer services. |
| `desktop/shared/protocol/v1-methods.ts` | `MethodMap`, `methodNameRecord` | Compile-time completeness of method names. |
| `tests/desktop/shared/protocol/v1-methods.test.ts` | "METHOD_NAMES lists the sixteen v1 methods" | `toHaveLength(16)`. |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | `methodFixtures` (typed over every `MethodName`), "method map keys equal the method schema files", "renderer allowlist equals method map keys minus system methods" | A fixture per method; schema files equal `METHOD_NAMES`. |

Not affected: `desktop/shared/ipc/channels.ts` derives `RENDERER_METHOD_ALLOWLIST` from `METHOD_NAMES`, and `desktop/main/ipc-handlers.ts` gates on `isAllowedMethod`, so `desktop/main` and `desktop/preload` need no change for new non-`system.` methods.

### Renderer

- `desktop/renderer/app.tsx` mounts the status banner, `ConvertViewHost`, and `MergeView` inside `MergeApiProvider`. `desktop/renderer/merge/mergeApi.ts` holds the narrow-port pattern (`invoke`, `onNotification`, `status`) and `callMethod<M>` typed over `MethodMap`; `useSidecarTask.ts` tracks a task by `task.progress` and `task.finished`.
- E14 places this child's views beside the others; the pattern is a new folder `desktop/renderer/categorize/` with its own port module, a learned-rules list component, a cost summary component, and one mount in `app.tsx`. Every production file under `desktop/` is subject to the per-file Jest thresholds read from `CLAUDE.md`.

### Settings and logging

- No settings module exists on this branch; child 1 adds it (E3). Logging is `logging.getLogger(__name__)` per module (sidecar modules), with `quicken_helper/utilities/config_logging.py` for configuration.

### Files a new method set touches

Proposed method names (dotted, `categorize.` prefix, so the renderer allowlist includes them):

| Method | Kind | Params (synthetic shape) | Result |
|---|---|---|---|
| `categorize.run` | long-running | `{"transaction_ids"?: [string]}` (omitted: every matched, uncategorized item) | `{task_id}`; finished `{run_id, status, items_total, decided: {manual, rule, date_rule, cache, llm}, flagged, excluded: {transfer, income, refund_inherited}, usage: {input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens, cost}}` with `cost` a decimal string or `null` |
| `categorize.results.list` | sync | `{"transaction_id": string}` | per-item rows `{item_ref, description, category, source, confidence, flagged, flag_reason, rationale}` |
| `categorize.correction.record` | sync | `{"item_ref": string, "category": string}` | `{rule_id, category}` |
| `categorize.rules.list` | sync | `{}` | `{rules: [{rule_id, description_key, merchant_key, category, created_at}]}` |
| `categorize.rules.delete` | sync | `{"rule_id": string}` | `{deleted: true}` |
| `categorize.cost.summary` | sync | `{}` | `{runs: [...last N runs], total: {tokens..., cost}}` |

Files:

- New: `quicken_helper/sidecar/handlers_categorize.py` (`CATEGORIZE_HANDLERS`), `quicken_helper/sidecar/payloads_categorize.py` (readers and serializers).
- Edit: `quicken_helper/sidecar/dispatcher.py` (merge the table, docstring), `quicken_helper/sidecar/context.py` (categorizer service fields with production defaults), `quicken_helper/sidecar/__main__.py` (production wiring).
- New contract files: six `methods/categorize.*.schema.json` and thirteen examples (six request, six response, one `categorize.run.finished.json`); edit `examples/system.handshake.response.json`.
- Edit tests: the rows of the table above; new `tests/sidecar/test_sidecar_handlers_categorize.py` and `tests/sidecar/test_sidecar_payloads_categorize.py`.
- TypeScript: edit `desktop/shared/protocol/v1-methods.ts`; new `desktop/renderer/categorize/*` and mirrored tests under `tests/desktop/renderer/categorize/`; edit `desktop/renderer/app.tsx`.

Concurrency risk: children 1, 2, 3, 4, 7, and 8 also add methods (E12). `D3_METHODS`, the `== 21` schema count, the "sixteen" test, `methodNameRecord`, `drive_all_methods`, and the handshake example are shared edit points; whichever child merges later rebases onto the integration branch and recomputes counts. The spec should state acceptance by membership ("the handshake list contains the six `categorize.*` names") rather than by absolute totals, and the plan should derive the count assertions from the integration branch at execution time.

## 7. Transfers and Income in QIF (Research Question 7)

Verified repository representation:

- Transfers: `quicken_helper/controllers/transfer_guard.py` defines `is_transfer_category(category)` (stripped text starts with `[` and has `]` after at least one character, so `[Savings]` and `[Savings]/Class` are transfers) and `holds_transfer(txn)` (transaction category or any split category is a transfer). It is already used by `CategoryMatchSession` and the merge apply path.
- Income categories: the QIF category list (`!Type:Cat`) parses `I` to `QCategory.income_category` and `E` to `expense_category` (`qif_file_parser_emitter.py`); `QFile.categories` holds the list. A QIF export may or may not include the category list.
- Amount sign: `ITransaction.amount` is a `Decimal`; outflows are negative (the harness QIF fixture uses `T-12.50`). Splits (`ISplit`) carry `category`, `amount`, `memo`, `tag`.

Deterministic exclusion rule, evaluated before the precedence pipeline and enforced again by the request builder's input type:

1. The matched transaction `holds_transfer` -> excluded as `transfer`.
2. The transaction category or any split category is in the income set (names whose `QCategory.income_category` is true, from the loaded category list when present) -> excluded as `income`.
3. The transaction amount is greater than zero and the item is not an E6 refund -> excluded as `income` (an inflow that is not a linked refund).
4. The item is an E6 refund linked to a returned item -> not sent; it takes the returned item's resolved category (`refund_inherited`). A refund whose returned item has no category yet is flagged `refund_unresolved`.

Only items that pass all four checks can reach the LLM step. The builder accepts an `EligibleItem` type that only the exclusion function constructs, so a transfer or income item cannot be serialized by construction.

## 8. Category Definition Structure (Research Question 8)

Read for structure only from `.dev/epics/all-in-one-helper/inputs/categories-definition.xml`:

- Line 1: XML declaration (`version`, `encoding`). Line 2: an `xml-stylesheet` processing instruction (`type`, `href`).
- Root element `MECECategories`; children `Group` elements with attribute `name` only; each `Group` holds `Category` elements that are self-closing and carry `name`, `description`, and `rule`. Category `name` values have the form `<Group>: <Name>`. `rule` text refers to other categories in parentheses (E4's cross-reference validation).
- Counts: 18 `Group` elements and 82 `Category` elements (derivation in `## Numeric Derivation Evidence`).
- Size: not measured exactly (this agent has no shell). Category lines sampled are about 150 to 260 characters, so the file is estimated at 15,000 to 22,000 characters, roughly 4,000 to 7,000 tokens on the current tokenizer (the pricing page notes it produces about 30% more tokens than earlier tokenizers). Either bound is well above the 512-token minimum. The orchestrator can confirm with a character count before planning.

Serialization for the prompt: the categorizer serializes the active, validated definition (child 2) into a canonical text form, one line per category with `name`, `description`, and `rule`, in document order. The response schema's `category` property is a string `enum` of the active category names (82 values here); the enum changes only when the definition version changes, which already changes the cache key and the prompt prefix.

## 9. Data Boundary Test Design (Research Question 9)

Permitted content (Owner Rules, E8): item descriptions, merchant names, the category definition, and per child an anonymous label, age, and gender. Proposed request content, fully synthetic:

```json
{
  "groups": [
    {
      "merchant": "Example Retailer",
      "children": [{"label": "child-1", "age": 7, "gender": "female"}],
      "items": [{"item_id": "i1", "description": "Building blocks set"}]
    }
  ]
}
```

A group is one order (one purchase date), so ages are computed at that date by child 2's profile service and the date itself is never sent. `item_id` is a request-local opaque token (`i<n>`, regex `^i[0-9]+$`) used only to correlate the response; the spec must list it explicitly in the permitted set.

Response schema (all properties required, `additionalProperties: false`): `{"items": [{"item_id", "category" (enum), "confidence" (number, range checked locally), "targeted_child" (enum of the request's labels plus "none"), "event_hosting_candidate" (boolean), "explanation" (short string)}]}`. The property is named `explanation`, not reasoning, per the refusal guidance.

Production guard: `assert_within_data_boundary(request_kwargs)` runs inside the client wrapper before the SDK call. It checks that the top-level keyword set equals `{model, max_tokens, system, messages, output_config}` (no `metadata`, `user_id`, or other keys), that the system blocks equal the fixed instructions plus the serialized definition, and that the parsed user JSON has exactly the key paths `groups[].merchant`, `groups[].children[].label|age|gender`, `groups[].items[].item_id|description`, with `label` matching `^child-[0-9]+$`, `age` an integer, and `gender` from a closed set. Any other key raises `DataBoundaryViolation`; nothing is sent.

Tests:

1. Allowlist test: build a request from synthetic orders whose excluded fields hold sentinel values (amount `Decimal("-987.65")`, order identifier `ORDER-SENTINEL-1`, payee `PAYEE-SENTINEL`, account `ACCOUNT-SENTINEL`, birth date `2001-02-03`, child name `NAME-SENTINEL`, purchase date `2025-03-04`). Serialize the exact keyword arguments the fake SDK callable receives with `json.dumps(..., sort_keys=True)`, walk every key path, assert the set of paths equals the allowlist, and assert that no sentinel string (including `987.65` and both dates) occurs in the serialized text.
2. Failure test: feed the guard a payload with one extra key at each level (`amount`, `date`, `order_id`, `name`, `account`) and assert `DataBoundaryViolation` names the key and the fake SDK records no call.
3. Property test (`hypothesis`, already a dev dependency): generated orders and profiles always yield key paths within the allowlist.
4. Wire test (if `httpx2.MockTransport` is confirmed): construct the real `anthropic.Anthropic(api_key="test-key", max_retries=0, http_client=DefaultHttpxClient(transport=MockTransport(handler)))`, capture the request body bytes in memory, and apply the same allowlist to the actual HTTP body. The same transport returns canned 401, 429, 529, and 200 responses to verify the exception-to-status mapping with no network, no waits (`max_retries=0`), and no temporary files.

## Assumed Upstream Interfaces

Children 1, 2, and 3 are prepared concurrently; their code is not on this branch. The categorizer depends only on the following assumed surface; the planner reconciles names with the merged children before execution.

| Child | Assumed interface | Derived from |
|---|---|---|
| 1 | `CredentialStore` protocol with `get(name: str) -> str \| None` and `set(name, value)`; an in-memory fake for tests; the Claude key stored under one fixed credential name. | E3 |
| 1 | Typed settings accessors that let a child register its own section with defaults and validation (the categorizer section of section 4 plus `model_id`, `price_table`, `confidence_threshold`). | E3 |
| 1 | A storage interface (SQLAlchemy 2.x Core, SQLite and PostgreSQL engines) with ordered, versioned migrations that each child registers, money as `Decimal`, and an in-memory SQLite engine for unit tests. | E2 |
| 2 | `CategoryDefinition` loader returning the active validated definition with ordered categories (`name`, `description`, `rule`, group) and a `version` (content hash). | E4 |
| 2 | `FamilyProfile` with per-child anonymous label, gender, and birth date, plus `age_at(label, purchase_date) -> int`. | E4 |
| 2 | Pure date-rule engine: `evaluate(purchase_date, profile, attributes) -> DateRuleOutcome` where attributes are the targeted child label or none and the event-hosting flag, and the outcome is a category, a review flag, or no decision. | E5 |
| 3 | `Order`, `OrderItem` (description, quantity, unit price, line total, item tax, returned flag), refunds linked to the returned item, retailer name, order date. | E6 |
| 3 | Persisted matches from order charges to Quicken transactions (QIF `ITransaction`), with stable local identifiers for transactions and items usable across the sidecar protocol. | E6 |

Proposed own surface (child 5, E1 `quicken_helper/categorization/`): `exclusion.py` (section 7), `normalize.py` (cache and rule keys), `pipeline.py` (precedence), `request_builder.py` and `boundary.py` (section 9), `llm_client.py` (protocol `CategorizerLlm` and the SDK adapter), `fake_llm.py` is test-side under `tests/categorization/`, `costing.py` (section 3 formula), `repository.py` (E2 tables: decisions cache, learned rules, manual corrections, runs with usage and cost, item results). Child 8 reuses `llm_client.py` and `request_builder.py` (issue).

## Recommendations

1. Model setting default `claude-fable-5-2`; price-table setting seeded with the four current models in section 1, prices as decimal strings per million tokens; an unknown model is allowed and records cost `null`.
2. Structured output through `output_config.format` (`json_schema`); never `tool_choice` `any` or `tool`; omit `temperature`, `top_p`, `top_k`; validate the parsed response locally (category in the active definition, case-insensitive match mapped to the canonical name, `item_id` from the request, confidence in 0 to 1).
3. Prompt caching on system block 1 (instructions plus definition), `cache_control` `ephemeral`, TTL setting default `5m`; effort and format constant within a run; the first request is sent alone, then the rest sequentially.
4. Synchronous Messages API, 25 items per request, concurrency 1, SDK `max_retries` 2, timeout 300 s, `max_tokens` 16000, effort `high`; error-to-status mapping as tabled in section 4; Message Batches API not used.
5. Dependency `anthropic = "^2.16.0"` (Python >= 3.10; repository >= 3.12); no lock conflict found; the sidecar imports the adapter at start so packaging smoke covers the frozen import.
6. Precedence: manual correction (exact item) -> learned rule (normalized description plus merchant) -> LLM attributes (cache or request) -> date rule outcome -> LLM category. Date rules sit above the LLM category but consume the LLM's `targeted_child` and `event_hosting_candidate`; an item decided by steps 1 or 2 is not sent.
7. Decision cache key per E8 (normalized description, normalized merchant, definition version). Open question for the spec: `targeted_child` depends on the children context (ages at the purchase date), which E8's key omits. Recommended refinement: store a hash of the anonymized children context with each cached decision and reuse the cached `targeted_child` only when the hash matches; the category reuse follows E8 unchanged. If adopted, the epic narrative E8 is updated in the same change.
8. Normalization: Unicode NFKC, casefold, collapse whitespace, strip; the same function produces learned-rule keys.
9. Flagging: confidence below the threshold setting (proposed starting value 0.7, unvalidated and owner-tunable), a date-rule review outcome, refusal, unparseable output, unknown category, `refund_unresolved`, and every status in section 4 that leaves items undecided. Every decision in the first batches is visible (E8).
10. Exclusion rule of section 7, implemented as a pure function returning an excluded reason or an `EligibleItem`.
11. Data boundary: production guard plus the four tests of section 9; the spec lists `item_id` explicitly as a permitted correlation token.
12. Six additive methods as tabled in section 6, `protocol_version` unchanged; acceptance stated by membership, not totals.
13. Renderer: `desktop/renderer/categorize/` with a learned-rules list (list, delete) and a cost display (per run and total, decimal strings rendered without floating-point arithmetic).

## Automation Feasibility

- Every orchestration step (planning, implementation, toolchain, contract tests, CI) is automatable. No unit, contract, or CI test calls the Claude API: the SDK is reached only through the `CategorizerLlm` protocol (fake in tests) or through an in-memory transport.
- The only human interaction is at application runtime: the end user enters the Claude API key, which the application stores through `CredentialStore`. A missing key yields the `api_key_missing` status, not a prompt.
- No orchestration step needs a human. Two items need an orchestrator (not a human) action because this agent has no shell: confirming the category definition's character count, and confirming `httpx2.MockTransport` after `poetry install`. Tuning effort and the confidence threshold against real data is optional owner work after merge and does not block the feature.

## Numeric Derivation Evidence

These counts describe the current tree. Because sibling children add methods concurrently, the spec should not assert absolute totals; the counts are recorded to support the shared-edit-point analysis in section 6.

### Claim N1: current v1 request methods = 16

- Complete Family: every request method served by the sidecar dispatcher and declared in `contracts/sidecar-protocol/v1/methods/`.
- Exhaustive Search Scope: `tests/sidecar/sidecar_harness.py` and `contracts/sidecar-protocol/v1/methods/` (whole folder).
- Inclusion Rules: a request method name (dotted), including control methods.
- Exclusion Rules: notifications (`task.progress`, `task.finished`); root schemas.
- Primary Search Strategy or Query Expression: read the `D3_METHODS` list literal in `tests/sidecar/sidecar_harness.py`.
- Primary Member Set: convert.run, match.categories.list, match.categories.pair, match.categories.run, match.categories.unpair, match.transactions.list, match.transactions.pair, match.transactions.run, match.transactions.unpair, session.load_excel, session.load_qif, session.save, system.handshake, system.ping, system.shutdown, task.cancel.
- Primary Count: 16.
- Cross-check Search Strategy or Query Expression: Glob `contracts/sidecar-protocol/v1/methods/*.schema.json`, names with `.schema.json` removed.
- Cross-check Member Set: convert.run, match.categories.list, match.categories.pair, match.categories.run, match.categories.unpair, match.transactions.list, match.transactions.pair, match.transactions.run, match.transactions.unpair, session.load_excel, session.load_qif, session.save, system.handshake, system.ping, system.shutdown, task.cancel.
- Cross-check Count: 16.
- Member-set Comparison: identical after normalization (sorted names); no member missing on either side. A third source, `methodNameRecord` in `desktop/shared/protocol/v1-methods.ts`, lists the same 16 keys.

### Claim N2: current schema files under `contracts/sidecar-protocol/v1/` = 21

- Complete Family: every `*.schema.json` file under the contract root, recursively.
- Exhaustive Search Scope: `contracts/sidecar-protocol/v1/` and all subfolders.
- Inclusion Rules: file name ends in `.schema.json`.
- Exclusion Rules: example `.json` files.
- Primary Search Strategy or Query Expression: Glob `contracts/sidecar-protocol/v1/**` and filter to `.schema.json`.
- Primary Member Set: common, envelope, errors (root); the 16 method schemas of N1 (methods); task.finished, task.progress (notifications).
- Primary Count: 21.
- Cross-check Search Strategy or Query Expression: composition from independent sources: the N1 cross-check set (16 method schema files), the `NOTIFICATIONS` constant in `tests/sidecar/test_sidecar_contract.py` (`task.finished`, `task.progress`, each required as a schema file by `test_contract_completeness`), and the root schemas referenced as `$ref` targets or listed by the TypeScript `schemaFiles` root filter (`common`, `envelope`, `errors`).
- Cross-check Member Set: 3 root + 16 methods + 2 notifications, the same names as the primary set.
- Cross-check Count: 21.
- Member-set Comparison: identical; agrees with the assertion `len(list(CONTRACT_ROOT.rglob("*.schema.json"))) == 21`. Adding the six proposed methods without sibling changes gives 27.

### Claim N3: category definition elements = 18 `Group`, 82 `Category`

- Complete Family: element start tags in `.dev/epics/all-in-one-helper/inputs/categories-definition.xml`.
- Exhaustive Search Scope: the whole file.
- Inclusion Rules: `Group` and `Category` start tags.
- Exclusion Rules: the root `MECECategories`, the XML declaration, the stylesheet processing instruction, closing tags.
- Primary Search Strategy or Query Expression: Grep count of `<Group\b` and of `<Category\b`.
- Primary Member Set: `Group` tags on 18 distinct lines; `Category` tags on 82 distinct lines.
- Primary Count: 18 and 82.
- Cross-check Search Strategy or Query Expression: Grep `-o` of `<[A-Za-z]+[ >/]` listing every element start tag with its line, counted by name; and the total-tag subtraction (Grep count of `<[A-Za-z]+` = 101, minus 1 root, minus Groups).
- Cross-check Member Set: Group lines 4, 10, 16, 21, 28, 35, 48, 51, 56, 64, 67, 73, 82, 90, 96, 99, 109, 115; every other listed start tag except line 3 (root) is `Category`.
- Cross-check Count: 18 Groups; 101 - 1 - 18 = 82 Categories.
- Member-set Comparison: both strategies give 18 and 82. These counts describe the epic input only; the working copy is user-editable, so no acceptance criterion should depend on them.

## Pre-Mortem

- Review checklists: a reviewer finds a `# type: ignore` or `Any` leak around the SDK's response objects, or a missing docstring or loop intent comment. Mitigation: the SDK adapter narrows responses into the repository's own frozen dataclasses (usage, text, stop reason) in one module, with no suppression; plan tasks cite the commenting policy.
- Coverage: the SDK adapter module is under the per-file 85% line and 75% branch floors and cannot reach the network in tests. Mitigation: test it through an in-memory transport (section 9) or an injected callable; keep the adapter thin; every new TypeScript file under `desktop/renderer/categorize/` gets its tests in the same task.
- Mirror parity: not applicable to harness bundles (no `.claude`, `.agents`, or `.codex` file changes). The applicable parity is protocol parity: every new method needs the schema, the examples, `MethodMap`, `methodNameRecord`, `D3_METHODS`, `LONG_RUNNING`, `drive_all_methods`, the TypeScript `methodFixtures`, and the handshake example updated in one task, because the contract tests on both sides fail on any partial update.
- File size: `quicken_helper/sidecar/payloads.py` is at 489 lines and `tasks.py` at 413; adding readers there crosses the 500-line guidance. Mitigation: new `payloads_categorize.py` and `handlers_categorize.py`; `tests/sidecar/test_sidecar_contract.py` (394 lines) and `protocol-v1.contract.test.ts` (406 lines) grow with each sibling, so per-method fixtures go in new helper modules if either approaches 500.
- Test isolation: tests use in-memory SQLite, the in-memory credential fake, fixed clocks, and no temporary files or waits; SDK retries are disabled (`max_retries=0`) in transport tests so no backoff sleep runs. The fake LLM records calls per instance, never in module state, so parallel `pytest -n auto` workers stay independent.
- CI-only behavior: `poetry check --lock` fails if `poetry.lock` is not regenerated with `anthropic`; the frozen sidecar in `Desktop packaging smoke` may miss compiled modules of `pydantic-core` or `jiter` unless the adapter is imported at sidecar start; concurrent siblings change the shared method lists, so a branch green locally fails after integration until counts are recomputed. Mitigation: regenerate the lock in the dependency task, import at start, and rebase onto the integration branch before final QA.
- Evidence: the privacy scanner (`scripts/privacy/`, CI `Privacy scan`) flags realistic names, amounts, or identifiers in fixtures, examples, and evidence. Mitigation: synthetic sentinels only (section 9), examples with placeholder merchants and descriptions, evidence files with no absolute paths or host names, under `<FEATURE>/evidence/<kind>/`.
