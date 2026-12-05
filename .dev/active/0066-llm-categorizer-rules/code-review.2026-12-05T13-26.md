# Code Review: LLM Categorizer and Learned Rules (#66)

---

**Review Date:** 2026-12-05
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0066-llm-categorizer-rules`
**Base Branch:** `origin/epic/all-in-one-helper-integration` at merge base `2ce2fb6e4486ac82b6dbc0833969aa880a40643d`
**Head Branch:** `feature/llm-categorizer-rules-66-exec` at `ab19457ea84f71ec50677e4ba57713d85ad68c2b`
**Review Type:** First full review (epic #62 child 5, fast mode, `child_ci: integration_only`; no pull request and no workflow run)

---

## Executive Summary

The branch adds epic #62 child 5. `git diff 2ce2fb6...ab19457` lists 168 files, 16035 insertions, and 171 deletions: 19 new and 5 modified Python production files, 4 new and 2 modified TypeScript production files, 19 new and 4 modified contract JSON files, the `anthropic` dependency with its lock file, and tests, evidence, and agent-memory notes.

The reviewer read the production modules of the run path in full (`service.py`, `request_round.py`, `pipeline.py`, `exclusion.py`, `matched_items.py`, `boundary.py`, `request_builder.py`, `response_parser.py`, `anthropic_adapter.py`, `costing.py`, `settings.py`, `repository.py`, `handlers_categorize.py`), the diffs of the five modified Python files and of `app.tsx` and `jest.config.cjs`, the three renderer components and the port, and the contract diffs. The static toolchains were re-run on the head and pass. The code is typed, documented, and separated into pure and I/O modules, and the data-boundary guard runs both when a request is built and immediately before the SDK call.

No Blocker. One Major observation concerns behavior that follows the spec text but limits a later run; it needs a decision in the epic, not a change on this branch. The remaining findings are Minor, Nit, or Info.

**Top 3 risks:**
1. The frozen sidecar has not been built with `anthropic` and its compiled dependencies (`pydantic-core`, `jiter`); `Desktop packaging smoke` runs on the integration branch only.
2. The categorization migration and the cost column (`ExactDecimal(38, 18)`) have not run on PostgreSQL; the integration lane runs in CI only.
3. An item whose stored result is a `run_stopped` flag is not selected by a later run without `transaction_ids` (Major finding below); child 6 owns the run action and must account for it.

**PR readiness recommendation:** **Ready** — no blocking finding.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Major | `quicken_helper/categorization/service.py`, `repository.py` | `CategorizationService._select`; `CategorizationRepository.item_refs_without_result` | Non-blocking. A run without `transaction_ids` selects only items with no stored result for the active definition version. A run that ends with `api_key_missing`, `api_key_rejected`, `spend_limit_reached`, `service_unavailable`, `request_rejected`, or `cancelled` stores a result with flag `run_stopped` and no category for every undecided item. After the owner stores a key or the service recovers, a second run without `transaction_ids` selects none of those items; they stay undecided until a caller lists their transactions. The implementation matches the field rule of `spec.md` (`## API / CLI Surface`) and the test `test_run_without_transaction_ids_selects_only_items_without_stored_result`, so it is not an acceptance-criteria failure. | Decide in the epic: either child 6 always passes `transaction_ids` for flagged transactions, or the selection rule treats a stored `run_stopped` (and `refusal`, `invalid_response`, `output_truncated`) result as "no result". The second option changes the spec field rule and needs a spec edit. | The user-story scenario "No API key configured" ends with flagged items; the natural next step (store a key, run again) does nothing under the current rule. | `service.py` lines 226-236; `repository.py` lines 413-429; `spec.md` line 100 |
| Minor | `CLAUDE.md`, `docs/README.md` | `## Architecture`; desktop view list | Non-blocking. Neither document names the `categorization` package or the Categorize view; the Definition of Done item "Docs updated" of `spec.md` is unchecked and the plan has no documentation task. The `categories` package of child #67 is also absent from `CLAUDE.md`. | Add the package entries and the view line on the integration branch (or in a short follow-up on this branch) and check the item. | `CLAUDE.md` is the architecture description agents read first; the README view list is user-facing. | `CLAUDE.md` lines 32-45; `docs/README.md` lines 21-25; `self-review.2026-12-05T13-09.md` row 2.6 |
| Minor | `quicken_helper/sidecar/handlers_categorize.py`, `quicken_helper/categorization/exclusion.py` | `handle_run` (`RunInputs(...)` without `income_categories`); `handle_correction_record` (`classify_item(..., frozenset())`); `income_category_names` | Non-blocking. The sidecar never supplies the income set, so D6 rule 2 (an income category on the transaction or a split) never fires in the application; `income_category_names` is called by tests only. Rule 3 (a positive amount that is not a refund) still excludes inflows. The spec states the set is used "when present", and the reconciliation table records that `DataSession` holds no QIF category list, so this is a recorded limitation, not a deviation. | When a later child keeps the QIF category list in the session, pass `income_category_names(...)` in both handlers; until then, state the limitation in the spec or remove the unused helper. | An income-categorized outflow matched to an order would be sent as an ordinary item; the payload still holds only permitted fields. | `handlers_categorize.py` lines 217 and 294; `upstream-reconciliation.2026-12-05T09-15.md` row "Transfer and income tests" |
| Minor | `quicken_helper/categorization/service.py` | `run`, between `start_run` and `finish_run` | Non-blocking. When an exception leaves `run` after `start_run` (`DataBoundaryViolation`, a storage outage during a cache write or `save_item_results`), the run row stays without `finished_at`. `cost_summary` lists finished runs only, so tokens of requests already answered in that run are absent from the totals. | Finish the run record in a `finally` path with a failure status and the usage collected so far, or record usage per request. | "Usage and cost are recorded per run and in total" should hold for requests that were billed. | `service.py` lines 302-364; `repository.py` lines 327-331 |
| Minor | `quicken_helper/sidecar/handlers_categorize.py` | `handle_correction_record` | Non-blocking. Recording a correction does not update the stored item result; `categorize.results.list` returns the earlier category and source until a run evaluates that transaction again. | Child 6, which records per-item edits, should re-run the transaction or the handler should upsert the item result with source `manual`. | The review view of child 6 will read results after an edit. | `handlers_categorize.py` lines 275-306 |
| Minor | `quicken_helper/categorization/boundary.py` | `assert_within_data_boundary` | Non-blocking. The guard checks the key set of `output_config` but not the value of `effort` or the content of `format`. The response schema is produced by a caller-supplied factory (D16), so text placed in a schema by a future classifier would not be inspected. The current factory emits category names and child labels only. | When child 8 adds a second schema factory, restrict `format` to `{"type": "json_schema", "schema": <object>}` and document that schema content must come from the definition and labels only. | D7 states the top-level and `output_config` key rules only; this is a hardening note. | `boundary.py` lines 305-306; `request_builder.py` lines 345-351 |
| Minor | `quicken_helper/settings/model.py`, `validation.py` | imports of `quicken_helper.categorization.settings` | Non-blocking. The foundation `settings` package now imports from the feature package `categorization` (the section type and its parser live there). `categorization/settings.py` imports the standard library only and documents the constraint, so there is no cycle today. | Keep `categorization/settings.py` free of package imports; consider a registration hook in `settings` if another child needs the same pattern. | A later import added to `categorization/settings.py` could create an import cycle with `credentials` or `settings`. | `settings/model.py` line 20; `categorization/settings.py` lines 9-12 |
| Minor | `tests/` (suite configuration) | no root data-directory guard | Carried from the #64 reviews: no suite-level guard keeps unit tests away from the host data directory. This branch adds a third lazily built default (`default_categorization_service`) that reaches `default_foundation()`. | Add an autouse session fixture that sets `QUICKEN_HELPER_DATA_DIR` to a synthetic path; track as an epic follow-up. | A guard turns an isolation regression into a test failure. | `sidecar/context.py` lines 251-278 |
| Nit | `quicken_helper/categorization/pipeline.py` | `resolve_items`, first pass | Two pending items with the same normalized description and merchant in one run are both sent; the second could reuse the first decision. | Deduplicate pending items by cache key within a run. | Token cost only; results are correct. | `pipeline.py` lines 408-416 |
| Nit | `quicken_helper/categorization/service.py` | `run` | A run with no selected item still writes a run row, and a run of an unpriced model with zero requests is counted in `unpriced_run_count`. | Skip the run record, or price a zero-usage run as `0`, when no request is sent. | The cost summary lists rows without usage. | `service.py` lines 301-302, 354-356 |
| Info | `tests/categorization/` | test module names | The spec names `tests/categorization/test_pipeline.py`; the tests are in `test_categorization_pipeline.py` and `test_categorization_pipeline_cache.py` (base-name collision with `tests/controllers/test_pipeline.py`), and the correction, rule, and cost handler tests are in `test_sidecar_handlers_categorize_rules.py`. Both are recorded deviations. | None. | The named behaviors are proven by the same tests. | `upstream-reconciliation.2026-12-05T09-15.md`; `deviation-test-split.2026-12-05T12-54.md` |
| Info | `quicken_helper/categorization/settings.py` | `CATEGORIZATION_KEYS` | The settings key is `categorization.model` (`string` or `null`; `null` selects `claude-fable-5-2`), not `categorization.model_id` as the spec table names it. The merged upstream name governs under the spec's Upstream Contract; existing settings files stay valid. The default of `confidence_threshold` changes from `0.80` to `0.7` as the spec states. | None. | Recorded reconciliation. | `upstream-reconciliation.2026-12-05T09-15.md` line 16 |
| Info | `quicken_helper/categorization/request_round.py` | `_request_groups` | Consecutive items of two orders with the same merchant and purchase date are merged into one request group. The children context is identical for both, so the payload and the hashes are unaffected. | None. | Differs in wording from "a request group is one order" without a behavior difference. | `request_round.py` lines 83-109 |
| Warning | `desktop/shared/protocol/v1-methods.ts` | whole file | 750 logical lines (615 at the merge base): at or above the 700-line advisory tier. | Split the method map by method family (for example one type module per `categorize.*`, `orders.*`, `categories.*` group re-exported from `v1-methods.ts`) before the next child adds methods. | The next children add methods to the same file and would pass 800 lines. | reviewer logical line count |

No Blocker. One Major finding, non-blocking: the behavior matches the spec text and its test, and the correction is a spec decision for the epic.

---

## Implementation Audit

### Python implementation audit

#### What changed well

- The data boundary is enforced twice: `ClassificationRequestBuilder.build` runs `assert_within_data_boundary` on the request it produces, and `guarded_send` runs it again on the keyword arguments the adapter passes to the SDK, including the model ID the adapter sets. A violation raises before any network call, and its message names the key path and the rule, never a value.
- `EligibleItem` can be constructed only with a module-private token, and `RequestGroup.__post_init__` rejects any other type, so an excluded item or refund cannot reach a request through the typed path.
- `resolve_items` is pure: the cache read and the model resolver are injected callables, and `RequestRound` is the only writer of the decision cache and writes validated results only.
- The adapter is the single module that imports `anthropic`; SDK objects are narrowed to `LlmResponse` and `LlmFailure` and SDK errors are mapped by type and status code, with no retry loop of its own.
- Cost arithmetic is `Decimal` end to end; the response parser decodes JSON floats with `parse_float=Decimal` and rejects `NaN` and `Infinity`.
- `SidecarServices.categorization` returns a new service per call over lazy accessors, so a `settings.update` that changes the storage engine or the `categorization` section is applied on the next request without an invalidation step. The reviewer checked this path specifically because the #64 review found a stale cached backend.

#### Typing and API notes

- Pyright strict reports 0 errors. No `Any` in the new production modules. `cast` appears where a decoded JSON value has been narrowed by an `isinstance` check and where the adapter states SDK parameter types of guard-validated values; each use has a comment or docstring that states why.
- `CategorizationSettings` gains seven fields with defaults; `model` and `confidence_threshold` keep their names, so existing settings files and callers stay valid. `CategorizationSettings` remains importable from `quicken_helper.settings.model`.
- The `settings.get` result schema now requires all nine `categorization` keys. The sidecar always emits them, and the TypeScript settings type was updated in the same change.

#### Error handling and logging

- Provider failures become run statuses; a missing or unreadable credential store gives `api_key_missing`; handler errors are mapped to -32002, -32003, and -32602 with identifiers only. No broad `except`.
- Log records hold run identifiers, counts, statuses, rule and correction identifiers, and the provider request ID. The reviewer found no record that holds a description, a category name, profile data, or the key.
- The finish record is logged at WARNING for the four provider-failure statuses and at INFO for `completed`, `cancelled`, and `api_key_missing`. The spec says "stopping statuses at `warning`"; the executor recorded its reading of that term in the self-review. The reading is reasonable; the owner may direct a different one.

### TypeScript implementation audit

#### What changed well

- `categorizeApi.ts` is a narrow port over the typed client; `settle` maps a rejected invocation to an `InvokeOutcome` error so that components handle one result shape.
- `CostSummary.tsx` renders cost strings verbatim through `costText`, and a source-scan test fails when a production file under `desktop/renderer/categorize/` applies `Number`, `parseFloat`, or arithmetic to a cost.
- The four new files have explicit per-file threshold entries in `jest.config.cjs`.

#### Type safety and maintainability

- No `any`, no suppression, no new dependency; ESLint strict-type-checked and tsc report 0 findings. The new files use PascalCase and camelCase names, consistent with the existing renderer view folders.

#### Error handling and logging

- A failed list, delete, or summary call shows a `role="alert"` message and keeps the state already shown.

---

## Test Quality Audit

### Reviewed test and QA artifacts

- `tests/categorization/test_boundary.py`, `test_anthropic_adapter.py`, `test_service.py`, `test_service_selection.py`, `test_categorization_pipeline.py`, `test_categorization_pipeline_cache.py`, `test_repository.py`, `test_exclusion.py` (names and structure; named acceptance tests located by `grep`).
- Diffs of `tests/settings/`, `tests/storage/`, and `tests/sidecar/test_sidecar_main.py`.
- `.dev/active/0066-llm-categorizer-rules/evidence/qa-gates/final-qc-python-static.2026-12-05T12-59.md`, `final-qc-typescript-static.2026-12-05T12-59.md`, `final-qc-pytest.2026-12-05T13-00.md`, `final-qc-jest.2026-12-05T13-03.md`, `coverage-per-file.2026-12-05T13-06.md`, `scope-check.2026-12-05T13-06.md`, `privacy-scan.2026-12-05T13-12.md`, `self-review.2026-12-05T13-09.md`; `evidence/other/ac-verification.2026-12-05T13-06.md`, `deviation-test-split.2026-12-05T12-54.md`, `upstream-reconciliation.2026-12-05T09-15.md`.

### Quality assessment prompts

- **Determinism:** injected clock and identifier factory; the real SDK client runs over `httpx2.MockTransport` with `max_retries=0`; no wait, timer, or random source.
- **Isolation:** in-memory SQLite, in-memory credential store, `FakeCategorizerLlm`, and injected sidecar services; no temporary file.
- **Speed:** pytest 28.51 s for 2990 tests; Jest 3.904 s for 739 tests.
- **Diagnostics:** value assertions on named fields; the boundary tests assert the offending key name.
- **Gap noted:** no test covers a second run after a `run_stopped` result without `transaction_ids` reaching the model again, because the spec field rule excludes it (Major finding above).

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | The API key is read from the credential store per run and passed to the SDK client only; reviewer privacy scans in range and tree modes report PRV001-PRV012 all 0. |
| No unsafe subprocess or command construction | ✅ PASS | No `subprocess` use in the diff. |
| Input validation at boundaries | ✅ PASS | Param readers in `payloads_categorize.py`; settings validation in `parse_categorization`; request guard in `boundary.py`; response validation in `response_parser.py`. |
| Error handling remains explicit | ✅ PASS | `DataBoundaryViolation` propagates; provider failures become run statuses; storage and file failures map to RPC errors without host paths. |
| Configuration / path handling is safe | ✅ PASS | The feature adds no file path handling; the definition and profile are read through the child-2 services. |
| LLM data boundary (owner rule) | ✅ PASS | Request payload keys are limited to `groups[].merchant`, `groups[].children[].label\|age\|gender`, and `groups[].items[].item_id\|description`; the purchase date is used locally for ages and never serialized; the wire-level test applies the allowlist to the HTTP body. |
| Money never in binary floating point | ✅ PASS | Cost and prices are `Decimal`, stored through `ExactDecimal`, and serialized with `format(value, "f")`; `float` is used for the request timeout and the protocol `confidence` number only. |
| Synthetic data only | ✅ PASS | Fixtures and examples use synthetic descriptions, placeholder identifiers, and `child-N` labels; no `.qif`, `.csv`, `.db`, or `.sqlite` file in the diff. |

---

## Research Log

No external research was required. The `anthropic` SDK surface used by the adapter (`with_raw_response.create`, `output_config`, `DefaultHttpxClient`, the error classes) is type-checked by Pyright strict against the locked SDK version.

---

## Verdict

The implementation is cohesive, typed, and tested at 100% line and branch coverage per changed production file, and the binding data-boundary rule is enforced in production code before every request. There is no Blocker. The Major finding (items flagged `run_stopped` are not selected by a later default run) follows the spec text and needs an epic-level decision before child 6 builds the run action. The change is ready for the child's DONE; the remaining notes are non-blocking.
