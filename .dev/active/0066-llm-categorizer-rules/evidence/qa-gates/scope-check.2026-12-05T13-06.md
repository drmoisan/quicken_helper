# Scope Check (loop pass 4, clean pass) - Issue 66 [P6-T5]

Timestamp: 2026-12-05T13-06
Command: `python SCRATCH/issue-66-scope.py BASE`, which runs `git diff --name-status BASE` (working tree against BASE), `git status --porcelain`, the logical line count of every new or modified code file, `git show BASE:quicken_helper/sidecar/payloads.py`, `git diff --stat BASE -- quicken_helper/sidecar/__main__.py`, and a search of the new files for `# noqa`, `# type: ignore`, `eslint-disable`, `@ts-ignore`, `@ts-nocheck`, `@ts-expect-error`. BASE is the output of `git merge-base origin/epic/all-in-one-helper-integration HEAD`.
EXIT_CODE: 0
Output Summary: the changed paths outside `FEATURE` and `.claude/agent-memory/` are the planned files plus the recorded deviations listed below; no unexplained path. `quicken_helper/sidecar/__main__.py` is unchanged. `quicken_helper/sidecar/payloads.py` has 489 logical lines at BASE and 489 now. Suppression tokens in the 74 new files scanned: 0. Every new file is below 500 logical lines (largest: `tests/categorization/test_repository.py`, 476). Four modified files are at or above 500 lines (table below); none is above the 800-line hard limit. Privacy scans: see `privacy-scan.2026-12-05T13-06.md` (three modes, exit 0).

## Changed paths outside FEATURE and agent memory (working tree against BASE)

Planned production files (`## Execution Terms`):

- New: `quicken_helper/categorization/` `__init__.py`, `normalize.py`, `costing.py`, `settings.py`, `exclusion.py`, `boundary.py`, `request_builder.py`, `llm_client.py`, `response_parser.py`, `anthropic_adapter.py`, `migrations.py`, `repository.py`, `pipeline.py`, `service.py`; `quicken_helper/sidecar/handlers_categorize.py`, `payloads_categorize.py`; `desktop/renderer/categorize/` `categorizeApi.ts`, `LearnedRulesList.tsx`, `CostSummary.tsx`, `CategorizeView.tsx`.
- Modified: `quicken_helper/sidecar/dispatcher.py`, `quicken_helper/sidecar/context.py`, `desktop/shared/protocol/v1-methods.ts`, `desktop/renderer/app.tsx`, `jest.config.cjs`, `pyproject.toml`, `poetry.lock`.

Registration points of [P0-T1] with an edit, and their `UPDATED` tests:

- `quicken_helper/storage/catalog.py` (a); `quicken_helper/settings/model.py` (b1); `quicken_helper/settings/validation.py` (b2); `contracts/sidecar-protocol/v1/common.schema.json` (b4); `contracts/sidecar-protocol/v1/examples/settings.get.response.json` (b5); `contracts/sidecar-protocol/v1/examples/settings.update.response.json` (b6); `desktop/shared/protocol/v1-methods.ts` (b7).
- `tests/storage/test_storage_catalog.py`, `tests/storage/test_storage_selection.py`, `tests/storage/test_storage_postgres_integration.py`, `tests/settings/test_settings_model.py`, `tests/settings/test_settings_validation.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`.

Contract files of [P4-T3]:

- Six `contracts/sidecar-protocol/v1/methods/categorize.*.schema.json` files, thirteen `contracts/sidecar-protocol/v1/examples/categorize.*.json` files, and `contracts/sidecar-protocol/v1/examples/system.handshake.response.json`.

Planned tests and test support, and the tests of `### Shared Pins`:

- `tests/categorization/` `fakes.py`, `test_normalize.py`, `test_costing.py`, `test_settings.py`, `test_exclusion.py`, `test_boundary.py`, `test_request_builder.py`, `test_response_parser.py`, `test_anthropic_adapter.py`, `test_repository.py`, `test_categorization_pipeline.py`, `test_service.py`.
- `tests/sidecar/` `categorize_harness.py`, `test_sidecar_payloads_categorize.py`, `test_sidecar_handlers_categorize.py`, `test_sidecar_context.py`, `test_sidecar_main.py`, `test_sidecar_dispatcher.py`, `test_sidecar_contract.py`, `sidecar_harness.py`.
- `tests/desktop/renderer/categorize/` `categorizeApi.test.ts`, `LearnedRulesList.test.tsx`, `CostSummary.test.tsx`, `CategorizeView.test.tsx`, `categorizeSourceScan.test.ts`; `tests/desktop/renderer/app.test.tsx`; `tests/desktop/support/fake-quicken-helper-api.ts`; `tests/desktop/shared/protocol/v1-methods.test.ts`; `tests/desktop/shared/ipc/channels.test.ts`.

Recorded deviations (files beyond the plan inventory, each added for the 500-line tier or as test support; not unexplained paths):

| File | Recorded in |
|---|---|
| `quicken_helper/categorization/records.py` | `task-check.P3-T1.2026-12-05T11-37.md` |
| `quicken_helper/categorization/request_round.py` | `task-check.P3-T3.2026-12-05T11-53.md` |
| `quicken_helper/categorization/matched_items.py`, `tests/categorization/test_matched_items.py` | `task-check.P4-T2.2026-12-05T12-11.md`, `deviation-test-split.2026-12-05T12-18.md` |
| `tests/categorization/boundary_paths.py` | `task-check.P2-T3.2026-12-05T11-29.md` |
| `tests/categorization/categorization_storage_support.py` | `task-check.P3-T1.2026-12-05T11-37.md` |
| `tests/categorization/pipeline_support.py`, `tests/categorization/test_categorization_pipeline_cache.py` | `task-check.P3-T2.2026-12-05T11-46.md` |
| `tests/categorization/service_support.py`, `tests/categorization/test_service_selection.py` | `task-check.P3-T3.2026-12-05T11-53.md` |
| `tests/sidecar/categorize_methods.py` | `task-check.P4-T2.2026-12-05T12-11.md`, `deviation-test-split.2026-12-05T12-18.md` |
| `tests/desktop/contracts/categorize-fixtures.ts` | `task-check.P4-T3.2026-12-05T12-18.md`, `deviation-test-split.2026-12-05T12-18.md` |
| `tests/desktop/renderer/categorize/categorizeFixtures.ts` | `task-check.P5-T1.2026-12-05T12-23.md` |
| `tests/sidecar/test_sidecar_handlers_categorize_rules.py`, `tests/sidecar/categorize_handler_support.py` | `deviation-test-split.2026-12-05T12-54.md` (this run) |

The preparation move of the potential entry is not in the BASE diff (`git diff --name-status BASE -- .dev/potential` is empty); it is part of BASE.

## `git status --porcelain` at the time of the check (changes not yet committed, staged or unstaged)

Modified, not committed: `quicken_helper/categorization/service.py`, `quicken_helper/categorization/pipeline.py`, `quicken_helper/categorization/repository.py`, `quicken_helper/sidecar/handlers_categorize.py`, `tests/categorization/test_service.py`, `tests/sidecar/test_sidecar_context.py`, `tests/sidecar/test_sidecar_handlers_categorize.py`. Added, not committed: `tests/sidecar/categorize_handler_support.py`, `tests/sidecar/test_sidecar_handlers_categorize_rules.py`, and the final-QA evidence files under `FEATURE/evidence/`. Every other branch change is committed at the branch head.

## Logical line counts

New production files: `__init__.py` 8, `anthropic_adapter.py` 248, `boundary.py` 339, `costing.py` 183, `exclusion.py` 184, `llm_client.py` 87, `matched_items.py` 197, `migrations.py` 186, `normalize.py` 38, `pipeline.py` 442, `records.py` 284, `repository.py` 429, `request_builder.py` 354, `request_round.py` 281, `response_parser.py` 237, `service.py` 428, `settings.py` 362 (all under `quicken_helper/categorization/`); `handlers_categorize.py` 359, `payloads_categorize.py` 244; `CategorizeView.tsx` 28, `CostSummary.tsx` 115, `LearnedRulesList.tsx` 113, `categorizeApi.ts` 74.

Modified production and configuration files: `desktop/renderer/app.tsx` 109, `desktop/shared/protocol/v1-methods.ts` 750, `jest.config.cjs` 195, `quicken_helper/settings/model.py` 175, `quicken_helper/settings/validation.py` 387, `quicken_helper/sidecar/context.py` 478, `quicken_helper/sidecar/dispatcher.py` 286, `quicken_helper/storage/catalog.py` 77.

New test and support files: `tests/categorization/` `boundary_paths.py` 63, `categorization_storage_support.py` 90, `fakes.py` 346, `pipeline_support.py` 260, `service_support.py` 187, `test_anthropic_adapter.py` 394, `test_boundary.py` 374, `test_categorization_pipeline.py` 389, `test_categorization_pipeline_cache.py` 114, `test_costing.py` 146, `test_exclusion.py` 142, `test_matched_items.py` 191, `test_normalize.py` 93, `test_repository.py` 476, `test_request_builder.py` 301, `test_response_parser.py` 241, `test_service.py` 402, `test_service_selection.py` 352, `test_settings.py` 256; `tests/sidecar/` `categorize_harness.py` 438, `categorize_methods.py` 17, `categorize_handler_support.py` 69, `test_sidecar_handlers_categorize.py` 368, `test_sidecar_handlers_categorize_rules.py` 235, `test_sidecar_payloads_categorize.py` 355; `tests/desktop/contracts/categorize-fixtures.ts` 120; `tests/desktop/renderer/categorize/` `CategorizeView.test.tsx` 41, `CostSummary.test.tsx` 93, `LearnedRulesList.test.tsx` 122, `categorizeApi.test.ts` 125, `categorizeFixtures.ts` 91, `categorizeSourceScan.test.ts` 118.

Modified test files: `tests/desktop/contracts/protocol-v1.contract.test.ts` 647, `tests/desktop/renderer/app.test.tsx` 92, `tests/desktop/shared/ipc/channels.test.ts` 70, `tests/desktop/shared/protocol/v1-methods.test.ts` 101, `tests/desktop/support/fake-quicken-helper-api.ts` 91, `tests/settings/test_settings_model.py` 103, `tests/settings/test_settings_validation.py` 287, `tests/sidecar/sidecar_harness.py` 511, `tests/sidecar/test_sidecar_context.py` 376, `tests/sidecar/test_sidecar_contract.py` 479, `tests/sidecar/test_sidecar_dispatcher.py` 516, `tests/sidecar/test_sidecar_main.py` 391, `tests/storage/test_storage_catalog.py` 69, `tests/storage/test_storage_postgres_integration.py` 201, `tests/storage/test_storage_selection.py` 389.

## Files at or above 500 logical lines

| File | Kind | BASE | Now | Tier and reason |
|---|---|---|---|---|
| `desktop/shared/protocol/v1-methods.ts` | modified production | 615 | 750 | 700-line advisory (non-blocking Warning). [P1-T3] and [P4-T3] require the settings type and the six method types in this file; no split is planned. |
| `tests/desktop/contracts/protocol-v1.contract.test.ts` | modified test | 626 | 647 | 500-line guidance. The six fixtures are in `categorize-fixtures.ts`; the growth is the settings fixture keys, one import, and one spread line. |
| `tests/sidecar/sidecar_harness.py` | modified test support | 508 | 511 | 500-line guidance. Contingency of [P4-T3] applied (three lines added). |
| `tests/sidecar/test_sidecar_dispatcher.py` | modified test | 495 | 516 | 500-line guidance. [P4-T3] names this file for `test_handshake_lists_categorize_methods`. |

New files at or above 500 logical lines: none.

## Specific checks

| Check | Result |
|---|---|
| `quicken_helper/sidecar/__main__.py` against BASE | unchanged (empty `git diff --stat`) |
| `quicken_helper/sidecar/payloads.py` logical lines | BASE 489, now 489 (S-35) |
| Suppression tokens in new files | 0 hits in 74 files |
| New files below 500 logical lines | yes (maximum 476) |
| Files above the 800-line hard limit | none |
