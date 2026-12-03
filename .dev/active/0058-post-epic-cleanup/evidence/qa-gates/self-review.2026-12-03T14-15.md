# Self-Review

Timestamp: 2026-12-03T14-15
Command: walk of SCRATCH/templates/policy-audit.yyyy-MM-ddTHH-mm.md, code-review.yyyy-MM-ddTHH-mm.md, feature-audit.yyyy-MM-ddTHH-mm.md against `git diff BASE` plus working-tree changes; fact collection with sh SCRATCH/issue-58-review-facts.sh
EXIT_CODE: 0
Output Summary: 0 FAIL rows. Every applicable checklist item is PASS; language sections without changed files (PowerShell, Bash, C#) are N/A. AC14 docstring rows PASS; privacy row PASS. AC19, AC20, and AC26 are pending the pull-request CI run.

Scope: BASE `a5ae25e3a8d30cdc744ed8b5644f3babcd138dbe` (`git merge-base origin/main HEAD`) to the working tree of branch `feature/post-epic-cleanup-58`. Feature folder `.dev/active/0058-post-epic-cleanup`.

## Policy audit (policy-audit template)

### 1. General unit test policy

| Item | Status | Evidence |
|---|---|---|
| Independence | PASS | Tests build their inputs per test (in-memory `FakePath`, `io.StringIO`, the in-memory sidecar harness); one `pytest -n auto` run (1375 passed) and one parallel Jest run (590 passed) in `final-qc-pytest` and `final-qc-jest`. |
| Isolation | PASS | One behavior per test, e.g. `test_apply_returns_skipped_transfer_count`, `test_pipeline_step_checks_name_before_role`. |
| Fast execution | PASS | Full pytest 10 s, full Jest 4 s (final-QC artifacts). |
| Determinism | PASS | Determinism Grep of new and changed tests: 0 matches (`scope-check.2026-12-03T14-13.md`); no clock, randomness, or network. |
| Readability | PASS | Descriptive test names and docstrings on every new test. |
| Baseline coverage documented | PASS | `evidence/baseline/pytest-coverage-baseline.2026-12-03T13-50.md` (99.33% line, 97.60% branch); `jest-coverage-baseline.2026-12-03T13-51.md` (100%). |
| No coverage regression | PASS | `--compare-all phase0` 83 files 0 FAIL; `--compare-all phase0-jest` 47 files 0 FAIL (`coverage-per-file.2026-12-03T14-13.md`). |
| Changed files meet thresholds | PASS | Ten production code files PASS at 85% line and 75% branch; lowest `qif_writer.py` 98.35% / 96.36%. |
| New code coverage | PASS | `transfer_guard.py` 100% / 100%; every changed line is covered (uncovered lines in `match_excel.py` and `qif_writer.py` are pre-existing). |
| Positive flows | PASS | Valid roles construct; non-transfer pairs merge as before; tagged CSV rows; digit-only dates. |
| Negative flows | PASS | Unknown role raises `ValueError`; schema rejects `-1` and `"1"` and a missing `transfers_skipped`; auto-match refuses transfer names. |
| Edge cases | PASS | `[]`, `[a]`, `[Savings`, `Food:[x]`, whitespace, `/class`; zero threshold auto-match; `transfers_skipped` 0, null, absent, non-number. |
| Error handling | PASS | `test_pipeline_step_rejects_unknown_role`; CSV `except ValueError` path covered by the existing tests. |
| Concurrency | N/A | No concurrent code changed. |
| State transitions | PASS | Skipped transfer keeps every field (`test_apply_keeps_every_field_of_skipped_transfer`). |
| Clear failure messages / AAA / intent | PASS | Arrange, act, assert sections; assertion messages name the field. |
| No external dependencies or temporary files | PASS | No `tmp_path`, `tempfile`, network, or process in new or changed tests. |
| Test file location | PASS | New tests mirror production paths under `tests/`; no duplicate basename (0). |

### 2. General code change policy

| Item | Status | Evidence |
|---|---|---|
| Objective and plan | PASS | `spec.md`, `user-story.md`, plan `plan.2026-12-03T08-17.md`. |
| Simplicity / reuse | PASS | One shared predicate module `transfer_guard.py` used by `match_excel.py` and `category_match_session.py`. |
| Extensibility | PASS | `transfers_skipped` added as an additive field (protocol `1.0`, decision D4). |
| Separation of concerns | PASS | Pure predicates in `transfer_guard.py`; I/O unchanged in writers. |
| File size (800 hard limit) | PASS | Largest changed file `qif_writer.py` 641 lines; no file at or above 700; `config/file-size-baseline.json` unchanged. |
| No circular dependencies | PASS | `npm run lint:arch` 0 violations; `transfer_guard.py` imports only typing names. |
| Descriptive names | PASS | `is_transfer_category`, `holds_transfer`, `transfers_skipped`, `_STEP_ROLES`. |
| Docstrings (AC14): `ConversionRequest.__post_init__` | PASS | `conversion_pipeline.py` line 118: `Returns:` and `Raises:` sections. |
| Docstrings (AC14): nested `load` | PASS | `conversion_pipeline.py` line 321: `Args:` and `Returns:` sections. |
| Docstrings (AC14): nested `write` | PASS | `conversion_pipeline.py` line 340: `Args:` and `Returns:` sections. |
| Docstrings (AC14): nested `write_merged` | PASS | `handlers_session.py` line 178: `Args:` and `Returns:` sections naming `transfers_skipped`. |
| Docstrings (AC14): nested `write_normalized` | PASS | `handlers_session.py` line 214: `Args:` and `Returns:` sections. |
| Docstrings of other touched functions | PASS | `apply_excel_splits` (`Returns:`), `auto_match`, `default_apply_excel_splits`, `_qif_date_text`, both CSV writers, `PipelineStep.__post_init__` (`Raises:`), `saveStatusLine` doc comment. |
| Comment why, not what | PASS | Intent comments above every new loop and comprehension; decision comments on the transfer skip and the digit-only date branch. |
| Toolchain loop (format, lint, type check, architecture, test) | PASS | One clean pass in `final-qc-python-static`, `final-qc-pytest`, `final-qc-typescript-static`, `final-qc-jest`; no rewrite. |
| Supporting documents | PASS | `docs/developer-tooling.md` cancellation sentence; follow-ups in `evidence/other/follow-ups.2026-12-03T14-13.md`. |

### 3A. Python

| Item | Status | Evidence |
|---|---|---|
| Black / Ruff / Pyright / Pytest | PASS | 180 files unchanged; All checks passed!; 0 errors; 1375 passed. |
| Strong typing | PASS | All new functions annotated; `apply_excel_splits -> int`; CSV writers `-> None`. `dict[str, Any]` in the CSV writer signatures is pre-existing. |
| Suppressions | PASS | 0 `type: ignore`, `noqa`, `pyright: ignore`, or `pragma: no cover` in added lines. |
| Specific exceptions | PASS | `except Exception` replaced by `except ValueError` in `csv_profiles.py`; no broad catch added. |
| Logging over print | PASS | No `print` added. |
| Invariants at construction | PASS | `PipelineStep.__post_init__` validates the role after the name. |

### 3B, 3C, C# sections

| Item | Status | Evidence |
|---|---|---|
| PowerShell | N/A | No PowerShell file changed. |
| Bash | N/A | No repository shell script changed. |
| C# | N/A | No C# file changed. |

### 3D. JSON (contract files)

| Item | Status | Evidence |
|---|---|---|
| Strict JSON | PASS | Both contract files load in the Python and TypeScript contract suites (`test_sidecar_contract.py`, `protocol-v1.contract.test.ts`). |
| Schema validity | PASS | `test_dispatcher_messages_validate` and the TypeScript "session.save finished_result types transfers_skipped" case pass. |

### TypeScript

| Item | Status | Evidence |
|---|---|---|
| Prettier / ESLint / tsc / dependency-cruiser / Jest | PASS | `final-qc-typescript-static.2026-12-03T14-12.md`; `final-qc-jest.2026-12-03T14-12.md` (590 passed, 100% coverage). |
| Suppressions | PASS | 0 `eslint-disable`, `@ts-ignore`, or `@ts-expect-error` in added lines. |
| Layer rules | PASS | `rowFormat.ts` stays in `desktop/renderer`; no new import. |

### 4A. Python unit tests

| Item | Status | Evidence |
|---|---|---|
| Pytest only, through the launcher | PASS | Every run used `run-test-suite.sh pytest`. |
| Mocking sparingly | PASS | Test doubles only at the sidecar service boundary (`SaveRecorder`). |
| Naming and docstrings | PASS | `test_<unit>_<behavior>` names with docstrings. |

## Code review (code-review template)

| Item | Status | Evidence |
|---|---|---|
| Findings: Blocker or Major | PASS | None found. |
| File-size Warning (at or above 700 lines) | PASS | None; largest is 641 lines. |
| No secrets in code | PASS | No credential, token, or key in the diff. |
| No unsafe subprocess or command construction | PASS | No subprocess added to production code. |
| Input validation at boundaries | PASS | Schema requires `transfers_skipped` (integer or null, minimum 0); renderer checks `typeof === "number"` and `> 0`. |
| Error handling remains explicit | PASS | `ValueError` naming the rejected role; threshold step prints a message and exits 1 for a missing heading. |
| Configuration / path handling | PASS | Threshold step reads `CLAUDE.md` and slices the section; `CLAUDE.md` unchanged. |
| Workflow changes | PASS | actionlint exit 0; comment-only wording change; step order read; five threshold cases (`threshold-step-check.2026-12-03T14-09.md`). Runner verification pending CI (AC19, AC20, AC26). |
| Behavior compatibility | PASS | Non-transfer pairs unchanged (`test_apply_changes_non_transfer_pair_as_before`); `apply_excel_splits` callers updated in-repo. |
| Research | N/A | No external research beyond the recorded `gh api` checks. |

## Feature audit (feature-audit template)

| Item | Status | Evidence |
|---|---|---|
| AC source files resolved | PASS | `spec.md` (AC1 to AC26) and `user-story.md` (9 items). |
| Each AC evaluated with evidence | PASS | `evidence/other/ac-verification.2026-12-03T14-15.md`: 23 PASS, 3 pending CI (AC19, AC20, AC26). |
| Check-off matches evaluation | PASS | Only PASS criteria are checked; CI criteria remain unchecked. |

## Privacy

| Item | Status | Evidence |
|---|---|---|
| No personal names, e-mail addresses, host user names, absolute host paths, session links, or real financial data in files written by this execution | PASS | Grep of every changed and new file plus the FEATURE folder for user names, `C:/Users`, `/c/Users`, e-mail patterns, and session links found only the repository issue URL in `.dev/active/0058-post-epic-cleanup/issue.md`, which was committed in `18f27a3` before execution and is not written by this run. Evidence uses `SCRATCH` and repository-relative paths; test data is synthetic. |
