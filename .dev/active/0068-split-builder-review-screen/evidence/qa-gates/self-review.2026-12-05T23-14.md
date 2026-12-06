# Self-Review - Issue 68 [P5-T6]

Timestamp: 2026-12-05T23-14
Command: walk of the policy-audit, code-review, and feature-audit checklists (`.dev/templates/policy_audit/` is absent on the branch, so the checklists of `.claude/agents/feature-review.md` and the row set of the earlier children's self-reviews are used) against `git diff 31e0ea028d6401993e8132d82cf971756691e0bc HEAD` plus the staged Phase 5 changes; `python SCRATCH/issue-68-review-scan.py 31e0ea028d6401993e8132d82cf971756691e0bc` (docstrings, loop comments, tokens, logical line counts); `git log --format="%h %ae %(trailers:key=Claude-Session,valueonly)" 31e0ea028d6401993e8132d82cf971756691e0bc..HEAD`; the `grep` searches named in the rows
EXIT_CODE: 1
Output Summary: 109 rows: 101 PASS, 1 FAIL, 7 N/A. One code finding was found and fixed before this artifact: two `region` landmarks named `Review` on one page (Orders view and the new review view); the review view region is now `Split review`, with a new App test, and the final QA loop was re-run from P5-T1 (pass 3, clean). Open FAIL (row E.6): commits `607b4e2` and `632a174` of this branch carry a `Claude-Session` trailer, which the epic owner rules forbid; the fix rewrites pushed history and needs a forced push of the child branch, which this executor run may not perform, so it is escalated to the orchestrator. Non-blocking Warning: `desktop/shared/protocol/v1-methods.ts` is at 757 logical lines (700-line advisory tier).

Evidence referenced below (all under `evidence/`): `qa-gates/final-qc-python-static.2026-12-05T23-05.md`, `qa-gates/final-qc-pytest.2026-12-05T23-06.md`, `qa-gates/final-qc-typescript-static.2026-12-05T23-06.md`, `qa-gates/final-qc-jest.2026-12-05T23-07.md`, `qa-gates/coverage-comparison.2026-12-05T23-07.md`, `qa-gates/privacy-scan.2026-12-05T23-08.md`, `other/final-qa-restart.2026-12-05T23-02.md`, `other/upstream-reconciliation.2026-12-05T13-53.md`.

## Final QA loop history

| Pass | Result | Restart cause |
|---|---|---|
| 1 | gates clean | Region-name finding (duplicate `Review` landmark) found before the self-review; `ReviewView.tsx` fix and a new App test |
| 2 | not clean | `npm run format:check` exit 1 on `tests/desktop/renderer/app.test.tsx`; Prettier rewrite |
| 3 | clean | none |

## Policy audit template

### 1. General unit test policy

| Requirement | Status | Evidence |
|---|---|---|
| 1.1 Independence | PASS | Each test builds its own `create_memory_database`, fakes, and fake port; the suite passes under `pytest -n auto` (3276 passed) and Jest workers (810 passed). |
| 1.1 Isolation | PASS | One behavior per test; `tests/splits/` mirrors `quicken_helper/splits/`, sidecar tests mirror their modules. |
| 1.1 Fast execution | PASS | pytest session 37.96 s for 3276 tests; Jest 4.298 s for 810 tests. |
| 1.1 Determinism | PASS | Injected clock in the repository and service; Hypothesis with `derandomize=True, database=None`; scan for `tmp_path`, `tempfile`, `time.sleep`, `setTimeout`, `Date.now` in the new test and production files: 0 hits. |
| 1.1 Readability and maintainability | PASS | Descriptive test names, a docstring per Python test, Arrange-Act-Assert comments; shared builders in `split_factories.py`, `upstream_factories.py`, `review_fakes.py`, `review_harness.py`, `reviewViewFixtures.ts`. |
| 1.2 Baseline coverage documented | PASS | Phase 0: pytest 99.65% line, 98.65% branch; Jest 100% on every metric. |
| 1.2 No coverage regression | PASS | pytest 99.69% and 98.73%; Jest 100% on every metric; `coverage-comparison.2026-12-05T23-07.md` shows no drop per file. |
| 1.2 Changed files meet thresholds | PASS | 21 Python and 10 TypeScript production files; lowest figure `components.py` branch 95.00%. |
| 1.2 New code coverage | PASS | Every new production file is at 100% line; branch 100% except `components.py` 95.00%. |
| 1.2 Comprehensive coverage | PASS | No uncovered line in a new or modified production file. |
| 1.2 Positive flows | PASS | Allocation, grouping modes, memo forms, persistence, approval, edits, review view flows. |
| 1.2 Negative flows | PASS | Sub-cent input, unknown category, refund item edit, forbidden tag characters, malformed params (-32602), unknown keys (-32002). |
| 1.2 Edge cases | PASS | Zero weights, negative totals, ties, omitted operands, small and large negative residuals, null date, rows result without `rows`. |
| 1.2 Error handling | PASS | `StorageUnavailableError` (-32002 `storage`), database failure (-32003), settings errors, renderer error display and `qif_loaded` message. |
| 1.2 Concurrency | PASS | Busy rejection during the build task (`test_review_methods_busy_during_build_task`, -32007) and cancellation (`test_cancelled_build_keeps_earlier_transactions_committed`); no new thread or lock. |
| 1.2 State transitions | PASS | One test per SB21 transition row; rebuild keeps or resets `approved` per fingerprint. |
| 1.3 Clear failure messages | PASS | Plain value assertions on named fields. |
| 1.3 Arrange-Act-Assert | PASS | Section comments in the new tests. |
| 1.3 Document intent | PASS | Docstring per Python test; Jest titles state the behavior. |
| 1.4 Avoid external dependencies | PASS | In-memory SQLite; fake sources and fake port; the Postgres test change is integration-lane and runs in CI only. |
| 1.4 Use mocks or stubs | PASS | Fakes at the order, categorizer, settings, and renderer port boundaries. |
| 1.4 Environment stability | PASS | No temporary file, wall-clock wait, or network call. |
| 1.5 Pre-submission review | PASS | This artifact. |

### 2. General code change policy

| Requirement | Status | Evidence |
|---|---|---|
| 2.1 Clarify the objective | PASS | Issue 68; `spec.md` (SB1 to SB28) and `user-story.md`. |
| 2.1 Read existing change plans | PASS | `plan.2026-12-03T12-08.md`, preflight-cleared (`preflight-clearance.2026-12-05T14-20.md`). |
| 2.1 Document the plan | PASS | Plan with checked tasks; deviations recorded in evidence. |
| 2.2 Simplicity first | PASS | Pure allocation core in small modules; repository, adapter, and service separated; no inheritance hierarchy. |
| 2.2 Reusability | PASS | `allocate_cents` is the single allocation primitive; the view reuses `callMethod`, `useMergeApi`, `useSidecarTask`, `createActionRunner`, `TaskStatusBar`. |
| 2.2 Extensibility | PASS | `ReviewSources` of callables; keyword parameters with defaults; split mode passed in. |
| 2.2 Separation of concerns | PASS | Pure builder (`quicken_helper/splits/`) free of I/O; storage in `repository.py`; protocol mapping in `payloads_review.py` and `handlers_review.py`. |
| 2.3 Cohesive modules | PASS | `review_records.py` holds the repository record types so `repository.py` stays below 500 lines. |
| 2.3 At or below the 800-line hard limit | PASS | No file above 800. No new production file at or above 500 (largest `service.py` 470). Warning, non-blocking: `desktop/shared/protocol/v1-methods.ts` 757 logical lines (700-line advisory tier). New test file `tests/sidecar/test_sidecar_handlers_review.py` 612 (guidance tier only). |
| 2.3 Public versus internal | PASS | Underscore-prefixed helpers; package `__init__.py` documents the package. |
| 2.3 No circular dependencies | PASS | `npm run lint:arch` 0 violations; the full pytest run imports every module. |
| 2.4 Descriptive names | PASS | No non-standard abbreviation in the diff. |
| 2.4 Docs and docstrings | PASS | Scan of the 17 new and 3 modified Python production modules: every module, class, and function has a docstring. TSDoc on the exported symbols of `desktop/renderer/review/` and `v1-review.ts`. |
| 2.4 Comment why, not what (loop intent) | PASS | Every `for` and `while` loop has an intent comment; in `allocation.py` (`for index in ranking[:leftover]`) and `model.py` (`for charge in self.charges`) the comment heads the two-statement block above the loop. |
| 2.5 Formatting | PASS | Black and Prettier, 0 findings (pass 3). |
| 2.5 Linting | PASS | Ruff and ESLint, 0 findings. |
| 2.5 Type checking | PASS | Pyright `0 errors, 0 warnings, 0 informations`; tsc 0 errors. |
| 2.5 Testing | PASS | pytest 3276 passed, 0 failed; Jest 810 passed, 0 failed. |
| 2.5 Full toolchain loop | PASS | Pass 3 completed every stage without a failure or rewrite, including `npm run lint:arch` and `npm run build:renderer`. |
| 2.5 Explicit reporting | PASS | One static artifact per language and one artifact per test gate. |
| 2.6 Summarize changes | PASS | Phase commit messages; this artifact. |
| 2.6 Design choices explained | PASS | Module docstrings cite the SB decisions and the reconciliation conflicts. |
| 2.6 Update supporting documents | N/A | No plan task or Definition of Done item changes `README.md` or `docs/`. |
| 2.6 Provide next steps | PASS | The CI-dependent criteria and the trailer escalation are listed below. |

### 3A. Python code change policy

| Requirement | Status | Evidence |
|---|---|---|
| Black, Ruff, Pyright, pytest | PASS | Pass 3 artifacts. |
| Strong typing | PASS | Pyright strict, 0 errors; no `Any` in the new production modules (scan; `Any` occurs only in the pre-existing text of `context.py` and `dispatcher.py`). |
| Dataclasses for value objects | PASS | Frozen dataclasses with `__post_init__` validation in `model.py` and `review_records.py`. |
| Protocols for interfaces | PASS | `ReviewSources` carries the upstream callables; no utility class. |
| Avoid utility classes | PASS | Helpers are module functions. |
| Specific exceptions | PASS | `SubCentAmountError`, `ReviewValidationError`, `ReviewStateError`, `ReviewStorageError`; no bare or broad `except` in the new modules (scan; `except Exception` is pre-existing dispatcher text). |
| Logging over print | PASS | No `print` call (the scan hits are `compute_input_fingerprint(`); module loggers via `logging.getLogger(__name__)`. |
| Invariants at construction | PASS | `__post_init__` checks in the split model; amounts validated as finite `Decimal`. |
| Suppression tokens | PASS | 0 `noqa`, `type: ignore`, `pyright: ignore` in the changed files; the one `eslint-disable` in `protocol-v1.contract.test.ts` is pre-existing and not in the diff. |

### 3 (TypeScript) code change policy

| Requirement | Status | Evidence |
|---|---|---|
| Prettier, ESLint, tsc, dependency-cruiser, Jest | PASS | Pass 3 artifacts. |
| Strong typing, no `any`, no unjustified assertion | PASS | ESLint strict-type-checked, 0 findings. |
| Layer rules | PASS | `desktop/renderer/review/` imports renderer and shared modules only; `v1-review.ts` imports nothing; 0 violations. |
| Error handling | PASS | Sidecar errors shown in the status alert; `qif_loaded` message; a `review.rows.list` result without `rows` handled without throwing. |
| Accessibility of landmarks | PASS | After the fix, region names on the page are unique (`Split review` and the Orders `Review`); asserted by `renders the Split review view with a region name distinct from the Orders review`. |
| No new runtime dependency | PASS | `package.json` and `pyproject.toml` unchanged in the diff. |

### 3B, 3C PowerShell and Bash; 3D JSON

| Requirement | Status | Evidence |
|---|---|---|
| PowerShell sections | N/A | No PowerShell file in the diff. |
| Bash sections | N/A | No Bash file in the diff. |
| JSON tooling and structure | PASS | Method schemas, `review.schema.json`, and examples validated by `test_contract_completeness`, `test_every_example_validates`, and the Ajv contract tests. |

### 4A. Python unit test policy; TypeScript unit tests

| Requirement | Status | Evidence |
|---|---|---|
| Use Pytest; no alternative runner | PASS | Launcher `pytest` suite only. |
| Coverage expectation | PASS | Repository totals 99.69% and 98.73% against 85% and 75%. |
| Focused unit tests | PASS | One behavior per test. |
| Mocking sparingly | PASS | Real builder, repository, and in-memory database in service and handler tests; fakes only at upstream boundaries. |
| Organization | PASS | `tests/splits/`, `tests/sidecar/`, `tests/desktop/renderer/review/` mirror production; no colocated test; unique basenames (`test_splits_*`). |
| Naming conventions | PASS | `test_<behavior>` names. |
| Docstrings and comments | PASS | Docstring per test. |
| Jest tests | PASS | jsdom, fake port, fake timers; `reviewSourceScan.test.ts` forbids `window`, index lookups, Node or Electron imports, and numeric parsing. |

### 7. Code quality checks and CI cross-check

| Requirement | Status | Evidence |
|---|---|---|
| Local code quality checks | PASS | Pass 3 artifacts, every exit code 0. |
| CI cross-check | N/A | Fast-mode epic child: no pull request and no CI run exists for this head; CI figures come from the integration pull request into `main`. |
| Removed or skipped tests | PASS | No test removed or skipped; existing tests updated only as the plan's dispositions state (counts 42 to 50, 37 to 44, 34 to 41, 17 to 19). |
| Coverage exclusions | PASS | `jest.config.cjs` gains the `reviewProductionFiles` threshold list and no exclusion; `pyproject.toml` unchanged. |
| Evidence location compliance | PASS | Every evidence file is under `<FEATURE>/evidence/<kind>/`; nothing under `artifacts/` is tracked by the diff. |

## Code review template

| Check | Status | Evidence |
|---|---|---|
| Findings table | PASS | One code finding (Minor, accessibility, duplicate `Review` region name), fixed; no open Blocking or Major code finding. |
| Python implementation audit: typing and API | PASS | See 3A. |
| Python implementation audit: error handling and logging | PASS | Flag reasons logged at INFO with the transaction key and codes only (`test_build_logs_flag_reasons_with_transaction_key_only`); the repository logs a storage failure at WARNING with the exception type name only. The flag log line sits in `ReviewService.build_transaction`, which the build handler calls. |
| TypeScript implementation audit | PASS | See the TypeScript table. |
| Test quality: determinism, isolation, speed, diagnostics | PASS | See section 1. |
| No secrets in code | PASS | Privacy scan PRV counts 0; no credential handling in the diff. |
| No unsafe subprocess or command construction | PASS | No `subprocess` in the production diff. |
| Input validation at boundaries | PASS | Param readers in `payloads_review.py` reject missing and extra properties; tag and category validation in the service. |
| Error handling remains explicit | PASS | One mapping context manager in `handlers_review.py` per the conflict 10 table. |
| Configuration and path handling is safe | PASS | Split mode written through `update_settings`; no file path handling. |
| Money never in binary floating point | PASS | No `float` in the new production code (scan hits are docstring text); `ExactDecimal(18, 2)` columns; amounts serialized with `format(value, "f")`; the renderer applies no numeric conversion (`reviewSourceScan.test.ts`). |
| Determinism rule | PASS | `built_at` and `approved_at` come from the injected clock; fingerprint is SHA-256 over canonical JSON. |
| Static imports for the frozen sidecar | PASS | No `importlib` or dynamic import in the new modules. |

## Epic Owner Rules (`.dev/epics/all-in-one-helper/epic.md`) and Phase 0 owner rules

| Rule | Status | Evidence |
|---|---|---|
| E.1 No personal data; public repository | PASS | Synthetic fixtures only (`Example Store`, `Example Widget`, `txn-0001`, `-42.10`); privacy scan tree mode exit 0; manual read in `privacy-scan.2026-12-05T23-08.md`. |
| E.2 Profile, database, and tokens outside the repository | PASS | No data or database file added; the review repository opens the orders database of the user data directory at run time. |
| E.3 LLM data allowlist | N/A | This child sends nothing to a model. |
| E.4 Exact decimal money | PASS | Money row above. |
| E.5 Minimize interaction; flag for review | PASS | Closed SB12 flag set; uncertain rows get splits and a flag. |
| E.6 Commits: noreply email and no session-link trailer | FAIL | Every commit uses the noreply email, but `git log --format="%h %ae %(trailers:key=Claude-Session,valueonly)"` over the merge-base range shows a `Claude-Session` trailer on `607b4e2` (P3-T1) and `632a174` (P3-T2), both already pushed. Removing the trailers rewrites pushed history and needs a forced push of `feature/split-builder-review-screen-68-r1`; hooks deny a forced push and it is outside this executor run, so the finding is escalated to the orchestrator. The Phase 5 commit carries no such trailer. |
| E.7 Windows target, per-file thresholds, no temporary files, waits, or network in tests | PASS | Per-file coverage comparison; determinism row. |
| E.8 Template tools Author field | N/A | No template tool file in the diff. |
| P0.1 No stored review flags on orders | PASS | Flags and `review_state` live on `split_builds` keyed by `transaction_key`; no order table or order record changes. |
| P0.2 An unreconciled order is not stored | PASS | This child stores no order; an unreconciled order yields a flagged split build without splits. |
| P0.3 OrderImportService saves each order in its own transaction | N/A | Not touched by this child. |
| P0.4 Interface conflicts handled as plan revisions | PASS | The 14 conflicts of the reconciliation record were resolved in plan version 0.5 before execution. |

## Feature audit template

| Check | Status | Evidence |
|---|---|---|
| Scope and baseline | PASS | BASE `31e0ea028d6401993e8132d82cf971756691e0bc` (integration tip, unchanged); every changed path belongs to a plan task or to the recorded region fix. |
| Acceptance criteria inventory | PASS | `spec.md`: 22 Acceptance Criteria, 7 Definition of Done, 4 Seeded Test Conditions; `user-story.md`: 11 Acceptance Criteria. |
| Acceptance criteria mapped to tests | PASS | Each spec criterion names its test kind; 15 named tests of the plan's AC tasks confirmed present by search (allocation, property, memo, logging, cancellation, busy, schema pins, handshake, defaults, cascade, fingerprint). |
| Acceptance criteria evaluation | PASS | Every criterion except the two marked `(pending integration CI)` is verified by local evidence. |
| Acceptance criteria check-off | PASS | `spec.md` 31 checked, 2 unchecked (both `(pending integration CI)`); `user-story.md` 11 checked, 0 unchecked. |
| Upstream reconciliation recorded | PASS | `upstream-reconciliation.2026-12-05T13-53.md` sections A1 to A5; resolved symbols in the plan's Required References. |

## Finding fixed in this review

| Severity | File | Finding | Fix | Verification |
|---|---|---|---|---|
| Minor | `desktop/renderer/review/ReviewView.tsx` | Two `region` landmarks named `Review` on one page (`OrdersView` inner section and `ReviewView`); landmark names must be unique. | Region renamed `Split review`, with a comment. `OrdersView.tsx` unchanged. | New App test; loop pass 3 clean. |

## Open finding (escalated)

| Severity | Location | Finding | Required action |
|---|---|---|---|
| Major (owner rule) | commits `607b4e2`, `632a174` | `Claude-Session` trailer in two pushed commit messages. | Orchestrator or owner decision: rewrite the two commit messages and force-push the child branch, or rewrite them when the child is merged into the integration branch. Not performed by this executor run. |

## Acceptance Criteria Status

- Source: `spec.md`, `user-story.md`
- Total AC items: 33 in `spec.md` (22 Acceptance Criteria, 7 Definition of Done, 4 Seeded Test Conditions) and 11 in `user-story.md`; 44 in total.
- Checked off (delivered): 42.
- Remaining (unchecked): 2, both `(pending integration CI)`:
  - `spec.md` Acceptance Criteria: "The Python and TypeScript toolchains of `CLAUDE.md` pass in one clean pass, including `npm run lint:arch`, and CI reports every required check green. (pending integration CI)"
  - `spec.md` Definition of Done: "Behavior matches acceptance criteria on Windows CI (pending integration CI)"
- Merge evidence for this fast-mode child: the local P5 evidence listed above.
