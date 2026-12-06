# Self-Review - Issue 66 [P6-T7]

Timestamp: 2026-12-05T13-09
Command: walk of the three review templates (`SCRATCH/templates/policy-audit`, `code-review`, `feature-audit`) against `git diff 2ce2fb6e4486ac82b6dbc0833969aa880a40643d` plus the uncommitted changes; `python SCRATCH/issue-66-review-scan.py <19 new production modules>` (docstrings, loop and comprehension comments, tokens); `python SCRATCH/issue-66-scope.py <BASE>`; `grep` searches named in the rows
EXIT_CODE: 0
Output Summary: 102 rows: 95 PASS, 0 FAIL, 7 N/A. One FAIL was found during the walk, before this artifact was written: the finish record of a run stopped by a provider failure was logged at INFO, while `spec.md` (Implementation Strategy, logging) states `warning`. It was fixed in `quicken_helper/categorization/service.py` with tests in `tests/categorization/test_service.py`, and the final QA loop was re-run from [P6-T1] (pass 4, clean). This artifact is written against the pass 4 tree. Open items that are not FAIL rows: the README/docs item of the Definition of Done has no plan task (row 2.6), and `desktop/shared/protocol/v1-methods.ts` is at 750 logical lines (700-line advisory Warning, row 2.3).

Evidence referenced below (all under `evidence/`): `qa-gates/final-qc-python-static.2026-12-05T12-59.md`, `qa-gates/final-qc-typescript-static.2026-12-05T12-59.md`, `qa-gates/final-qc-pytest.2026-12-05T13-00.md`, `qa-gates/final-qc-jest.2026-12-05T13-03.md`, `qa-gates/coverage-per-file.2026-12-05T13-06.md`, `qa-gates/scope-check.2026-12-05T13-06.md`, `qa-gates/privacy-scan.2026-12-05T13-06.md`, `other/ac-verification.2026-12-05T13-06.md`, `other/deviation-test-split.2026-12-05T12-54.md`.

## Final QA loop history

| Pass | Result | Restart cause |
|---|---|---|
| 1 | not clean | `--compare phase0` reported `quicken_helper/sidecar/context.py` line 100.00 to 98.41; two tests added |
| 2 | not clean | new test file at 597 logical lines; split into three files |
| 3 | gates clean | self-review found the log-level difference; one production change and tests |
| 4 | clean | none |

## Policy audit template

### 1. General unit test policy

| Requirement | Status | Evidence |
|---|---|---|
| 1.1 Independence | PASS | Each test builds its own rig, in-memory database, and fake client; the suite runs under `pytest -n auto` with 2990 passed. |
| 1.1 Isolation | PASS | One behavior per test; modules mirror production modules. |
| 1.1 Fast execution | PASS | pytest session 28.51 s for 2990 tests; Jest 3.904 s for 739 tests. |
| 1.1 Determinism | PASS | Clock and identifier factory are injected; the `hypothesis` property test uses the configured profile; `grep` for `tmp_path`, `tempfile`, `time.sleep`, `setTimeout`, `Date.now`, `subprocess`, `socket` in the new test and production files: 0 hits. |
| 1.1 Readability and maintainability | PASS | Descriptive names and one-line docstrings; shared builders in support modules. |
| 1.2 Baseline coverage documented | PASS | Phase 0: pytest 99.57% line, 98.37% branch; Jest 100% and 100% (Phase 0 baseline artifacts). |
| 1.2 No coverage regression | PASS | pytest 99.64% and 98.60%, `compare: no drop`; Jest 100% and 100%, `compare: no drop`. |
| 1.2 Changed files meet thresholds | PASS | `coverage-per-file.2026-12-05T13-06.md`: 30 rows (24 Python, 6 TypeScript), each 100% line and 100% branch. |
| 1.2 New code coverage | PASS | Every new production file is at 100% line and branch. |
| 1.2 Comprehensive coverage | PASS | No uncovered line in a new or modified production file. |
| 1.2 Positive flows | PASS | Precedence, chunking, cache hit, correction-to-rule, cost formula tests. |
| 1.2 Negative flows | PASS | Boundary violations, invalid settings, invalid params (-32602), invalid model responses. |
| 1.2 Edge cases | PASS | Threshold equality, odd-chunk split, single-item `max_tokens`, empty key, unpriced model. |
| 1.2 Error handling | PASS | One case per D4 status and HTTP 402; credential-store failure; rejected renderer call. |
| 1.2 Concurrency | N/A | The run executes on the existing sidecar task runner; this child adds no thread or lock. Cancellation between requests is tested. |
| 1.2 State transitions | PASS | Run record start to finish, correction replacement, rule deletion, cache replacement. |
| 1.3 Clear failure messages | PASS | Plain value assertions on named fields. |
| 1.3 Arrange-Act-Assert | PASS | Section comments in every new test. |
| 1.3 Document intent | PASS | Docstring on every test function; Jest titles state the behavior. |
| 1.4 Avoid external dependencies | PASS | SDK calls go through `httpx.MockTransport` or the fake client; in-memory SQLite; the PostgreSQL test is integration-marked and excluded locally. |
| 1.4 Use mocks or stubs | PASS | `FakeCategorizerLlm`, in-memory credential store, fake renderer port. |
| 1.4 Environment stability | PASS | No temporary file, no wall-clock wait, no network call. |
| 1.5 Pre-submission review | PASS | This artifact. |

### 2. General code change policy

| Requirement | Status | Evidence |
|---|---|---|
| 2.1 Clarify the objective | PASS | Issue 66; `spec.md` and `user-story.md`. |
| 2.1 Read existing change plans | PASS | Plan `plan.2026-12-03T12-08.md`, preflight-cleared. |
| 2.1 Document the plan | PASS | Plan file with checked tasks; deviations recorded in evidence. |
| 2.2 Simplicity first | PASS | Pure modules with one responsibility each; no inheritance hierarchy. |
| 2.2 Reusability | PASS | `normalize_key` is the single key function; request surface is reusable (D16, S-40). |
| 2.2 Extensibility | PASS | `CategorizerLlm` protocol; keyword parameters with defaults on the service. |
| 2.2 Separation of concerns | PASS | Pure logic (pipeline, costing, boundary, parser) is separate from the adapter, repository, and handlers. |
| 2.3 Cohesive modules | PASS | `records.py`, `request_round.py`, `matched_items.py` are recorded splits that keep files below 500 lines. |
| 2.3 At or below the 800-line hard limit | PASS | No file above 800. No new file at or above 500 (largest 476). Warning, non-blocking: `desktop/shared/protocol/v1-methods.ts` 750 (BASE 615). Other modified files at or above 500: `protocol-v1.contract.test.ts` 647, `sidecar_harness.py` 511, `test_sidecar_dispatcher.py` 516. |
| 2.3 Public versus internal | PASS | Module `__all__` lists and underscore-prefixed helpers. |
| 2.3 No circular dependencies | PASS | `npm run lint:arch` 0 violations; Python imports load in the entry-module import test. |
| 2.4 Descriptive names | PASS | No non-standard abbreviation found in the diff. |
| 2.4 Docs and docstrings | PASS | Scan of the 19 new production modules: every module, class, and function has a docstring. TSDoc on every exported symbol of `desktop/renderer/categorize/`. |
| 2.4 Comment why, not what (loop intent) | PASS | Every `for` and `while` loop has an intent comment. Four comprehensions without a comment remain and are single-expression conversions: the `_GENDERS` constant in `boundary.py`, `child.as_json()` in a `request_builder.py` literal, the refusal mapping under its existing comment in `response_parser.py`, and the table unpack in `repository.py`. |
| 2.5 Formatting | PASS | Black and Prettier, 0 findings. |
| 2.5 Linting | PASS | Ruff and ESLint, 0 findings. |
| 2.5 Type checking | PASS | Pyright `0 errors, 0 warnings, 0 informations`; tsc 0 errors. |
| 2.5 Testing | PASS | pytest 2990 passed, 0 failed; Jest 739 passed, 0 failed. |
| 2.5 Full toolchain loop | PASS | Pass 4 completed every stage without a failure or rewrite. |
| 2.5 Explicit reporting | PASS | One static artifact per language and one artifact per test gate. |
| 2.6 Summarize changes | PASS | Scope check and the commit messages of the three phase commits. |
| 2.6 Design choices explained | PASS | Module docstrings cite the spec decisions (D1 to D16). |
| 2.6 Update supporting documents | N/A | No plan task changes `README.md` or `docs/`. The Definition of Done item stays unchecked and is reported to the orchestrator. |
| 2.6 Provide next steps | PASS | S-29, S-39, S-41 await integration CI; listed in the AC verification. |

### 3A. Python code change policy

| Requirement | Status | Evidence |
|---|---|---|
| Black, Ruff, Pyright, pytest | PASS | Pass 4 artifacts. |
| Strong typing | PASS | Pyright strict, 0 errors; no `Any` in the new production modules (scan). |
| Dataclasses for value objects | PASS | Frozen dataclasses for records, usage, settings, resolutions. |
| Protocols for interfaces | PASS | `CategorizerLlm` in `llm_client.py`. |
| Avoid utility classes | PASS | Helpers are module functions. |
| Specific exceptions | PASS | No bare or broad `except` in the new modules (scan); SDK exceptions are mapped by type. |
| Logging over print | PASS | No `print` (scan); module loggers. |
| Invariants at construction | PASS | `EligibleItem` construction is restricted (S-6); settings are validated on load. |
| Suppression tokens | PASS | 0 `noqa`, `type: ignore`, `pyright: ignore`, `eslint-disable`, `@ts-` tokens in 74 new files (scope check). |

### 3 (TypeScript) code change policy

| Requirement | Status | Evidence |
|---|---|---|
| Prettier, ESLint, tsc, dependency-cruiser, Jest | PASS | Pass 4 artifacts. |
| Strong typing, no `any`, no unjustified assertion | PASS | ESLint strict-type-checked, 0 findings. |
| Layer rules | PASS | `desktop/renderer/categorize/` imports renderer and shared modules only; 0 violations. |
| Error handling | PASS | `settle` maps a rejected invocation to -32603; views show an alert and keep their state. |
| No new runtime dependency | PASS | `package.json` dependencies unchanged in the diff. The Python dependency `anthropic` is the one the plan adds. |

### 3B, 3C PowerShell and Bash; 3D JSON

| Requirement | Status | Evidence |
|---|---|---|
| PowerShell sections | N/A | No PowerShell file in the diff. |
| Bash sections | N/A | No Bash file in the diff. |
| JSON tooling and structure | PASS | Contract schemas and examples are validated by `test_contract_completeness` and the TypeScript contract test. |

### 4A. Python unit test policy; TypeScript unit tests

| Requirement | Status | Evidence |
|---|---|---|
| Use Pytest; no alternative runner | PASS | Launcher `pytest` suite only. |
| Coverage expectation | PASS | Repository totals 99.64% and 98.60% against 85% and 75%; the CI figure is pending. |
| Focused unit tests | PASS | One behavior per test. |
| Mocking sparingly | PASS | Fakes at the model, credential, and transport boundaries only. |
| Organization | PASS | `tests/categorization/` and `tests/sidecar/` mirror the production packages; no colocated test. |
| Naming conventions | PASS | `test_<behavior>` names. |
| Docstrings and comments | PASS | Docstring per test. |
| Jest tests | PASS | `tests/desktop/renderer/categorize/`; fake port; `registers no status or notification listener`. |

### 7. Code quality checks and CI cross-check

| Requirement | Status | Evidence |
|---|---|---|
| Local code quality checks | PASS | Pass 4 artifacts, every exit code 0. |
| CI cross-check | N/A | Fast-mode epic child: no pull request and no CI run exists for this head; CI figures come from the integration pull request. |
| Removed or skipped tests | PASS | No test removed or skipped; the 18 handler tests moved unchanged across two modules. |
| Coverage exclusions | PASS | `jest.config.cjs` gains threshold entries for the four new files and no exclusion; `pyproject.toml` coverage settings unchanged. |

## Code review template

| Check | Status | Evidence |
|---|---|---|
| Findings table | PASS | One finding (Major, `service.py`, log level of a stopping status), fixed; no open Blocking or Major finding. |
| Python implementation audit: typing and API | PASS | See 3A. |
| Python implementation audit: error handling and logging | PASS | Run summary at INFO; finish after a D4 provider failure at WARNING (`test_run_logs_hold_neither_request_content_nor_the_key`, `test_finish_without_a_provider_failure_is_logged_at_info`); rejected request at ERROR with the provider request ID (`test_bad_request_logs_request_id_at_error_without_content`). |
| TypeScript implementation audit | PASS | See the TypeScript table. |
| Test quality: determinism, isolation, speed, diagnostics | PASS | See section 1. |
| No secrets in code | PASS | The API key is read from the credential store at run time; privacy scan PRV counts 0; no key literal. |
| No unsafe subprocess or command construction | PASS | No `subprocess` use in the diff. |
| Input validation at boundaries | PASS | Param readers in `payloads_categorize.py`; request guard in `boundary.py`; response validation in `response_parser.py`. |
| Error handling remains explicit | PASS | `DataBoundaryViolation` propagates; provider failures become run statuses. |
| Configuration and path handling is safe | PASS | Settings are validated on load; the feature adds no file path handling. |
| Money never in binary floating point | PASS | `float` appears twice in the new production modules: the request timeout (`anthropic_adapter.py`) and the confidence value (`payloads_categorize.py`). Costs and prices are `Decimal` and cross the protocol as decimal strings; the renderer applies no conversion or arithmetic (`categorizeSourceScan.test.ts`). |
| Determinism rule | PASS | `datetime.now(UTC)` and `uuid4` appear only in the production default functions of `service.py` and `repository.py`; both are injectable and tested with injected sources. |
| D7 allowlist | PASS | `test_request_holds_only_allowlisted_key_paths_and_no_sentinel`, the failure tests, the property test, and the wire-level test. |
| `sidecar/__main__.py` unchanged; `payloads.py` does not grow | PASS | Scope check: unchanged; 489 and 489. |

## Epic Owner Rules (`.dev/epics/all-in-one-helper/epic.md`)

| Rule | Status | Evidence |
|---|---|---|
| No personal data; public repository | PASS | Synthetic fixtures only; privacy scan in range, staged, and tree modes exit 0. |
| Profile, database, and tokens outside the repository | PASS | No data file, database file, or credential is added. |
| The model receives only descriptions, merchant names, the category definition, and age and gender per anonymous child label | PASS | D7 allowlist rows above. |
| Exact decimal money | PASS | Money row above. |
| Minimize interaction; flag for review | PASS | Closed flag-reason set (D11) and its tests. |
| Noreply commits, no session link | N/A | This run creates no commit. |
| Windows target, per-file thresholds, no temporary files, waits, or network in tests | PASS | Per-file coverage artifact; determinism row. |
| Template tools Author field | N/A | No template tool file in the diff. |

## Feature audit template

| Check | Status | Evidence |
|---|---|---|
| Scope and baseline | PASS | BASE `2ce2fb6e4486ac82b6dbc0833969aa880a40643d`; scope check lists every path with its plan task or recorded deviation. |
| Acceptance criteria inventory | PASS | 41 in `spec.md`, 12 in `user-story.md`. |
| Acceptance criteria evaluation | PASS | `ac-verification.2026-12-05T13-06.md`: 50 PASS; S-29, S-39, S-41 pending integration CI; no FAIL. |
| Acceptance criteria check-off | PASS | 38 and 12 boxes checked; three unchecked with the reason recorded. |

## Finding fixed in this review

| Severity | File | Finding | Fix | Verification |
|---|---|---|---|---|
| Major | `quicken_helper/categorization/service.py` | The finish record of a run that a D4 provider failure stopped was logged at INFO; the spec states WARNING for stopping statuses. | `_STOPPING_STATUSES` selects WARNING for `api_key_rejected`, `spend_limit_reached`, `service_unavailable`, and `request_rejected`; other finishes stay at INFO. Message text unchanged. | Two tests in `tests/categorization/test_service.py`; loop pass 4 clean. |

Interpretation recorded: `api_key_missing` and `cancelled` finish at INFO. The spec term "stopping status" is read as the D4 provider-failure statuses; a missing key sends nothing, and a cancellation is requested by the user. The orchestrator may direct a different reading.
