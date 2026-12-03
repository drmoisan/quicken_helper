# post-epic-cleanup — Spec

- **Issue:** #58
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Draft
- **Version:** 0.2
- **Branch:** `feature/post-epic-cleanup-58` (base `main`)
- **Research:** `.dev/active/0058-post-epic-cleanup/research/2026-12-03T13-35-post-epic-cleanup-research.md` (its recommended scope is authoritative for this spec)

## Overview

The GUI modernization epic (issue 44) removed the Tk interface and left a set of small, recorded follow-ups from earlier features. One of them can damage data. `apply_excel_splits` in `quicken_helper/controllers/match_excel.py` replaces the split list of a matched bank transaction with the Excel splits and clears its top-level category when the Excel group has two or more rows. It does not check whether the bank transaction is a transfer, whose category is an account name in square brackets (for example `[Savings]`). The research verified by code read that such a transaction is written as an ordinary split expense and that its transfer link is lost; a bank split line whose category is `[Savings]` is discarded in the same way. A second path can introduce the same damage: category auto-match pairs an Excel `Savings` category with the QIF name `[Savings]` at the default fuzzy threshold (ratio 0.875 against a threshold of 0.84).

This feature adds a transfer guard to the merge apply path and to category auto-match, reports the skipped count through the sidecar and the desktop Merge view, and delivers the QIF, CSV, code, and CI follow-ups that the research confirmed still apply.

## Behavior

### B1 — Transfer guard on merge apply

- A category is a transfer when its stripped text begins with `[` and contains a `]` after at least one character (QIF form `[Account]`, optionally followed by `/class`). `[]`, `Food:[x]`, `Savings`, and an empty string are not transfers.
- A bank transaction holds a transfer when its own category or the category of any of its existing split lines is a transfer.
- In `apply_excel_splits`, a pair whose Excel side has splits and whose bank transaction holds a transfer is skipped: the bank transaction keeps its category, its split lines, and every other field.
- `apply_excel_splits` returns the number of pairs skipped for this reason in the call. Pairs whose Excel side has no splits are not counted, because apply never changed them.
- Pairs whose bank transaction holds no transfer are changed exactly as before the feature.
- Skipped transfer transactions stay matched; an `only_matched` export still includes them and writes them unchanged.
- Bracketed categories on the Excel side are copied as before; they are user data and outside this feature.

### B2 — Transfer names excluded from category auto-match

- `CategoryMatchSession.auto_match` passes only non-transfer QIF names to `fuzzy_autopairs`.
- `manual_match` may still map an Excel category to a bracketed QIF name; that is an explicit user choice.
- `extract_qif_categories`, `unmatched`, and the category listings are unchanged, so transfer names remain visible and manually selectable.

### B3 — Skipped count surfaced through the sidecar and the desktop

- `session.save` with target `merged_qif` returns `transfers_skipped` as a non-negative integer.
- `session.save` with target `normalized_excel` returns `transfers_skipped` as `null`, mirroring `transactions_written`.
- The desktop Merge view status line after a save appends `Skipped N transfer transactions (left unchanged).` when `transfers_skipped` is a number greater than 0, and appends nothing when the value is 0, absent, `null`, or not a number.
- The protocol version stays `1.0`.

### B4 — QIF and CSV follow-ups

- `_qif_date_text` in `quicken_helper/legacy/qif_writer.py` returns a string value whose stripped text is all digits unchanged, instead of reading it as a spreadsheet serial. ISO, `MM/DD/YYYY`, `M/D'YY`, and `date` inputs produce the same output as before.
- `write_csv_quicken_windows` and `write_csv_quicken_mac` in `quicken_helper/utilities/csv_profiles.py` write the transaction's `tag` value (empty when absent) in the Tag column and the Labels column respectively. Both functions are annotated `-> None`, and the broad `except Exception` in the file is narrowed to `ValueError`.

### B5 — Code follow-ups

- `PipelineStep.__post_init__` in `quicken_helper/controllers/pipeline.py` raises `ValueError` when the role is not `source`, `transform`, or `sink`; the message names the allowed roles and the rejected value. The docstring `Raises:` section states the new error.
- `ConversionRequest.__post_init__` and the nested `load` and `write` functions in `quicken_helper/controllers/conversion_pipeline.py` carry complete Google-style docstrings (`Args:` and `Returns:` where applicable).
- The nested `write_merged` and `write_normalized` functions in `quicken_helper/sidecar/handlers_session.py` carry complete Google-style docstrings.

### B6 — CI follow-ups

- Cancellation wording in `.github/workflows/ci.yml` and `docs/developer-tooling.md` is changed to: "A superseded pull-request run is cancelled. Push and dispatch runs are not cancelled while in progress; a pending run is replaced by a newer run in the same group." The concurrency behavior is unchanged.
- The `Enforce Python coverage thresholds` step reads thresholds only from the text between the `## Coverage Thresholds` heading of `CLAUDE.md` and the next `## ` heading, keeps the existing line regex, and fails with a message when the heading is missing.
- In job `static-checks`, the `Verify poetry.lock is in sync` step runs directly after `Cache virtualenv` and before `Install dependencies`.
- Conditional item: a `dependency-review` job is added only when the recorded `gh api` dependency-graph check returns a document. The job runs on every event; its review step runs only on `pull_request` events and uses `actions/dependency-review-action` pinned to the commit SHA of tag `v5.0.1`, with `fail-on-severity: moderate`; a second step records the skip on other events. The job is added to the `needs:` lists of `full-run-marker` and `ci-required-gate`, and `docs/developer-tooling.md` lists it. When the check returns 404 or another error, the job is not added and the item is recorded as deferred with the check output as evidence.

## Inputs / Outputs

- Inputs: a `MatchSession` of bank and Excel transaction pairs; QIF and Excel source files loaded by the existing services; `CLAUDE.md` for the CI threshold step.
- Outputs: the merged QIF file (transfer transactions unchanged); the `session.save` finished result with the new `transfers_skipped` key; the desktop status line; Quicken CSV files with populated Tag and Labels columns.
- Config keys and defaults: no new configuration. The fuzzy auto-match threshold stays at 0.84.
- Versioning or backward-compatibility constraints: the sidecar protocol stays at version `1.0` (decision D4). `apply_excel_splits` changes its return type from `None` to `int`; every in-repository caller and test double is updated.

## API / CLI Surface

- `quicken_helper/controllers/transfer_guard.py` (new):
  - `is_transfer_category(category: str) -> bool`
  - `holds_transfer(txn: ITransaction) -> bool`
- `apply_excel_splits(...) -> int` returns the skipped-transfer count.
- `SidecarServices.apply_excel_splits: Callable[[MatchSession], int]`; `default_apply_excel_splits` returns the count.
- `session.save` finished result, target `merged_qif`:

```json
{ "target": "merged_qif", "output_path": "<path>", "transactions_written": 12, "transfers_skipped": 1 }
```

- `session.save` finished result, target `normalized_excel`: `"transfers_skipped": null`.
- Contract: `contracts/sidecar-protocol/v1/methods/session.save.schema.json` `finished_result` gains property `transfers_skipped` with `"type": ["integer", "null"], "minimum": 0`, listed in `required` (the schema has `additionalProperties: false`). `contracts/sidecar-protocol/v1/examples/session.save.finished.json` gains `"transfers_skipped": 0`.
- `desktop/shared/protocol/v1-methods.ts` is unchanged: `TaskResult` is an untyped record and `session.save` types only `params` and `TaskRef`.

## Data & State

- Data transformations and invariants: a transaction that holds a transfer is never mutated by `apply_excel_splits`. Non-transfer pairs receive the same mutation as before. No module-level state is added.
- Caching or persistence details: none.
- Migration or backfill requirements: none.

## Design Decisions

Each decision follows the research recommendation.

| ID | Decision | Reason |
|---|---|---|
| D1 | The guard lives in the controller `apply_excel_splits`, not in the sidecar handler. | The controller is the single point that writes matched values onto bank transactions and is the unit the tests exercise. |
| D2 | Skipping is per transaction, not per split line. A transaction is skipped when its category or any split line is a transfer. | `apply_excel_splits` replaces the whole split list; a per-line merge needs amount reconciliation that the feature does not define. |
| D3 | The count is returned from `apply_excel_splits` and carried as `transfers_skipped` through the existing `session.save` result. | It uses the existing result path, as the issue requires; `payloads.py` builds no save result and is not touched. |
| D4 | Protocol version stays `1.0`. | The change adds a result key and removes nothing; spec SD3 of issue 47 and epic decision D3 refuse only a major mismatch and define no minor-bump rule; the sidecar and the renderer ship in one package; the packaging smoke step in `ci.yml` requires `1.0`. |
| D5 | `transfers_skipped` is required in the schema, typed integer-or-null. | Both handler branches always emit it; `null` for the normalized target mirrors `transactions_written`. |
| D6 | Transfer names are removed only from the auto-match candidate list. | Removing them from `extract_qif_categories` would hide transfers from the listing and from manual matching, which stays an allowed user choice. |
| D7 | Digit-only date text is written unchanged. | It is the smallest change that removes the serial misreading (`"2"` became `01/02/1900`; `"99999999"` raised `OverflowError`). |
| D8 | CSV Tag and Labels columns are filled from `tag`; the legacy duplicate CSV writers in `qif_writer.py` are not changed. | `csv_profiles.py` is the production CSV writer; the legacy duplicates have no production caller and are recorded as a dead-code follow-up. |
| D9 | Unknown pipeline step roles are rejected at construction, comparing a `str`-typed copy of the role against a module constant. | Fail-fast invariant enforcement at construction; the `str` copy avoids a Pyright strict report of an unnecessary `in` test on a `Literal`-typed value (the `ConversionRequest` pattern). |
| D10 | The dependency-review condition is applied at step level, not job level. | A job-level `if:` reports `skipped`, and `CI Required Gate` fails on any result other than `success`; a step-level condition keeps the gate script unchanged. Workflow permissions stay `contents: read`. |
| D11 | The dependency-review job is conditional on a recorded `gh api repos/<owner>/quicken_helper/dependency-graph/sbom` check. | The research could not verify that the dependency graph is enabled; enabling it is an owner setting outside this feature. |
| D12 | The action is pinned to the `v5.0.1` tag commit (research value `bbc44d14a204704ccc493733616cd1e93a0321ec`, re-confirmed with `gh api` before use). | The `5.0.0` tag has no `v` prefix and fails the pin-check regex in `ci.yml`. |
| D13 | New tests go into new test files where the existing test file is near 500 lines. | Keeps `test_match_excel_workflows.py`, `test_category_match_session.py`, `test_sidecar_handlers_session.py`, `sidecar_harness.py`, and `test_pipeline.py` from growing; in-place edits there are limited to changed assertions and the configurable test double. |

## Out of Scope

- The missing `scripts/` validators; they belong to the harness source repository.
- The `L--Split--` item (QIF follow-up 2a), dropped: `QTransaction.emit_category` writes `--Split--` only through the model emitter, which no production writer calls (merged and converted QIF go through `legacy_write`, which writes the real category), and `--Split--` matches the form Quicken uses for split transactions. Neither `qif_file_parser_emitter.py` nor `q_transaction.py` is changed.
- The shared test reporter double (`RecordingReporter` consolidation), deferred: test-only churn with no behavior change across test files with differing hooks, several of them near 500 lines.
- `dispatcher.py` docstrings, the `TaskManager._start` registration leak, the ESLint `import/no-unresolved` setting, the `ConvertView` rejection branch, and the `app.test.tsx` listener-count assertion, deferred: not otherwise touched by this feature.
- Merge list export and task resolution after a sidecar restart (issue 49 follow-ups), deferred: each needs a protocol design decision.
- The design follow-ups of issues 36, 40, and 42 (parser follow-ups, progress hooks, caching, versioned configuration, merge-flow pipeline), deferred: each is feature-sized, and the parser items require splitting `qif_file_parser_emitter.py` first.
- The whole-file threshold reader in `jest.config.cjs` and the stale CI check list in `CLAUDE.md` `## Trunk and CI`, recorded as follow-ups; neither file is edited.
- Any new product feature, any change to the protocol version, and any change to Excel-side bracketed categories.

## Constraints & Risks

- `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` (697 logical lines) is not touched.
- Current sizes of touched files (research figures): `match_excel.py` 553 lines, `pipeline.py` 496 lines (grows past the 500-line guidance tier, below the 700-line advisory tier), `qif_writer.py` 631 lines, `ci.yml` 348 lines, `rowFormat.test.ts` 310 lines. No file may exceed 800 logical lines, and no entry is added to `config/file-size-baseline.json`.
- A change to transfer handling must not alter the output for non-transfer transactions.
- `fail-on-severity: moderate` may fail a pull request on an advisory with no fix; the action reviews only dependencies changed by the pull request, so the pre-existing transitive advisories do not trigger it.
- The moved `poetry check --lock` step, the threshold slice, and the dependency-review step run only in CI; their verification depends on the pull-request run.

## Implementation Strategy

- Implementation scope: production code files `quicken_helper/controllers/transfer_guard.py` (new), `quicken_helper/controllers/match_excel.py`, `quicken_helper/controllers/category_match_session.py`, `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/handlers_session.py`, `desktop/renderer/merge/rowFormat.ts`, `quicken_helper/legacy/qif_writer.py`, `quicken_helper/utilities/csv_profiles.py`, `quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`; non-code files `contracts/sidecar-protocol/v1/methods/session.save.schema.json`, `contracts/sidecar-protocol/v1/examples/session.save.finished.json`, `.github/workflows/ci.yml`, `docs/developer-tooling.md`.
- New tests: `tests/controllers/test_transfer_guard.py`, `tests/controllers/test_match_excel_transfers.py`, `tests/controllers/test_category_match_session_transfers.py`, `tests/sidecar/test_sidecar_save_transfers.py`, `tests/controllers/test_pipeline_step.py`. Updated tests: `tests/sidecar/test_sidecar_handlers_session.py`, `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_context.py`, `tests/legacy/test_qif_writer_dates_tags.py`, `tests/utilities/test_csv_profiles.py`, `tests/desktop/renderer/merge/rowFormat.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts` where the example change requires it.
- Dependency changes: none. The workflow gains one action reference when the conditional item is delivered.
- Logging/telemetry: none added.
- Rollout plan: ships with the desktop package; no flag. Suggested phases: P1 transfer guard and auto-match exclusion; P2 sidecar payload, contract, and status line; P3 QIF and CSV fixes; P4 pipeline validation and docstrings; P5 workflow and documentation.

## Acceptance Criteria

Criteria marked **[CI]** depend on the pull-request CI run and are checked off only after that run, with the run recorded under `.dev/active/0058-post-epic-cleanup/evidence/qa-gates/`.

### Transfer guard

- [x] AC1. Before the guard is implemented, a test in `tests/controllers/test_match_excel_transfers.py` that applies a two-split Excel transaction to a matched bank transaction with category `[Savings]` fails because the category and splits are overwritten; the failing run is recorded under `.dev/active/0058-post-epic-cleanup/evidence/regression-testing/`.
- [x] AC2. `tests/controllers/test_transfer_guard.py` passes and covers `is_transfer_category` for `[Savings]`, ` [Savings] `, `[Savings]/Class`, `[]`, `Savings`, `Food:[x]`, and an empty string, and `holds_transfer` for a transfer at transaction level, at split level, and at neither level.
- [x] AC3. `tests/controllers/test_match_excel_transfers.py` passes and shows that after `apply_excel_splits` a bank transaction whose category is a transfer keeps its category and splits, a bank transaction with a transfer split line keeps its category and splits, and the return value equals the number of skipped pairs.
- [x] AC4. A test in `tests/controllers/test_match_excel_transfers.py` shows that a non-transfer pair in the same session receives the same splits and the same cleared category as before the change, and that a transfer paired with an Excel side that has no splits is not counted.
- [x] AC5. `tests/controllers/test_category_match_session_transfers.py` passes and shows that `auto_match` does not pair `Savings` with `[Savings]` and that `manual_match` to `[Savings]` still succeeds.

### Sidecar payload, contract, and desktop

- [x] AC6. `session.save` with target `merged_qif` returns `transfers_skipped` as an integer and with target `normalized_excel` returns `transfers_skipped` as `null`, verified by the updated tests in `tests/sidecar/test_sidecar_handlers_session.py` and a non-zero-count test in `tests/sidecar/test_sidecar_save_transfers.py`.
- [x] AC7. `contracts/sidecar-protocol/v1/methods/session.save.schema.json` declares `transfers_skipped` (integer or null, minimum 0) as a required property of `finished_result`, `contracts/sidecar-protocol/v1/examples/session.save.finished.json` includes it, and both the Python contract test `tests/sidecar/test_sidecar_contract.py` and the TypeScript contract test `tests/desktop/contracts/protocol-v1.contract.test.ts` pass against the updated files.
- [x] AC8. `PROTOCOL_VERSION` in `quicken_helper/sidecar/__init__.py` and the protocol version constant in `desktop/shared/protocol/v1-methods.ts` remain `1.0` (file check), and the spec records the reason in decision D4.
- [x] AC9. `tests/desktop/renderer/merge/rowFormat.test.ts` passes and shows that the save status line appends `Skipped N transfer transactions (left unchanged).` when `transfers_skipped` is a number greater than 0, and appends nothing when it is 0, absent, or not a number.

### QIF and CSV follow-ups

- [x] AC10. `tests/legacy/test_qif_writer_dates_tags.py` passes and shows that the digit-only date text `"2"` and `"99999999"` is written unchanged and that ISO, `MM/DD/YYYY`, `M/D'YY`, and `date` inputs produce the same output as before.
- [x] AC11. `tests/utilities/test_csv_profiles.py` passes and shows, for each CSV profile, that a tagged transaction writes its tag in the Tag column (Windows) or the Labels column (Mac), and that an untagged transaction writes an empty column; Pyright reports no error for the `-> None` annotations and no `except Exception` remains in `quicken_helper/utilities/csv_profiles.py` (Grep check).
- [x] AC12. The `L--Split--` item is recorded as dropped with its reason in this spec (section Out of Scope), and `quicken_helper/data_model/qif_parsers_emitters/qif_file_parser_emitter.py` and `quicken_helper/data_model/q_wrapper/q_transaction.py` are unchanged in the branch diff (`git diff main --stat` check).

### Code follow-ups

- [x] AC13. `tests/controllers/test_pipeline_step.py` passes and shows that a `PipelineStep` built with an unknown role raises `ValueError` whose message names the rejected role, and that each valid role constructs.
- [x] AC14. `ConversionRequest.__post_init__`, the nested `load` and `write` functions in `quicken_helper/controllers/conversion_pipeline.py`, and the nested `write_merged` and `write_normalized` functions in `quicken_helper/sidecar/handlers_session.py` have Google-style docstrings with `Args:` and `Returns:` sections where the function takes arguments or returns a value (file check during review).

### CI follow-ups

- [x] AC15. `.github/workflows/ci.yml` and `docs/developer-tooling.md` carry the revised cancellation wording stated in B6, and no text in either file states that push and dispatch runs always complete (Grep check).
- [x] AC16. The `Enforce Python coverage thresholds` step in `.github/workflows/ci.yml` reads only the `## Coverage Thresholds` section of `CLAUDE.md` and fails with a message when that heading is missing (file check); `CLAUDE.md` is unchanged in the branch diff.
- [x] AC17. In job `static-checks` of `.github/workflows/ci.yml`, `Verify poetry.lock is in sync` appears after `Cache virtualenv` and before `Install dependencies` (file check).
- [x] AC18. The result of `gh api repos/<owner>/quicken_helper/dependency-graph/sbom --jq .sbom.SPDXID` is recorded under `.dev/active/0058-post-epic-cleanup/evidence/other/` before the workflow change; when it returns a document, a `dependency-review` job matching B6 is present in `ci.yml` and in the `needs:` lists of `full-run-marker` and `ci-required-gate`, and `docs/developer-tooling.md` lists it; when it does not, no such job is present and the item is recorded as deferred with the check output.
- [x] AC19. **[CI]** Every `uses:` reference in `.github/workflows/` is pinned to a 40-character commit SHA, and the `Workflow lint` check passes on the pull-request run.
- [x] AC20. **[CI]** Every check of the `CI` workflow, including `CI Required Gate`, succeeds on the pull-request head; when the dependency-review job was added, its review step ran on the `pull_request` event and succeeded.

### Quality gates

- [x] AC21. Every new or modified production file, in Python and in TypeScript, reaches at least 85% line coverage and at least 75% branch coverage in the final-QA coverage run (`run-test-suite.sh pytest --cov --cov-branch` and `run-test-suite.sh jest --coverage`), changed lines lose no coverage, and no production file is excluded from measurement (`pyproject.toml` and `jest.config.cjs` gain no `omit` or `exclude` entry for a production path).
- [x] AC22. Every new or modified production, test, and script file ends at 800 logical lines or fewer, and `config/file-size-baseline.json` gains no entry (file check).
- [x] AC23. New and changed tests are deterministic: they create no temporary files, perform no real waits or sleeps, and make no network calls (review check of the test diff).
- [x] AC24. Every Python test file basename under `tests/` is unique (Glob check of `tests/**/test_*.py`).
- [x] AC25. The local toolchain passes in one clean pass: `poetry run black --check .`, `poetry run ruff check --no-fix`, `poetry run pyright` with 0 errors, the Python test suite, and the TypeScript stages `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, and the Jest suite.
- [x] AC26. **[CI]** The `quality-checks7 / Code Quality & Tests (3.13)` job, including `Enforce Python coverage thresholds`, succeeds on the pull-request run.

## Definition of Done

- [ ] Acceptance criteria documented and mapped to tests or demos
- [ ] Behavior matches acceptance criteria in all documented environments
- [ ] Tests updated/added (unit/integration as applicable)
- [ ] Edge cases and error handling covered by tests
- [ ] Docs updated (`docs/developer-tooling.md`)
- [ ] Telemetry/logging added or updated (not applicable)
- [ ] Toolchain pass completed (format → lint → type-check → test)

## Seeded Test Conditions (from potential)

- [ ] Unit coverage areas: transfer detection on transaction and split categories; apply result counts; date text parsing; CSV tag columns. QIF emission of split categories is dropped (see Out of Scope).
- [ ] Integration scenarios: none beyond the CI workflow run.
- [ ] CLI/API examples: sidecar `session.save` result payload with a skipped-transfer count.
