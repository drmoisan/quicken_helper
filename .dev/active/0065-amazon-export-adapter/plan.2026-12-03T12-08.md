# 2026-12-03-amazon-export-adapter - Plan

- **Issue:** #65
- **Parent (optional):** epic #62 all-in-one-helper, child 4 (integration branch `epic/all-in-one-helper-integration`)
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T12-08
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-feature
- **Runtime tiers:** pytest=CURRENT jest=CURRENT (evidence: `evidence/baseline/test-cadence-tier.2026-12-04T01-13.md`)
- **Fast mode:** this child opens no pull request and runs no per-child CI; the acceptance criterion that depends on CI (AC15, the `Privacy scan` job) is marked `(pending integration CI)` and stays pending until integration CI.

## Required References

- Policies: `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/python.md`, `.claude/rules/python-suppressions.md`, `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, `.claude/rules/tonality.md`.
- Requirements: `spec.md` (acceptance criteria AC1 to AC15 are its `## Acceptance Criteria` bullets in order, with PD-1 to PD-14) and `user-story.md`; research `research/amazon-export-research.md`; epic decisions E1 to E14 in `.dev/epics/all-in-one-helper/epic.md` are fixed.
- Tool routes, launchers, and command-text restrictions come from the `execution-environment` skill and are not restated here. Evidence follows `evidence-and-timestamp-conventions`: `<FEATURE>/evidence/<kind>/<name>.<timestamp>.md`, where `<FEATURE>` is `.dev/active/0065-amazon-export-adapter`; a consumer reads the lexicographically greatest match. `SCRATCH` resolves to `<session scratchpad>/issue-65/`.
- Fixtures are hand-built synthetic in-memory bytes (invented order ids such as `111-0000000-0000001`, invented products, amounts, dates); no temporary file, real wait, or network. No cell value, address, or payment label enters any error, log, or sidecar payload.
- Upstream children 1 and 3 are unmerged at planning time. Upstream names in this plan are provisional; the merged names recorded by P1-T1 govern every later task.

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baselines
- [x] [P0-T1] Capture Python static baselines (format check, lint with no fix, Pyright strict) of the integration-branch tree in `<FEATURE>/evidence/baseline/python-static.<timestamp>.md`.
  - Acceptance: artifact holds `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:` per step with each step's finding count.
- [x] [P0-T2] Capture the Phase 0 baseline of the pytest gate with coverage (one `pytest -n auto` run, branch coverage, term-missing report, JSON report) in `<FEATURE>/evidence/baseline/pytest-baseline.<timestamp>.md`.
  - Acceptance: `Output Summary:` has pass and fail counts, repo-wide line and branch percent, and per-file percent of `quicken_helper/sidecar/dispatcher.py` and `quicken_helper/sidecar/context.py`, read from the JSON report.
- [x] [P0-T3] Capture TypeScript static baselines (`format:check`, `lint`, `typecheck`, `lint:arch`) in `<FEATURE>/evidence/baseline/ts-static.<timestamp>.md`.
  - Acceptance: same four fields per step, with finding counts.
- [x] [P0-T4] Capture the Phase 0 baseline of the Jest gate with coverage in `<FEATURE>/evidence/baseline/jest-baseline.<timestamp>.md`.
  - Acceptance: pass and fail counts, repo-wide percent, and per-file percent of `desktop/shared/protocol/v1-methods.ts`, `desktop/renderer/merge/useSidecarTask.ts`, and `desktop/renderer/orders/sources.ts`, read from `coverage-summary.json`.

### Phase 1 — Pure adapter core (new package `quicken_helper/orders/adapters/amazon/`, tests under `tests/orders/adapters/amazon/`)
- [ ] [P1-T1] Check the contract of the merged upstream code and record it in `<FEATURE>/evidence/other/upstream-contract-check.<timestamp>.md`. Read the specs and plans of children 1 and 3 under `.dev/active/` and the merged code: `OrderSourceAdapter`, `Order`, `OrderItem`, `OrderCharge`, the import service, the sync-start-date settings accessor, `desktop/renderer/orders/sources.ts`, and `TaskMethod` in `desktop/renderer/merge/useSidecarTask.ts`.
  - Records one decision line each for: merged names that replace the provisional ones; PD-4 naming pattern for `orders.*` methods; PD-9 (extend `TaskMethod` by one literal, or use the generic call path); PD-10 (`Order.currency` and `review_flags` present means flag mode, otherwise fallback (b) with `skipped_non_usd_count`); PD-11 (import service writes one call in one transaction); PD-12 (registry present, entry type); and the merged name and signature of the child 1 sync-start-date settings accessor that P2-T2 reads (the seventh decision). Also records the logical line counts of `dispatcher.py`, `context.py`, `v1-methods.ts`, and `useSidecarTask.ts` against the file-size tiers.
  - Acceptance: the artifact exists with all seven decisions. A missing settings accessor is also BLOCKED, named to child 1. A missing registry, a missing import service, or a non-atomic import that only child 3 can fix stops execution as BLOCKED with the dependency named to child 3; no child 1 or child 3 file is edited here.
- [ ] [P1-T2] Create `errors.py` (`AmazonExportError`, `ExportLayoutError`, `ExportHeaderError`, `ExportValueError`) and `columns.py` (PD-1 required set, aliases `Original Quantity` and `Total Amount`, known-optional set, `classify_csv` into order history, refund, return request, digital, unknown), with `tests/orders/adapters/amazon/test_errors.py` and `test_columns.py`.
  - Behavior: BOM removed from file and headers; trimmed, case-sensitive comparison; one `ExportHeaderError` message names the file and lists every missing required column and every unaccepted header; unknown extras alone return `unrecognized_columns` without error; `ExportValueError` carries file, column, and row and no cell value; `Retail.OrderHistory` prefix is only a tiebreaker.
  - Acceptance (AC2): tests for missing column, alias use, extras only, combined diff in one message, BOM, and each classification pass.
- [ ] [P1-T3] Create `quicken_helper/orders/adapters/amazon/parsing.py` (`parse_amount`, `parse_timestamp`, `parse_quantity`, `read_rows`) with `tests/orders/adapters/amazon/test_parsing.py`.
  - Behavior: `Decimal` only, thousands comma inside quotes, quote-wrapped negative discount, `Not Available` sentinel, UTC date from ISO 8601, positive integer quantity, row numbers, cancellation callback every fixed number of rows; a bad cell raises `ExportValueError` without the value.
  - Acceptance (AC3): table tests for each form plus the `hypothesis` property test `test_parse_amount_round_trips_plain_and_grouped` (already a development dependency); a test asserts every parsed amount is a `Decimal`.
- [ ] [P1-T4] Create `source.py` (`ExportSource` Protocol, ZIP source, directory source, injected listing and read callables, module constants for 1,000 entries and 256 MiB) with `test_source.py` and the in-memory builder helper `tests/orders/adapters/amazon/export_builders.py` (synthetic CSV and ZIP bytes).
  - Behavior: CSV entries at any depth; one nested ZIP level read from memory; `/` normalization; corrupt archive, second nested level, and either bound exceeded raise `ExportLayoutError`.
  - Acceptance (AC1, AC9): tests for flat ZIP, nested ZIP, folder via fake listing, and each layout failure (bounds lowered by monkeypatching the constants at the import location); the test `test_export_without_csv_entries_raises_export_layout_error` fails if an export holding no CSV entry does not raise `ExportLayoutError` or if the exception text contains a planted cell value.
- [ ] [P1-T5] Create `quicken_helper/orders/adapters/amazon/mapper.py` (rows to `Order` and `OrderItem`, order grouping by `Order ID` across files, earliest order date, totals per E6, row filters, flags) with `tests/orders/adapters/amazon/test_mapper.py`.
  - Behavior: cancelled rows (`cancel`, case-insensitive) excluded and counted as `cancelled_row_count`; order dated before the start-date parameter skipped and counted, start date and the day after imported; non-USD per the PD-10 branch recorded by P1-T1 (flag `non_usd_currency` with code retained and no conversion, or skip with `skipped_non_usd_count`); `amount_reconciliation` flag with the line total unchanged; `partial_gift_payment` flag with no payment label stored; no address column read.
  - Acceptance (AC3, AC4, AC7): parametrized date-boundary test, cancelled test, non-USD test for the chosen branch, reconciliation test, and a test that no mapped object holds a payment or address value.
- [ ] [P1-T6] Create `quicken_helper/orders/adapters/amazon/charges.py` (shipment key by tracking token else UTC ship date, per-shipment sum quantized to cents with `ROUND_HALF_EVEN`, earliest ship date, stable sort) with `tests/orders/adapters/amazon/test_charges.py`.
  - Acceptance (AC5): tests for one order with two shipments giving two charges, shared key summed, unshipped rows giving `unshipped_items` and no charge, sentinel ship fields, rounding, and identical output on repeated input.
- [ ] [P1-T7] Create `quicken_helper/orders/adapters/amazon/returns.py` (return-request marking by `Order ID` plus `ASIN`, duplicate-ASIN first-unmarked rule, refund linking, `refund_unlinked`, `orphan_refund_count`) with `tests/orders/adapters/amazon/test_returns.py`.
  - Acceptance (AC6): tests for marked item, duplicate ASIN with quantity, refund linked by ASIN, refund linked to the single returned item, unlinked refund flag, and orphan row with no error.
- [ ] [P1-T8] [phase-gate] Run the phase gate (stages 1 to 6; unit stage over the union of the P1 test files) and record `<FEATURE>/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union and its rule.

### Phase 2 — Orchestration and sidecar method
- [ ] [P2-T1] Create `quicken_helper/orders/adapters/amazon/adapter.py` (`AmazonExportAdapter` implementing the merged `OrderSourceAdapter`, the orchestrating function, import result with the counts and `ignored_files` and `unrecognized_columns` of the spec) with `tests/orders/adapters/amazon/test_adapter.py`.
  - Behavior: open, classify, validate all headers, parse all rows, map, derive, link, then exactly one import-service call; the orchestrating function takes the sync start date as a parameter and passes it to the mapper, and never reads settings itself; `start(total=<classified CSV count>, label="Reading Amazon export")` and one advance per file; cancellation checked between files, per row batch, and before the import call; log lines carry names, counts, and error types only.
  - Acceptance (AC1, AC8, AC9): the same export imported twice into in-memory SQLite through the child 3 service leaves identical order, item, and charge rows; a late bad row leaves the store unchanged; a planted sentinel cell value appears in no exception text and no `caplog` record; cancellation before the import writes nothing; the test `test_export_without_order_history_csv_raises_layout_error_before_import` builds an export holding only a refund CSV with a planted sentinel cell value and fails unless `ExportLayoutError` is raised before the fake import service is called (zero calls) and the exception text does not contain the sentinel (spec missing order-history file rule).
- [ ] [P2-T2] Create `quicken_helper/sidecar/handlers_orders_amazon.py` (`AMAZON_ORDER_HANDLERS`, handler for `orders.amazon.import` through `TaskRunner`), add the `import_amazon_export` field to `SidecarServices` in `context.py` with a production default, merge the table in `dispatcher.py` and update its docstring, with `tests/sidecar/test_sidecar_handlers_orders_amazon.py` using a fake service; in the same task add the contract files `contracts/sidecar-protocol/v1/methods/orders.amazon.import.schema.json`, the examples `orders.amazon.import.request.json`, `.response.json`, `.finished.json`, the method name in `examples/system.handshake.response.json`, and the updates to `tests/sidecar/test_sidecar_contract.py`, so the contract tests are never red between tasks.
  - Behavior: unknown key or missing or empty `path` gives -32602 before any task; `task_id` then progress then `task.finished` with the counts; `AmazonExportError` to -32004 with `data` (`detail`, `file`, `missing_columns`, `unexpected_columns`, `row`); `OSError` to -32003; cancellation to -32006; busy to -32007; the production default of `import_amazon_export` reads the sync start date through the accessor recorded by P1-T1 and passes it to the adapter as a parameter.
  - New test: `test_default_import_amazon_export_passes_accessor_start_date` in the same file builds the default with a fake accessor returning a distinct date and a recording fake adapter, and fails if the date passed differs from the accessor's (including a hard-coded or omitted date).
  - Existing tests: `tests/sidecar/sidecar_harness.py` (`D3_METHODS` gains the new name, and its comment "The 16 D3 request methods" becomes 17, updated; the docstrings that state 16 in `tests/sidecar/test_sidecar_contract.py` (module docstring, `drive_all_methods`, and `test_dispatcher_messages_validate`) and in `tests/sidecar/test_sidecar_dispatcher.py` (`test_handshake_lists_sorted_d3_methods`) are updated to 17 in this task); `tests/sidecar/test_sidecar_main.py` test `test_sidecar_modules_import_no_network_or_schema_module` hard-codes `len(files) == 9` for the sidecar `*.py` modules, updated by one for the new `handlers_orders_amazon.py` (the count is re-read from the tree at execution, since upstream children may add sidecar modules); `tests/sidecar/test_sidecar_contract.py` (`drive_all_methods` sends the new method so `test_dispatcher_messages_validate` still ends with `answered == set(D3_METHODS)`; `test_every_example_validates` and `test_contract_completeness` cover the new files; `test_contract_completeness` also hard-codes a schema-file count of 21, updated to 22); `tests/sidecar/test_sidecar_dispatcher.py` handshake test compares with `D3_METHODS` (unchanged, passes through the harness update); `tests/sidecar/test_sidecar_context.py` test `test_services_default_to_the_module_functions` (unchanged: it asserts three named fields and does not enumerate fields).
  - Acceptance (AC10, AC11): each condition above, including the accessor start-date pass-through, has a named handler test; `test_contract_completeness`, `test_dispatcher_messages_validate`, and `test_every_example_validates` pass; `protocol_version` stays `1.0`; no existing schema or example changes other than the handshake method list; coverage of `handlers_orders_amazon.py`, `context.py`, and `dispatcher.py` stays at or above thresholds and not below P0-T2.
- [ ] [P2-T3] [phase-gate] Run the phase gate over the union of the P2 test files and record `<FEATURE>/evidence/qa-gates/phase-gate.P2.<timestamp>.md`.

### Phase 3 — Desktop
- [ ] [P3-T1] Add the `orders.amazon.import` entries to `MethodMap` and `methodNameRecord` in `desktop/shared/protocol/v1-methods.ts` and, per the PD-9 decision, one literal to `TaskMethod` in `desktop/renderer/merge/useSidecarTask.ts`; update `tests/desktop/shared/protocol/v1-methods.test.ts` (the test `METHOD_NAMES lists the sixteen v1 methods`: `expectedCount` 16 becomes 17 and the title says seventeen) and `tests/desktop/contracts/protocol-v1.contract.test.ts` (Ajv validation of the new method; the derived allowlist-length assertion is unchanged and proves the method is renderer-callable); `tests/desktop/renderer/merge/useSidecarTask.test.tsx` is unaffected. Also update `tests/desktop/shared/ipc/channels.test.ts` (test `isAllowedMethod accepts every allowlisted method` hard-codes `toHaveLength(13)` for the allowlist; it becomes 14 because the allowlist is derived from `METHOD_NAMES` minus the three system methods).
  - Acceptance (AC12): those three test files pass and the new method appears in the derived allowlist.
- [ ] [P3-T2] Create the panel in `desktop/renderer/orders/amazon/` (component, state reducer, API adapter) and add exactly one entry to `desktop/renderer/orders/sources.ts`, with tests under `tests/desktop/renderer/orders/amazon/` and an update to the existing registry test of child 3 for the new entry.
  - Behavior: `openFile` with filter `{ name: "Amazon export", extensions: ["zip"] }`; start, progress, cancel, result counts, flags, ignored files, and the precise error with file, column, and row; no Node or Electron import (`lint:arch`).
  - Acceptance (AC13): fake-bridge tests for progress, cancel, result summary, and error display; the registry test asserts exactly one Amazon entry.
- [ ] [P3-T3] [phase-gate] Run the phase gate over the union of the P3 Jest files and record `<FEATURE>/evidence/qa-gates/phase-gate.P3.<timestamp>.md`.

### Phase 4 — Final QA
- [ ] [P4-T1] Run the Python static loop (format check, lint with no fix, Pyright strict) and record one artifact `<FEATURE>/evidence/qa-gates/final-python-static.<timestamp>.md`; restart from format on any failure or rewrite.
  - Acceptance: each step's command, exit code, and finding count; all exit codes 0.
- [ ] [P4-T2] Run the pytest gate once with coverage and record `<FEATURE>/evidence/qa-gates/final-pytest.<timestamp>.md` with Pass type, Tier, Restart reason, Trigger files, Duration seconds, pass and fail counts, and per-file line and branch percent from the JSON report.
  - Acceptance: zero failures; each new or modified production file is at least 85% line and 75% branch.
- [ ] [P4-T3] Run the TypeScript static loop (`format:check`, `lint`, `typecheck`, `lint:arch`, `build:renderer`) into `<FEATURE>/evidence/qa-gates/final-ts-static.<timestamp>.md`.
  - Acceptance: all exit codes 0 with finding counts.
- [ ] [P4-T4] Run the Jest gate once with coverage and record `<FEATURE>/evidence/qa-gates/final-jest.<timestamp>.md` with the same fields and per-file percent from `coverage-summary.json`.
  - Acceptance: zero failures; each new or modified production file meets the thresholds.
- [ ] [P4-T5] Run the local privacy scan in range and tree modes (`scripts/privacy/check_private_data`) and record `<FEATURE>/evidence/qa-gates/privacy-scan.<timestamp>.md`.
  - Acceptance (AC15 (pending integration CI)): both local exit codes 0 with no finding, covering synthetic fixtures only; the `Privacy scan` CI job result is not available to this child and stays pending until integration CI.
- [ ] [P4-T6] Compare coverage with the Phase 0 baselines and record `<FEATURE>/evidence/qa-gates/coverage-compare.<timestamp>.md`: repo-wide and per-file figures of `final-pytest` and `final-jest` against `pytest-baseline` and `jest-baseline`, new files judged against thresholds.
  - Acceptance (AC14): no per-file or repo-wide drop and no new failing test.
- [ ] [P4-T7] Self-review: walk the branch diff from the merge base of `origin/main` and `HEAD` against the checklist items of `.claude/rules/*` and AC1 to AC15, and write `<FEATURE>/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per item. The directory `.dev/templates/policy_audit/` does not exist in this checkout, so the source is `.claude/rules/general-code-change.md`, `general-unit-test.md`, `python.md`, `typescript.md`, and the spec criteria; the file set is checked against this plan's files and no child 1 or child 3 file is changed except under a P1-T1 contingency.
  - Acceptance: no FAIL row; a FAIL is fixed and P4-T1 to P4-T6 re-run before the rewrite.

## Size Justification

The plan has 25 tasks because the feature spans two languages and 15 acceptance criteria: seven new Python modules each need tests in the same task, one sidecar method touches handlers, context, dispatcher, and contract files, the desktop side adds protocol types and a panel, and final QA records separate artifacts per language and per gate. Merging tasks would break the one-outcome rule.

## Pre-Mortem

- Review checklists: P4-T7 walks the repository rules and AC1 to AC15 against the diff, and each task states its acceptance so a reviewer can map criteria to tests.
- Coverage: new files are tested in the task that creates them; P0-T2 and P0-T4 record per-file baselines for the modified shared files, and P4-T6 compares; the thin filesystem module is tested through injected callables.
- Mirror parity: no `.claude`, `.agents`, bundle, or execution-environment brief fact changes, so no mirror task; the sidecar method list parity (`D3_METHODS`, handshake example, `METHOD_NAMES`) is handled in P2-T2 and P3-T1.
- File size: P1-T1 records logical line counts of the four shared files; new logic lives in new modules, and any module near 500 lines is split before it grows.
- Test isolation: in-memory bytes only, no temporary file, wait, or network; gates are one `pytest -n auto` run and Jest through its normal parallel workers, each re-run only after a fix; Pester is not applicable.
- CI-only behavior: Windows is the target; paths use `/` normalization in the source seam, no drive-letter fixtures, no reliance on gitignored `artifacts/` state in tests; P4-T5 runs the privacy scan locally, and the CI job result stays pending until integration CI.
- Evidence: every artifact is `<FEATURE>/evidence/<kind>/<name>.<timestamp>.md` with `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`; scratch is recorded as the token `SCRATCH`.

## Test Plan

- Unit: pytest under `tests/orders/adapters/amazon/` and `tests/sidecar/`; Jest under `tests/desktop/shared/`, `tests/desktop/contracts/`, and `tests/desktop/renderer/orders/amazon/`.
- Integration: idempotent re-import against in-memory SQLite through the child 3 import service (P2-T1); CI integration lanes are not run locally.
- Manual/CLI: none; the panel is exercised through a fake bridge.
- Coverage evidence: baselines `evidence/baseline/pytest-baseline`, `jest-baseline`, `python-static`, `ts-static`; post-change `evidence/qa-gates/final-pytest`, `final-jest`, `final-python-static`, `final-ts-static`; comparison `evidence/qa-gates/coverage-compare` (all `<name>.<timestamp>.md`).

## Open Questions / Notes

- This child opens no pull request and runs no per-child CI (fast-mode epic); AC15 is marked `(pending integration CI)` and stays pending until integration CI.
- Every column assumption is unverified against first-party Amazon documentation; the header tests pin them.
- The PD-10 branch (flag mode or fallback (b)) is fixed by P1-T1 and is a known gap if fallback (b) applies.
