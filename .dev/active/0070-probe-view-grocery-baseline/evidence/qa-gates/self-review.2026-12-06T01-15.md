# Self-review against the policy-audit, code-review, and feature-audit templates (P3-T7, remediation cycle 1)

Timestamp: 2026-12-06T01-15
Command: git diff 31e0ea028d6401993e8132d82cf971756691e0bc...HEAD (walked against the three templates under SCRATCH/templates/), with sh SCRATCH/issue-70-r1-review-scan.sh over the lines added since the reviewed head
EXIT_CODE: 0
Head: 11b877c7134393f2f8969738e69f1896b3809fa0
Output Summary: 197 rows: 154 PASS, 0 FAIL, 42 N/A, 1 pending integration CI. Templates: `SCRATCH/templates/policy-audit.yyyy-MM-ddTHH-mm.md`, `SCRATCH/templates/code-review.yyyy-MM-ddTHH-mm.md`, `SCRATCH/templates/feature-audit.yyyy-MM-ddTHH-mm.md`; all three were present. Scope: 226 files changed against `BASE` in 25 commits; this cycle changed 10 production files and 15 test files since the reviewed head `6cb664d` (code head `87c1687`). No FAIL row was found, so P3-T1 to P3-T6 ran once.

Evidence referenced below, all under `evidence/qa-gates/` with the greatest stamp: `final-qc-python-static`, `final-qc-typescript-static`, `final-qc-pytest`, `final-qc-jest`, `coverage-comparison`, `invariants-privacy`, `ac-recheck`. Baselines: `evidence/baseline/pytest-baseline.2026-12-05T13-53.md`, `evidence/baseline/jest-baseline.2026-12-05T13-53.md`. A row that says "unchanged" refers to `self-review.2026-12-05T23-53.md`: no file behind that row changed in this cycle and the full gates pass on the head above.

## A. Policy audit template

### A0. Header, coverage evidence checklist, and cleanup

| # | Item | Status | Evidence |
|---|---|---|---|
| A0-1 | Python baseline coverage artifact | PASS | `pytest-baseline`: line 99.65%, branch 98.65%. |
| A0-2 | Python post-change coverage artifact | PASS | `final-qc-pytest`: line 99.71%, branch 98.84%. |
| A0-3 | TypeScript baseline coverage artifact | PASS | `jest-baseline`: 100% lines and branches. |
| A0-4 | TypeScript post-change coverage artifact | PASS | `final-qc-jest`: 100% lines and branches. |
| A0-5 | PowerShell baseline and post-change artifacts | N/A | No PowerShell file changed. |
| A0-6 | Per-language comparison summary | PASS | `coverage-comparison`: 44 file rows and 2 repo-wide rows, all PASS. |
| A0-7 | Temporary scripts deleted | PASS | Helper scripts are under SCRATCH, outside the repository; none is tracked. |
| A0-8 | Ongoing tooling scripts tested | N/A | No tooling script was added to the repository. |

### A1. General unit test policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A1-1 | Independence | PASS | The full pytest run uses `-n auto` and Jest uses parallel workers; both pass with zero failures. The added tests build their own fakes, in-memory seams, and in-memory SQLite databases. |
| A1-2 | Isolation | PASS | New tests are in mirrored files; each asserts one rule of one finding. |
| A1-3 | Fast execution | PASS | 3572 pytest tests in 34.58 seconds; 937 Jest tests in a 6-second launcher run. |
| A1-4 | Determinism | PASS | Injected clock in the BLS tests; fixed clock in the wiring tests; the App-level test delivers answers and the task end itself and uses no timer. The scan found no wall-clock read, sleep, or timer in the added lines. |
| A1-5 | Readability and maintainability | PASS | Descriptive names with docstrings or titles; Arrange, Act, Assert comments. |
| A1-6 | Baseline coverage documented | PASS | Rows A0-1 and A0-3. |
| A1-7 | No coverage regression | PASS | Repo-wide pytest +0.06 line, +0.19 branch against the baseline; Jest unchanged at 100%; no file row drops against the earlier comparison. |
| A1-8 | New code coverage at least 90% | PASS | Each of the 10 production files this cycle changed reads 100% line and 100% branch. |
| A1-9 | Comprehensive coverage | PASS | No uncovered statement or branch in any changed file. |
| A1-10 | Positive flows | PASS | `test_stored_result_without_exclusion_gives_an_eligible_item`, `test_run_without_loaded_qif_sends_one_judgment_request`, `test_cached_earlier_month_does_not_answer_a_later_published_month`, `starts the analysis only after both start-up reads are answered`. |
| A1-11 | Negative flows | PASS | `test_stored_result_with_exclusion_reason_gives_none`, `test_stored_result_of_another_item_gives_none`, `test_eligibility_is_none_for_a_stored_exclusion`, `test_correct_is_refused_while_the_list_file_is_invalid`. |
| A1-12 | Edge cases | PASS | `test_unchanged_item_set_stores_and_deletes_nothing`, `test_delete_transactions_with_no_key_writes_nothing`, `test_bounded_run_keeps_stored_transactions_outside_the_range`, `test_valid_load_writes_the_backup_once`, `a later report answer starts no second analysis`. |
| A1-13 | Error handling | PASS | `test_failed_request_writes_no_marker`, `test_invalid_backup_falls_back_to_default`, `shows the error when the analysis request is rejected`. |
| A1-14 | Concurrency | PASS | The busy rule is tested at the reducer, the view, and the application: `waits after a busy analysis start and starts again when a task ends`, `the analysis start waits when another task is running`. |
| A1-15 | State transitions | PASS | Reducer tests of the `opening` and `waiting` phases; `replays a buffered task end into the waiting phase`; two-run service tests of the reuse rule. |
| A1-16 | Clear failure messages | PASS | Assertions compare exact values (request counts, phases, written path lists, classes, flags). |
| A1-17 | Arrange, Act, Assert | PASS | Followed in the added tests. |
| A1-18 | Document intent | PASS | An AST check over the 19 Python files this cycle changed found 286 modules, classes, and functions and 0 without a docstring. |
| A1-19 | Avoid external dependencies | PASS | No network, process, or file-system call in the added tests; the model client is `FakeCategorizerLlm`. |
| A1-20 | Use mocks or stubs | PASS | `FakeRepository` (now with replace and delete), `FakeGroceryApi`, `FakeQuickenHelperApi` wrapped by `BusyRuleBridge`, in-memory file seams. |
| A1-21 | Environment stability, no temporary files | PASS | The scan of the added test lines for `tmp_path`, `tempfile`, `mkdtemp`, and `writeFileSync` returned no match. |
| A1-22 | Pre-submission review | PASS | This artifact. |

### A2. General code change policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A2-1 | Clarify the objective | PASS | `remediation-inputs.2026-12-06T00-08.md`: four findings and the notes. |
| A2-2 | Read existing change plans | PASS | `remediation-plan.2026-12-06T00-08.md`; single-pass preflight with one trivial fix (`evidence/other/preflight-fixes.2026-12-06T00-36.md`). |
| A2-3 | Document the plan | PASS | The plan was executed in task order; every task is checked off. |
| A2-4 | Simplicity first | PASS | Each finding is closed by a local rule: a marker row, a replace and a delete, a reuse predicate, one constructor, two reducer phases. |
| A2-5 | Reusability | PASS | `eligible_from_stored_result` reuses the construction token; the reconciliation helpers are module functions used by `run`; `releaseWaiting` and `leaveStarting` are reused by the new phases. |
| A2-6 | Extensibility | PASS | The port gained one method (`delete_transactions`) with its SQL and fake implementations in one task; the new function has keyword-only parameters. |
| A2-7 | Separation of concerns | PASS | `test_pure_grocery_modules_import_no_io_module` passes; the backup file is reached only through the injected seams. |
| A2-8 | Cohesive modules | PASS | No module gained a second concern. |
| A2-9 | File size tiers | PASS | `invariants-privacy` check 6: every production file is below 500 lines (maximum 491, `bls.py`). Two test files are above the 500-line guidance tier, at which no gate fails: `test_grocery_bls.py` (570) and `test_grocery_repository.py` (505). `v1-methods.ts` is unchanged at 784 (advisory tier). No file exceeds 800. |
| A2-10 | Public and internal | PASS | `eligible_from_stored_result`, `CHECKED_SOURCE_NAME`, and `BACKUP_SUFFIX` are in their `__all__` lists; helpers carry a leading underscore. |
| A2-11 | No circular dependencies | PASS | `npm run lint:arch` reports no violation; Pyright passes. |
| A2-12 | Descriptive names | PASS | No non-standard abbreviation in the added names. |
| A2-13 | Docs and docstrings | PASS | Row A1-18; the docstrings of the changed functions, classes, and modules state the new rules. |
| A2-14 | Comment why, not what | PASS | Comments state the decision at each new branch and loop (the source of the eligibility decision, the backup rule, the refusal of a correction, the busy answer). |
| A2-15 | Formatting | PASS | `final-qc-python-static`, `final-qc-typescript-static`. |
| A2-16 | Linting | PASS | Same artifacts: Ruff and ESLint, zero findings. |
| A2-17 | Type checking | PASS | Pyright `0 errors`; `tsc --noEmit` exit 0. |
| A2-18 | Testing | PASS | `final-qc-pytest`, `final-qc-jest`. |
| A2-19 | Full toolchain loop | PASS | One pass on head `11b877c7134393f2f8969738e69f1896b3809fa0`; no restart. |
| A2-20 | Explicit reporting | PASS | Commands and exit codes are in the task-check, phase-gate, and final-QC artifacts. |
| A2-21 | Summarize changes | PASS | Commits `a526908` (Phase 1) and `11b877c` (Phase 2) list the changes by module. |
| A2-22 | Design choices explained | PASS | Plan `## Binding Decisions` and DM-1; module and function docstrings. |
| A2-23 | Update supporting documents | PASS | The feature folder holds the plan, the inputs, and the evidence. The `CLAUDE.md` architecture note of the inputs file is not in this cycle (plan `## Open Questions / Notes`). |
| A2-24 | Provide next steps | PASS | S-25 and the CI-only checks are listed as pending integration CI. |

### A3. Language-specific code change policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A3-1 | Python: Black | PASS | `420 files would be left unchanged.` |
| A3-2 | Python: Ruff | PASS | `All checks passed!` |
| A3-3 | Python: Pyright | PASS | `0 errors, 0 warnings, 0 informations` |
| A3-4 | Python: Pytest | PASS | 3572 passed, 0 failed. |
| A3-5 | Python: strong typing | PASS | No `Any` type in the added production lines (the one scan match is the word in a docstring sentence of `exclusion.py`). |
| A3-6 | Python: dataclasses for value objects | PASS | Unchanged; the marker row reuses `PriceCacheEntry`. |
| A3-7 | Python: Protocols for interfaces | PASS | `GroceryRepository` in `ports.py` gained `delete_transactions`. |
| A3-8 | Python: no utility classes | PASS | The new helpers are module-level functions or methods of their class. |
| A3-9 | Python: specific exceptions | PASS | The one new `except` clause names `ListValidationError`; the scan found no broad clause. |
| A3-10 | Python: logging over print | PASS | No `print(` in the added lines; two new log calls (`info` count of removed transactions, `warning` for a rejected backup) hold no item text, amount, or path. |
| A3-11 | Python: invariants at construction | PASS | `EligibleItem` is still built only with the module-private token; `test_direct_eligible_item_construction_raises` passes unchanged. |
| A3-12 | Python suppressions | PASS | The scan found no `noqa`, `type: ignore`, `pyright: ignore`, or `pragma: no cover` in the added lines. |
| A3-13 | TypeScript: Prettier, ESLint, tsc, dependency-cruiser | PASS | `final-qc-typescript-static`. |
| A3-14 | TypeScript suppressions and `any` | PASS | The scan found no `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, or `any` in the added lines. |
| A3-15 | TypeScript layers | PASS | The two changed renderer files import only renderer and shared modules; `invariants-privacy` checks 13 and 14. |
| A3-16 to A3-31 | PowerShell 3B.1 to 3B.4 (16 items) | N/A | No PowerShell file changed. |
| A3-32 to A3-37 | Bash 3C.1 and 3C.2 (6 items) | N/A | No Bash script changed in the repository. |
| A3-38 | JSON: formatting tool | N/A | This repository has no `format_json` tool; no JSON file changed in this cycle. |
| A3-39 | JSON: schema validation | PASS | Unchanged; the contract tests pass in the full run. |
| A3-40 | JSON: required `$schema` | PASS | Unchanged; no schema file changed in this cycle. |
| A3-41 | JSON: strict JSON | PASS | Unchanged. |
| A3-42 | JSON: deterministic key order | N/A | The repository does not sort contract keys. |

### A4. Language-specific unit test policy

| # | Item | Status | Evidence |
|---|---|---|---|
| A4-1 | Use Pytest | PASS | Run through the launcher. |
| A4-2 | Coverage expectation | PASS | Changed files 100%; repo-wide 99.71% line, 98.84% branch. |
| A4-3 | Focused unit tests | PASS | Row A1-2. |
| A4-4 | Mocking sparingly | PASS | Fakes at the port boundary; the wiring tests run the composed service over in-memory SQLite. |
| A4-5 | Organization | PASS | New files `tests/grocery/test_grocery_analysis_reconcile.py`, `test_grocery_analysis_rejudge.py`, `test_grocery_wiring_judgment.py`, and `tests/desktop/renderer/app.startup-busy.test.tsx` mirror their packages. |
| A4-6 | Naming conventions | PASS | `test_grocery_*` basenames; no collision. |
| A4-7 | Docstrings and comments | PASS | Row A1-18. |
| A4-8 | Toolchain: Pytest | PASS | Row A3-4. |
| A4-9 | No alternative test runner | PASS | Pytest and Jest only, both through the launcher. |
| A4-10 to A4-22 | PowerShell 4B.1 to 4B.4 (13 items) | N/A | No PowerShell test changed. |

## B. Code review template

| # | Item | Status | Evidence |
|---|---|---|---|
| B-1 | Findings table: Blocker or Major findings | PASS | None open. The four findings of the first review are closed in section D. |
| B-2 | Findings table: Minor and Info | PASS | Info: two test files above the 500-line guidance tier. Info, carried over and outside this cycle: cancellation checks in the slow part of the run, the BLS period in the report item, the `CLAUDE.md` architecture list, `v1-methods.ts` at 784 lines. |
| B-3 | Python: what changed well | PASS | The stored state is reconciled with the current item set in one place (`run`), and a replace of one transaction is one database transaction. |
| B-4 | Python: typing and API notes | PASS | Pyright strict, 0 errors. API changes: `GroceryRepository.delete_transactions` (new port method, both implementations updated), `store_transaction` now replaces the lines of its transaction key, `eligible_from_stored_result` (new, additive), `BACKUP_SUFFIX` and `CHECKED_SOURCE_NAME` (new constants). No existing signature changed. |
| B-5 | Python: error handling and logging | PASS | Rows A3-9 and A3-10; `test_removed_count_is_logged_without_data` and `test_invalid_backup_falls_back_to_default` check the log records. |
| B-6 | TypeScript: what changed well | PASS | The start-up order is a reducer rule with two named phases, so the view code is unchanged apart from comments. |
| B-7 | TypeScript: type safety and maintainability | PASS | `AnalysisPhase` is a closed union; the new state fields are readonly booleans. |
| B-8 | TypeScript: error handling and logging | PASS | A busy answer to the analysis start is a waiting state without an alert; another rejection keeps the `failed` phase with its text. |
| B-9 | PowerShell implementation audit | N/A | No PowerShell change. |
| B-10 | C# implementation audit | N/A | No C# code in the repository. |
| B-11 | Test quality: determinism | PASS | Row A1-4. |
| B-12 | Test quality: isolation | PASS | Row A1-2. |
| B-13 | Test quality: speed | PASS | Row A1-3. |
| B-14 | Test quality: diagnostics | PASS | Row A1-16. |
| B-15 | No secrets in code | PASS | Privacy scanner tree and range modes exit 0; the tests use the synthetic key constant of `grocery_wiring_support.py`. |
| B-16 | No unsafe subprocess or command construction | PASS | The scan found no `subprocess`, `os.system`, `eval(`, or `exec(` in the added production lines. |
| B-17 | Input validation at boundaries | PASS | A correction is refused while the working list file is invalid; the backup text is validated before it is used. |
| B-18 | Error handling remains explicit | PASS | Row A3-9. |
| B-19 | Configuration and path handling is safe | PASS | The backup path is the configured list path plus a constant suffix, so it lies beside the working file under the user data directory. |
| B-20 | Research log | N/A | No external research was needed. |
| B-21 | Pre-Mortem review checks (plan) | PASS | Each finding has a composition test (section D); the upstream diff is exactly `exclusion.py` (`invariants-privacy` check 10); every changed production file is at 100% (`coverage-comparison`); the port, its SQL implementation, and its fake changed in one task. |

## C. Feature audit template

Work mode: `full-feature`; sources `spec.md` and `user-story.md`. Base: `epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc`.

### C1. `spec.md` acceptance criteria (in file order)

| # | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| C1-1 | Probe report text parity | PASS | Unchanged. |
| C1-2 | Legacy tests and `qdx_probe.py` unchanged | PASS | `invariants-privacy` check 3. |
| C1-3 | Missing QDX returns -32003 | PASS | Unchanged. |
| C1-4 | Finished paths and error mapping | PASS | Unchanged. |
| C1-5 | Schemas and examples for six methods | PASS | Unchanged; no contract file changed in this cycle. |
| C1-6 | Added methods subset on both sides | PASS | Unchanged. |
| C1-7 | Protocol version 1.0, no existing method schema modified | PASS | `invariants-privacy` check 9. |
| C1-8 | `List` and `Judgment` tagging (S-8) | PASS | Re-checked in P3-T6. `test_fallback_line_is_judged_again_by_a_later_run`, `test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_after_a_key_is_stored`. |
| C1-9 | Deposit inheritance | PASS | Unchanged tests plus `test_deposit_after_a_rejudged_item_inherits_the_new_class`. |
| C1-10 | Organic, premium brand, chicken nuggets | PASS | Unchanged. |
| C1-11 | `grocery.lists.correct` | PASS | Unchanged tests plus `test_correct_is_refused_while_the_list_file_is_invalid`. |
| C1-12 | Baseline resolution order (S-12) | PASS | Re-checked in P3-T6. `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_unpublished_purchase_month_requests_once_inside_refresh_age`. |
| C1-13 | BLS v1 and v2, fallbacks | PASS | Unchanged tests plus `test_failed_request_writes_no_marker`. |
| C1-14 | Unit conversion and reasons | PASS | Unchanged. |
| C1-15 | Line arithmetic and research example | PASS | Unchanged. |
| C1-16 | Partition and mismatch (S-16) | PASS | Re-checked in P3-T6. The three case tests of `test_grocery_analysis_reconcile.py` and the replace and delete tests of `test_grocery_repository.py`. |
| C1-17 | `hypothesis` properties | PASS | Unchanged. |
| C1-18 | Storage through migrations, `Decimal` read-back | PASS | Unchanged; no migration changed (the marker row uses the existing price cache table). |
| C1-19 | Disabled setting | PASS | Unchanged. |
| C1-20 | Judgment payload fields | PASS | Unchanged test plus the payload assertions of `test_run_without_loaded_qif_sends_one_judgment_request`. |
| C1-21 | Grocery report view | PASS | `tests/desktop/renderer/grocery/` with the new reducer and view tests. |
| C1-22 | Probe view | PASS | Unchanged. |
| C1-23 | Per-file coverage thresholds | PASS | `coverage-comparison`: every row PASS. |
| C1-24 | No `float`, fixed-point decimals | PASS | `invariants-privacy` check 4: six matches, none on a money or price path. |
| C1-25 | Synthetic data, files not committed, CI `Privacy scan` (S-25) | pending integration CI | Local parts pass (`invariants-privacy` checks 1, 2, 5). The criterion stays unchecked. |
| C1-26 | `lint:arch`, bridge unchanged, file size | PASS | `final-qc-typescript-static`; `invariants-privacy` checks 6 and 13. |

### C2. `spec.md` Definition of Done

| # | Item | Status | Evidence |
|---|---|---|---|
| C2-1 | Acceptance criteria documented and mapped to tests | PASS | Plan `## Acceptance Traceability`; `ac-recheck`. |
| C2-2 | Behavior matches acceptance criteria on Windows | PASS | Both full gates ran locally on Windows with zero failures. |
| C2-3 | Tests updated or added (unit and contract) | PASS | 34 more pytest tests and 7 more Jest tests than on the reviewed head. |
| C2-4 | Edge cases and error handling covered | PASS | Rows A1-12 and A1-13. |
| C2-5 | Docs updated (feature folder) | PASS | Plan, inputs, and evidence under the feature folder. |
| C2-6 | Logging added per Implementation Strategy | PASS | Row A3-10. |
| C2-7 | Toolchain passes in the `CLAUDE.md` order | PASS | The four final-QC artifacts on one head. |

### C3. `user-story.md` acceptance criteria (in file order)

| # | Criterion (abbreviated) | Status | Evidence |
|---|---|---|---|
| C3-1 | Probe path fields and Browse buttons | PASS | Unchanged. |
| C3-2 | Report text equals `run_probe`; CLI tests unchanged | PASS | Rows C1-1, C1-2. |
| C3-3 | CLI summary lines | PASS | Unchanged. |
| C3-4 | Inline missing-QDX error | PASS | Unchanged. |
| C3-5 | Analysis starts on open | PASS | `invokes grocery.analysis.run once on open across a re-render` keeps its assertions; the start now follows the two start-up read answers. |
| C3-6 | Classification and source tag per item | PASS | Row C1-8. |
| C3-7 | Deposit classification | PASS | Row C1-9. |
| C3-8 | Organic and premium-brand equivalents | PASS | Row C1-10. |
| C3-9 | Correction updates the list file | PASS | Row C1-11. |
| C3-10 | Baseline source per necessary item | PASS | Row C1-12. |
| C3-11 | Pack sizes and estimated lines | PASS | Row C1-14. |
| C3-12 | Bucket definitions | PASS | Row C1-15. |
| C3-13 | Exact sums and mismatch error (U-13) | PASS | Re-checked in P3-T6. Row C1-16. |
| C3-14 | Analysis-off state | PASS | Unchanged. |
| C3-15 | LLM receives description and merchant only | PASS | Row C1-20. |
| C3-16 | Exact decimals, no export | PASS | Unchanged. |
| C3-17 | User data stays local; repository holds synthetic examples | PASS | `invariants-privacy` checks 1, 2, 5; the backup file is written beside the working file and is not tracked. |
| C3-18 | Protocol version 1.0 with schemas, examples, and contract tests | PASS | Rows C1-5 to C1-7. |

## D. Findings of the inputs file, DM-1, and the optional task

| # | Item | Status | Closing tests and evidence |
|---|---|---|---|
| D-1 | Finding 1 part (a): a fallback line is not reused | PASS | P1-T4: `test_fallback_line_is_judged_again_by_a_later_run`, `test_confident_judgment_line_is_reused`, `test_deposit_after_a_rejudged_item_inherits_the_new_class`. |
| D-2 | Finding 1 part (b): a judgment is reachable in the delivered wiring | PASS | P1-T5: the four `eligible_from_stored_result` tests. P1-T6: `test_eligibility_is_built_from_the_stored_result_without_a_loaded_transaction`, `test_foreign_mapping_value_counts_as_not_loaded`, `test_eligibility_is_none_for_a_stored_exclusion`, `test_eligibility_is_none_for_a_correction_without_a_stored_result`. P1-T7: `test_run_without_loaded_qif_sends_one_judgment_request`, `test_fallback_line_is_judged_after_a_key_is_stored`. |
| D-3 | Finding 2: the BLS cache and a later published month | PASS | P1-T1: `test_cached_earlier_month_does_not_answer_a_later_published_month`, `test_unpublished_purchase_month_requests_once_inside_refresh_age`, `test_fresh_earlier_month_without_marker_is_requested`, `test_marker_without_cached_month_is_requested`, `test_failed_request_writes_no_marker`. |
| D-4 | Finding 3: stale rows in the report | PASS | P1-T2: `test_delete_transactions_removes_summaries_and_rows`, `test_delete_transactions_with_no_key_writes_nothing`, and the replace tests of `store_transaction`. P1-T3: `test_item_leaving_the_set_removes_its_row_and_keeps_status_ok`, `test_repaired_order_moves_rows_and_removes_the_old_summary`, `test_unpaired_order_removes_rows_and_summary`, `test_bounded_run_keeps_stored_transactions_outside_the_range`. The delete statements first run on Postgres in the integration lane (pending integration CI). |
| D-5 | Finding 4: the start-up analysis and the busy rule | PASS | P2-T1: the four new reducer tests and `starts the analysis again after a busy answer when a task finishes`. P2-T2: `no view shows a busy error after start-up`, `the analysis start waits when another task is running`; both fail on the reducer of `a526908` (`evidence/other/task-check.P2-T2.2026-12-06T01-04.md`). `app.tsx` and `OrdersView.tsx` are unchanged. |
| D-6 | DM-1: one additive upstream function | PASS | Accepted by the orchestrator in the delegation. `quicken_helper/categorization/exclusion.py` gained `eligible_from_stored_result` only; no existing symbol changed; no other upstream file changed (`invariants-privacy` check 10). |
| D-7 | Optional task P1-T8 (FR-17) and the evidence note on `float` | PASS | P1-T8 ran on the orchestrator's decision: `test_invalid_file_uses_the_backup_across_store_instances`, `test_valid_load_writes_the_backup_once`, `test_invalid_backup_falls_back_to_default`, `test_correct_is_refused_while_the_list_file_is_invalid`. The `float` count is corrected in `invariants-privacy` check 4. |

## Result

- Rows: 197. PASS rows: 154. FAIL rows: 0. N/A rows: 42 (PowerShell, Bash, C#, and tooling this repository does not have). Pending integration CI: 1 (C1-25).
- Acceptance criteria status: `spec.md` 32 of 33 checkbox items checked; `user-story.md` 18 of 18. Remaining: S-25, the synthetic-data criterion that includes the CI `Privacy scan` job (pending integration CI).
- Also pending integration CI, outside the checkbox items: `Desktop packaging smoke` and `Postgres integration (Linux)`, which is the first run of the new delete statements on Postgres.
- Fail-before statements: the P2-T2 tests were run against the earlier reducer and failed. For P1-T1, P1-T3, and P1-T4 the pre-change failure rests on the reviewer's reproductions in the inputs file; those runs were not repeated in this cycle.
