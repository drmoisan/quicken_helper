# Policy Compliance Audit: Privacy Guard (Issue #60)

---

**Audit Date:** 2026-12-03  
**Code Under Test:** merge base `d1f313a105f2b440cdf5f88228e06d4d87b31823` of the base branch `origin/main` and reviewed head `97875a4b96a5bf557bc39533ba398defaeb8a92d` (branch `feature/privacy-guard-60`, pull request 61 into `main`, open); the diff between them lists 108 changed paths  
**Review Type:** Initial review of the full branch diff against `origin/main`, after the pull-request CI run.

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 12 Python files: 7 production files added (`scripts/__init__.py`, `scripts/privacy/__init__.py`, `rules.py`, `scan.py`, `sources.py`, `baseline.py`, `check_private_data.py`); 5 test files added (`tests/scripts/privacy/test_privacy_*.py`), 2 test files modified (`tests/controllers/test_transfer_guard.py`, `tests/sidecar/test_sidecar_context.py`) | 1598 tests | ✅ 1598 pass, 0 fail; CI `quality-checks7 / Code Quality & Tests (3.13)` success | 99.34% lines, 97.62% branches (`Phase 0 baseline`, 1375 tests, 84 files) | 99.38% lines (4680/4709), 97.76% branches (1308/1338) over 91 files | 99.80% lines (495/496 added production statements covered; 119/120 branches) |
| TypeScript (`.ts`) | 3 TypeScript files (`.ts` and `.tsx`): 1 production file modified (`desktop/renderer/merge/rowFormat.ts`); 2 test files modified (`rowFormat.test.ts`, `TransactionMatchView.transfers.test.tsx`) | 590 tests in 57 suites | ✅ 590 pass, 0 fail; CI `desktop / TypeScript toolchain` success | 100% lines, 100% branches over 47 files (`Phase 0 baseline`, 590 tests in 57 suites) | 100% lines (1506/1506), 100% branches (881/881) over 47 files | 100% lines (every changed line of `rowFormat.ts` covered; file 68/68 lines, 38/38 branches) |
| Workflow and configuration (`.yml`, `.yaml`, `.toml`, `.json`, `.gitignore`) | `.github/workflows/ci.yml`, `.pre-commit-config.yaml`, `pyproject.toml`, `config/privacy-baseline.json`, `.gitignore`, two push-down records under `artifacts/claude-customizations/` | scanner unit tests; CI `Workflow lint`; CI `Privacy scan` | ✅ success | N/A | N/A | N/A |
| Markdown (docs, tree fixes, feature folder) | `CLAUDE.md`, `docs/developer-tooling.md`, 9 tree-fix documents under `.dev/`, one promoted potential entry, feature-folder documents and evidence | N/A | N/A (documentation and evidence) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0060-privacy-guard/evidence/baseline/pytest-coverage-baseline.2026-12-03T15-35.md` (full suite, 1375 tests, 99.34% / 97.62%)
- Python post-change coverage artifact: `.dev/active/0060-privacy-guard/evidence/qa-gates/final-qc-pytest.2026-12-03T16-33.md` and `coverage-per-file.2026-12-03T16-33.md`; `artifacts/python/coverage.json` of that full run (4680/4709 lines = 99.38%, 1308/1338 branches = 97.76%; 91 files), read by the reviewer
- TypeScript baseline coverage artifact: `.dev/active/0060-privacy-guard/evidence/baseline/jest-coverage-baseline.2026-12-03T15-35.md` (full Jest run, 590 tests, 100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0060-privacy-guard/evidence/qa-gates/final-qc-jest.2026-12-03T16-05.md`; `artifacts/typescript/coverage/coverage-summary.json` (1506/1506 lines, 881/881 branches), read by the reviewer
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifacts. The Python final-QC run (16-33) is the last full pass after the third restart; the TypeScript final-QC run (16-05) precedes it, and no TypeScript file changed afterwards (stated in the 16-33 record and confirmed by the reviewer: the only TypeScript paths in the diff are the three listed above, all present at the 16-05 run). No production or test file changed between those runs and commit `97875a4`.

Assumption: the agent definition names `coverage/lcov.info` as the TypeScript coverage artifact. This repository configures Jest to write `artifacts/typescript/coverage/`. The reviewer reads `coverage-summary.json` of the final-QC full run.

**CI-proven checks:** pull request 61, head `97875a4b96a5bf557bc39533ba398defaeb8a92d` (verified with `gh pr view 61 --json headRefOid,baseRefName,state`: base `main`, state `OPEN`). Workflow run 47153136369 (event `pull_request`, head `97875a4`, conclusion `success`) lists eight jobs, each `success`: `CI Required Gate`, `CI full run`, `Desktop packaging smoke`, `Privacy scan`, `Workflow lint`, `desktop / TypeScript toolchain`, `quality-checks7 / Code Quality & Tests (3.13)`, `quality-checks7 / Python 3.13 static`. Recorded in `evidence/qa-gates/ci-run.2026-12-03T16-41.md`; the reviewer re-read the run and its step conclusions with `gh run view 47153136369 --json jobs`.

---

## Executive Summary

The branch removes identity data from repository-owned tracked files (six author lines, two session-link lines, one pattern alternative in the issue 46 audit, and the root values of two push-down records), adds a standard-library privacy scanner in `scripts/privacy/` (rules PRV001 to PRV012, staged, range, and tree modes, value-free output, a push-down-only baseline), runs it in the new required CI job `Privacy scan` and as a `repo: local` pre-commit hook, measures `scripts/` in coverage, updates `CLAUDE.md` and `docs/developer-tooling.md` to eight checks, and delivers the three carry-over notes from issue 58.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent on the head; tier classification not applicable)
- ✅ `.claude/rules/ci-workflows.md` (no `pwsh` step added; new steps use `bash` by the workflow default)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no `.ps1` or `.psm1` file in the branch diff)
- N/A Bash (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the final-QC records show Black (192 files unchanged), Ruff (clean), Pyright (0 errors), Prettier, ESLint, `tsc`, dependency-cruiser (0 violations, 57 modules), pytest (1598 passed), and Jest with coverage (590 passed, every per-file threshold met), each exit 0 in the final pass. The pull-request CI run on the reviewed head confirms the same stages and the new privacy job.

No blocking finding. Non-blocking notes (one file-size Warning, three Low, and eight Info notes) are listed in `code-review.2026-12-03T16-48.md`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; helper scripts are referenced as `SCRATCH/...` only.
- ✅ No generated output (coverage files, logs) is in the diff. The two changed paths under `artifacts/` are the tracked push-down records under `artifacts/claude-customizations/`, which `CLAUDE.md` names as the tracked exception.
- Scripts created during development: scratch-only.

---

## Rejected Scope Narrowing

None. The delegation names the base branch, head, pull request, feature folder, AC sources, PR-context artifacts, the CI and pull-request body evidence, and the deviation record, and asks for a full review with particular attention to six listed areas. It does not limit files, languages, or checks. The audit covers the full branch diff against `origin/main` (108 paths).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | pytest runs with `-n auto`; every scanner test builds its own in-memory reader, runner, file map, and environment mapping; `monkeypatch` restores each patched attribute. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One test module per production module (`test_privacy_rules.py`, `test_privacy_scan.py`, `test_privacy_sources.py`, `test_privacy_baseline.py`, `test_privacy_cli.py`); rule tests are split into positive, negative, and boundary functions per rule. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | Full pytest suite 7.7 s (1598 tests); Jest 2.8 s (`final-qc-pytest.2026-12-03T16-33.md`, `final-qc-jest.2026-12-03T16-05.md`). |
| **Determinism** - Consistent results | ✅ PASS | No clock, randomness, process, or real environment use; the default runner is exercised with `subprocess.run` and `shutil.which` monkeypatched. The CI run reproduced the local results on Windows. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Arrange-Act-Assert comments and a docstring on every test; test names match the names required by AC5 to AC17. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.34% lines, 97.62% branches; TypeScript 100% lines, 100% branches<br>**Command:** launcher `pytest --cov=quicken_helper --cov-branch`; launcher `jest --coverage`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-03T15-35.md`, `jest-coverage-baseline.2026-12-03T15-35.md`<br>**Timestamp:** 2026-12-03 15:35 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.38% / 97.76%; TypeScript 100% / 100%<br>**Change:** Python +0.04% lines, +0.14% branches; TypeScript +0.00% / +0.00%<br>**Status:** `--compare-all phase0` 84 files, 0 FAIL; `--compare-all phase0-jest` 47 files, 0 FAIL (`coverage-per-file.2026-12-03T16-33.md`). |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** lowest new file `scripts/privacy/check_private_data.py` 99.23% line, 96.88% branch; modified production file `rowFormat.ts` 100% / 100% (section 1.2.1)<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`)<br>**Status:** PASS |
| **New Code Coverage ≥90%** | ✅ PASS | Python 99.80% lines (495/496 added production statements; 119/120 branches; the uncovered line is the `__main__` guard at `check_private_data.py:428`); TypeScript 100% lines (68/68 lines of `rowFormat.ts`; 38/38 branches). |
| **Comprehensive Coverage** | ✅ PASS | Every rule, checksum helper, scan function, parser, baseline validation branch, error mapping, and the singular status-line branch have direct tests. |
| **Positive Flows** - Valid inputs | ✅ PASS | `test_prv001_flags_user_profile_paths` through `test_prv012_flags_non_noreply_identity`; clean-tree exit `0` in `test_privacy_cli.py`. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `*_ignores_*` tests per rule; baseline rejection of malformed JSON, missing fields, non-manifest paths, PRV012 entries; usage errors mapped to exit `2`. |
| **Edge Cases** - Boundary conditions | ✅ PASS | `*_boundaries` tests per rule (digit counts 12/13/19/20, routing prefix range ends, area 899, minimum secret body length, partial overlap and embedded handle for PRV011); NUL byte at and after offset 8192. |
| **Error Handling** - Error paths | ✅ PASS | `GitNotFoundError` and `GitCommandError` from the default runner; `BaselineError` for each invalid baseline and manifest form; all mapped to exit `2` (AC19, AC24). |
| **Concurrency** - If applicable | ✅ PASS | N/A for the changed units; the scanner is single-threaded and holds no module-level mutable state. |
| **State Transitions** - If applicable | ✅ PASS | Baseline transitions covered: matched, matched with moved line, stale by changed hash, stale by absence, PRV011 entry judged only with owner patterns loaded and only in tree mode. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.34% lines / 97.62% branches (from the `Phase 0 baseline` artifact, 84 files) -> Post-change: 99.38% lines / 97.76% branches (4680/4709 lines, 1308/1338 branches, 91 files). Change: +0.04% lines / +0.14% branches. New/changed-code coverage: 99.80% lines (495/496 added production statements covered; 119/120 branches). New files: `scripts/privacy/rules.py` 100% line and 100% branch (128/128, 22/22; Baseline: N/A - no pre-change run); `scripts/privacy/scan.py` 100% / 100% (60/60, 18/18; Baseline: N/A - no pre-change run); `scripts/privacy/sources.py` 100% / 100% (99/99, 24/24; Baseline: N/A - no pre-change run); `scripts/privacy/baseline.py` 100% / 100% (79/79, 24/24; Baseline: N/A - no pre-change run); `scripts/privacy/check_private_data.py` 99.23% / 96.88% (129/130, 31/32; Baseline: N/A - no pre-change run; uncovered line 428 is the `__main__` guard); `scripts/__init__.py` and `scripts/privacy/__init__.py` 0 statements (measured, no executable line). Modified files: no Python production file is modified. No regression on changed lines. CI step `Enforce Python coverage thresholds`: success (pull request 61, head `97875a4`). Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-03T15-35.md`, `evidence/qa-gates/final-qc-pytest.2026-12-03T16-33.md`, `evidence/qa-gates/coverage-per-file.2026-12-03T16-33.md`, `artifacts/python/coverage.json`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact, 47 files) -> Post-change: 100% lines / 100% branches (1506/1506 lines, 881/881 branches, 47 files). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (every changed line of `desktop/renderer/merge/rowFormat.ts` covered; file 68/68 lines, 38/38 branches). New files: none. Modified files: `desktop/renderer/merge/rowFormat.ts` 100% line and 100% branch (68/68, 38/38; Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-coverage-baseline.2026-12-03T15-35.md`, `evidence/qa-gates/final-qc-jest.2026-12-03T16-05.md`, `artifacts/typescript/coverage/coverage-summary.json`.
- PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions compare complete finding tuples `(rule_id, column, length)` and complete rendered lines, so a failure shows the differing field. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Present in every added test (combined `Act and Assert` in parametrized one-line cases). |
| **Document Intent** | ✅ PASS | Module docstrings state that no process, file, or real environment is used; each test has a docstring. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | No real git process: `GitRepositoryReader` receives a fake runner, and the default-runner tests monkeypatch `sources.subprocess.run` and `sources.shutil.which`. No network. The one test that touches `main` defaults patches `which` to return `None`, so no process starts. |
| **Use Mocks/Stubs** | ✅ PASS | `FakeReader` (RepositoryReader double), fake runners, `texts()` file map, injected environment mappings, `capsys`. |
| **Environment Stability** | ✅ PASS | Search of the new test files for `tmp_path`, `tempfile`, `NamedTemporaryFile`, `mkdtemp`, `time.sleep`, `socket`, `urllib`, `requests`, `os.environ`, `getenv`: no match. Environment values are injected mappings or `monkeypatch.setenv`. `test_gitignore_ignores_local_pattern_file` reads the committed `.gitignore` as AC28 requires; no test reads `.privacy-deny-patterns`. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for the branch at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` v0.3 (B1-B8, D1-D20, AC1-AC47), `user-story.md`, research record. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-03T09-34.md`; preflight fixes record; `Phase 0 baseline` records under `evidence/baseline/`. |
| **Document the plan** | ✅ PASS | Task checks P1-T1 to P7-T3, phase gates P1 to P7, final-QC records, scope checks, self-reviews, follow-ups, deviation record. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | Rules are pure functions from `(path, line_number, text)` to findings; one regex or predicate per rule; no framework. |
| **Reusability** | ✅ PASS | `content_finding`, `_regex_findings`, and `scan_line` are shared by every content rule and by the message scan. |
| **Extensibility** | ✅ PASS | `RepositoryReader` Protocol; injected `runner`, `environ`, and `read_text`; keyword defaults for the lock-file digests and public tokens. |
| **Separation of concerns** | ✅ PASS | Pure rules (`rules.py`, `scan.py`), git I/O (`sources.py`), baseline policy (`baseline.py`), CLI and rendering (`check_private_data.py`). |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | Five modules with one purpose each; the split of `scan.py` from `rules.py` is recorded as Decision 1 of the deviation record (no behavior change). |
| **At or below the 800-line hard limit** | ✅ PASS | Logical line counts at the head (reviewer, line-terminator split equivalent to `@(Get-Content -LiteralPath <path>).Count`): production `rules.py` 497, `check_private_data.py` 428, `sources.py` 292, `scan.py` 251, `rowFormat.ts` 234, `baseline.py` 219; tests `test_privacy_cli.py` 729 (advisory tier, Warning in the code review), `test_privacy_rules.py` 610, `rowFormat.test.ts` 346, `test_privacy_sources.py` 287, `test_sidecar_context.py` 257, `test_privacy_baseline.py` 236, `test_privacy_scan.py` 230. `config/file-size-baseline.json` is not in the diff. |
| **Public vs internal** | ✅ PASS | Helpers are `_prefixed`; constants are module-level and immutable. |
| **No circular dependencies** | ✅ PASS | `rules` <- `scan` <- `check_private_data`; `baseline` and `sources` import only `rules` or the standard library. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `rule_prv001` to `rule_prv012`, `luhn_valid`, `aba_valid`, `apply_baseline`, `stale_applies`, `render_finding`. |
| **Docs/docstrings** | ✅ PASS | Google-style docstrings on every class and function, including private helpers and the nested `flush`. |
| **Comment why, not what** | ✅ PASS | Intent comments above loops and comprehensions and decision comments above routing branches (`collect_findings`, `parse_diff`, `_email_allowed`). |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run black --check .`; `npm run format:check`<br>**Result:** Black 192 unchanged; Prettier clean; CI static jobs success |
| **2. Linting** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** Ruff clean; ESLint 0 |
| **3. Type checking** | ✅ PASS | **Command:** `env -u VIRTUAL_ENV poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each; `scripts/` is inside the Pyright scope (not in `exclude`) |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations (57 modules, 157 dependencies) |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch`; launcher `jest --coverage`<br>**Result:** pytest 1598 passed; Jest 590 passed; CI test jobs success |
| **Full toolchain loop** | ✅ PASS | Final QA restarted three times after the orchestrator decisions and comment edits; the last pass (fq4) is clean in one pass. Integration lane (`Desktop packaging smoke`) succeeded on the pull-request run. |
| **Explicit reporting** | ✅ PASS | Commands and exit codes under `evidence/baseline/`, `evidence/other/`, `evidence/qa-gates/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit `97875a4` message; pull request 61 body (`evidence/other/pr-body.2026-12-03T16-41.md`). |
| **Design choices explained** | ✅ PASS | Spec decisions D1-D20; deviation record with three changes. |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md` `## Trunk and CI` (count, list, job bullet, `CI full run` count only); `docs/developer-tooling.md` `## Privacy Scan`, CI table row, pre-commit list. |
| **Provide next steps** | ✅ PASS | Follow-ups F1 (repository secret) and F2 (push-down source fix) in the spec and `follow-ups.2026-12-03T16-23.md`. |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Black, Ruff, Pyright strict** | ✅ PASS | `final-qc-python-static.2026-12-03T16-33.md`: 0 findings each; CI `quality-checks7 / Python 3.13 static` success. |
| **Type annotations** | ✅ PASS | Full annotations; `Runner = Callable[[Sequence[str]], str]`; `cast` used only after `isinstance` checks on parsed JSON; no `Any` in production code. |
| **Suppressions** | ✅ PASS | One suppression in `scripts/privacy/`: `sources.py:133` `# noqa: S603 - static analysis can't verify runtime validation`, the pre-authorized form, after `shutil.which("git")` returns a full path. No `type: ignore` or `pragma: no cover`. |
| **Error handling** | ✅ PASS | Specific exceptions (`UsageError`, `BaselineError`, `SourceError` subclasses); `main` maps exactly those three to exit `2`; `GitCommandError` carries no git output. |
| **Import side effects** | ✅ PASS | Standard-library and `scripts.privacy` imports only (reviewer Grep of import lines); no module-level mutable state. |
| **Standard library only** | ✅ PASS | Imports: `argparse`, `collections`, `dataclasses`, `hashlib`, `json`, `os`, `pathlib`, `re`, `shutil`, `subprocess`, `sys`, `typing`. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-03T16-05.md`; CI `desktop / TypeScript toolchain` success. |
| **Strong typing** | ✅ PASS | `saveStatusLine` keeps the `typeof skipped !== "number"` narrowing; no `any`, no assertion added. |
| **Suppressions** | ✅ PASS | No `eslint-disable`, `@ts-expect-error`, `@ts-ignore`, or `istanbul` in the changed TypeScript lines. |
| **Architecture boundaries** | ✅ PASS | `rowFormat.ts` gains no import; dependency-cruiser clean. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use pytest; mirrored layout** | ✅ PASS | `tests/scripts/privacy/` mirrors `scripts/privacy/`; Python test basenames unique (reviewer: `git ls-files 'tests/**/test_*.py'` basenames, duplicates 0). |
| **No temporary files** | ✅ PASS | No temporary file in any added test; file reads go through injected readers or a monkeypatched `Path.read_text`. |
| **Synthetic samples assembled at run time** | ✅ PASS | Sample names, addresses, handles, session prefixes, key headers, and card or routing digits are concatenated or computed at run time (for example a two-part synthetic name, a computed Luhn check digit); the generic tree scan reports no finding in any scanner source or test file. |
| **Removed tests** | ✅ PASS | `case_apply_splits` left the shared parameter list and is replaced by the dedicated `test_default_apply_excel_splits_returns_controller_count` (AC39). |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; `*.test.ts(x)`** | ✅ PASS | `rowFormat.test.ts`, `TransactionMatchView.transfers.test.tsx`. |
| **Expectations updated with behavior** | ✅ PASS | Singular form for `1`, plural form for `2` retained in the parametrized table. |
| **Per-file thresholds** | ✅ PASS | `jest.config.cjs` unchanged; every per-file threshold met. |
| **Use the launcher** | ✅ PASS | **Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`<br>**Result:** 590 passed |

---

## 5. Test Coverage Detail

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/scripts/privacy/test_privacy_rules.py` | Unit and boundary tests for PRV001 to PRV010, Luhn and ABA helpers | `rules.py` 128/128, 22/22 | ✅ |
| `tests/scripts/privacy/test_privacy_scan.py` | PRV011 span suppression, PRV012 identities, binary probe, scan functions | `scan.py` 60/60, 18/18 | ✅ |
| `tests/scripts/privacy/test_privacy_sources.py` | Exact git argument lists, diff and log parsing, default runner success, non-zero exit, missing git | `sources.py` 99/99, 24/24 | ✅ |
| `tests/scripts/privacy/test_privacy_baseline.py` | Matching, moved lines, stale entries, every validation error, PRV011 manifest-only acceptance, PRV012 refusal | `baseline.py` 79/79, 24/24 | ✅ |
| `tests/scripts/privacy/test_privacy_cli.py` | Exit codes, masking, summary fields, owner-pattern sources, modes, stale scope, `.gitignore` line | `check_private_data.py` 129/130, 31/32 | ✅ |
| `test_transfer_guard.py` (`[ ]` case), `test_sidecar_context.py` (dedicated recorder test) | Carry-over unit cases | existing modules unchanged | ✅ |
| `rowFormat.test.ts`, `TransactionMatchView.transfers.test.tsx` | Singular and plural status line | `rowFormat.ts` 68/68, 38/38 | ✅ |

**Not covered:** `check_private_data.py:428`, the `if __name__ == "__main__":` body; the CI `Privacy scan` job runs that path.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 1598 pytest; 590 Jest | ✅ |
| Tests Passed | 1598 (100%); 590 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 7.7 s; Jest 2.8 s | ✅ Fast |
| Functions/Classes Tested | every new function has a direct test | ✅ |
| Test File Size | largest changed test file 729 logical lines | ⚠️ Warning (advisory tier, non-blocking) |
| Code Coverage | Python 99.38% / 97.76%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 192 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Pytest Tests | launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch` | 1598 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | all files formatted | ✅ |
| ESLint | `npm run lint` | 0 findings | ✅ |
| tsc | `npm run typecheck` | 0 errors | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 590 passed; all per-file thresholds met | ✅ |

**For the workflow and the scanner:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| actionlint and SHA pins | CI `Workflow lint` (steps `Lint workflows (actionlint)` and `Require commit-SHA pinned actions` success); reviewer `grep -n "uses:" .github/workflows/*.yml` filtered for a 40-hex pin | every `uses:` reference pinned; only the pin-check script lines remain after the filter | ✅ |
| Privacy scan, CI | job `Privacy scan`: steps `Require the local pattern file to be ignored`, `Scan the pull request's commits`, `Scan the full tree` success | range: every rule 0, baselined 0, stale 0; tree: every rule 0, baselined 3, stale 0; owner patterns not supplied | ✅ |
| Privacy scan, local generic | `python -m scripts.privacy.check_private_data --mode tree` with no owner patterns (`privacy-tree-scan.2026-12-03T16-33.md`) | exit 0; baselined 3; stale 0 | ✅ |
| Privacy scan, local owner | tree mode with the local pattern file (`privacy-owner-scan.2026-12-03T16-33.md`, counts only) | exit 0; PRV011 0; baselined 9; stale 0 | ✅ |

**Notes:**
Static stages were read from the final-QC artifacts and from the pull-request CI run; they were not re-run by the reviewer. The reviewer did not read the local pattern file and did not run the scanner with owner patterns.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static | pass | Black, Ruff, Pyright, `poetry check --lock` success | 97875a4b96a5bf557bc39533ba398defaeb8a92d | `gh run view 47153136369 --json jobs` (reviewer); `evidence/qa-gates/ci-run.2026-12-03T16-41.md` |
| quality-checks7 / Code Quality & Tests (3.13) | pass | job success; local full run 1598 passed | 97875a4b96a5bf557bc39533ba398defaeb8a92d | `gh run view 47153136369 --json jobs`; `final-qc-pytest.2026-12-03T16-33.md` |
| Enforce Python coverage thresholds (step) | pass | step success; local full run 99.38% line, 97.76% branch against 85% / 75% with `scripts` in the measured source | 97875a4b96a5bf557bc39533ba398defaeb8a92d | step conclusion `success` in `gh run view 47153136369 --json jobs`; `artifacts/python/coverage.json` |
| desktop / TypeScript toolchain | pass | Jest 590 passed locally; 100% / 100% | 97875a4b96a5bf557bc39533ba398defaeb8a92d | `gh run view 47153136369 --json jobs`; `final-qc-jest.2026-12-03T16-05.md` |
| Workflow lint | pass | actionlint, SHA pins, dependabot schema success | 97875a4b96a5bf557bc39533ba398defaeb8a92d | step conclusions in `gh run view 47153136369 --json jobs` |
| Desktop packaging smoke | pass | job success | 97875a4b96a5bf557bc39533ba398defaeb8a92d | `gh run view 47153136369 --json jobs` |
| Privacy scan | pass | check-ignore, range, and tree steps success; tree summary every rule 0, baselined 3, stale 0 | 97875a4b96a5bf557bc39533ba398defaeb8a92d | step conclusions in `gh run view 47153136369 --json jobs`; summary lines from the job log (`gh run view --job 144419799971 --log`, counts only) |
| CI full run | pass | success | 97875a4b96a5bf557bc39533ba398defaeb8a92d | `gh run view 47153136369 --json jobs` |
| CI Required Gate | pass | success | 97875a4b96a5bf557bc39533ba398defaeb8a92d | `gh run view 47153136369 --json jobs` |

The reviewed head from `git log -1` is `97875a4b96a5bf557bc39533ba398defaeb8a92d`, equal to the pull request head reported by `gh pr view 61 --json headRefOid`. `artifacts/pr_context.summary.txt` was generated at that head with merge base `d1f313a105f2b440cdf5f88228e06d4d87b31823`, which equals `origin/main`.

---

## Evidence Location Compliance

- `git diff --name-only origin/main...HEAD` lists no path under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/` (reviewer count 0). The two changed paths under `artifacts/` are the tracked push-down records in `artifacts/claude-customizations/` (B1 tree fix). All feature evidence is under `.dev/active/0060-privacy-guard/evidence/<kind>/` (`baseline`, `other`, `qa-gates`).
- `validate_evidence_locations.py --root .` could not run: the repository has no copy of the script. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff, so no manifest hash changed. `pyproject.toml` changes add `scripts` to `[tool.coverage.run] source`, `pythonpath = ["."]`, and `scripts` to `known-first-party`; no `omit`, `exclude`, or ignore entry was added, and `jest.config.cjs` is not in the diff. `scripts/__init__.py` and `scripts/privacy/__init__.py` appear in `coverage.json`, which confirms that the whole `scripts/` tree is measured. Verdict: PASS.

## Privacy Review (Owner Rule and Feature Scope)

### Tree fixes (generic counts only)

- Author lines under `.dev/` in tracked files: 44 lines start with the author field marker; 0 of them carry a value other than `repository owner` (`git grep -h '^- Author: ' -- .dev/`, inverse filter, count).
- Session links in tracked files: 0 files contain the session URL form followed by an identifier (`git grep -cE` with the PRV006 pattern). The two `pr-body` records each keep their generator line (count 1 each).
- Issue 46 audit line 486: holds the `<owner-pattern>` placeholder (count 1).
- Push-down records `artifacts/claude-customizations/push-down-20261202T122632Z.json` and `push-down-20261202T125222Z.json`: 0 user-profile path matches each (Windows, MSYS, macOS, and Linux forms); 2 placeholder values each; neither file name occurs in `.push-down-manifest.json` (count 0 each), so neither record is a manifest key.
- Commit metadata of `origin/main..HEAD` (3 commits): every author and committer address is a GitHub noreply identity; 0 session links in the commit messages.
- The generic CI tree scan reports every rule 0 with 3 baselined hits, so no scanner source or test file produces a finding.

### Changed files and these review records

- No personal name, e-mail address outside the allow-list, host user name, absolute host path, or session link was found in any changed file by the counts above and by the CI tree scan. The review records refer to owner values by kind only; the reviewer did not read the local pattern file.
- Reviewer generic scan (`scan.scan_blob` with no owner patterns, counts only) of these three review records, the edited `spec.md` and `user-story.md`, and the untracked records `ci-run.2026-12-03T16-41.md` and `pr-body.2026-12-03T16-41.md`: 0 findings in each. The three review records, `spec.md`, `user-story.md`, and the pull-request body record contain 0 occurrences of the committed public-token values. `ci-run.2026-12-03T16-41.md` contains the public handle 8 times, each inside a CI job URL of the public repository. That form is allowed as a whole token by PRV011 and matches the CI records of earlier issues on `main` (non-blocking, Info).
- Observation (non-blocking, Info): `scripts/privacy/rules.py` holds the committed PRV011 allow-list (`PUBLIC_HANDLE`, `PUBLIC_TOKENS`): the public GitHub handle, the npm scope, and the extension identifier. Spec B2 and D7 define them as configuration, and the owner-authored `issue.md` requires "exact allow-list forms" for the public handle and the package scope. The values are public identifiers that already appear on `main` in push-down managed files and repository URLs.

### Rule correctness and bypasses (reviewed in detail; findings in the code review)

- Masking: `Finding` carries no value field; `render_finding` prints path, line, column, rule, and length; commit findings print the first 12 characters of the SHA and the field; `render_stale` omits the hash; `GitCommandError` and `BaselineError` messages carry no file or git output; owner patterns are reported by count and source only. No report line can contain a matched value or an owner literal. The match length is printed by design (D8).
- Owner-pattern suppression (PRV011): the handle is matched with a whole-token guard on both sides; a match is suppressed only when its span lies wholly inside one public-token span; partial overlap and an embedded handle are flagged (tests at `test_privacy_scan.py` lines 103-120). The two other public tokens are matched without a guard, as spec B2 states; Low note L3 in the code review.
- Diff parsing: file sections whose path git quotes, and staged diffs under a local prefix configuration, are skipped by staged and range modes; the CI tree step still scans those files in full. Low notes L1 and L2.

### Baseline and the third deviation

- Entries are accepted only when `path` is a key of `.push-down-manifest.json`, `rule` is PRV001 to PRV011, `line_sha256` is 64 lowercase hex characters, and `action` equals the fixed text; PRV012 is refused. A PRV011 entry for a non-manifest path is rejected when the baseline loads (tests `test_prv011_entry_rejected_for_repository_path`, `test_prv012_entry_rejected_for_push_down_path`).
- `config/privacy-baseline.json` holds six entries (PRV001 and PRV011 for `.claude/settings.json` line 80 and `.claude/skills/cleanup-merged-worktrees/SKILL.md` lines 524 and 534) with hashes only; both paths are push-down manifest keys.
- Can a stale or wrong entry hide a real finding on a pull request? Suppression requires equality of path, rule, and the SHA-256 of the whole line. A stale entry therefore hides only a finding on a line byte-identical to the line accepted when the entry was written, in the same push-down managed file. A changed or new line has a different hash and is reported. Limiting stale reporting to tree mode (and, for PRV011, to runs with owner patterns) changes only which unmatched entries are reported; it does not change which findings are suppressed. The third deviation therefore does not weaken detection. Its effect is on hygiene: until the repository secret exists (F1), CI does not report a stale PRV011 entry, and once the secret exists, a stale PRV011 entry fails the CI tree step. The tree step runs on every event, so stale PRV001 entries are reported on every pull request.
- Residual exposure (Info): a pull request could add both a line to a push-down managed file and a matching baseline entry, or add a manifest key. Both edits are visible in the branch diff of `config/privacy-baseline.json` or `.push-down-manifest.json`, and a manifest hash change without a push-down run is already a blocking review finding.

### CI job

- The secret reaches the scanner only through step `env:` (`PRIVACY_DENY_PATTERNS: ${{ secrets.PRIVACY_DENY_PATTERNS }}`); no step echoes it, and the `run:` lines contain no `${{ }}` expression. `BASE_SHA` and `HEAD_SHA` reach the shell through `env:` and are quoted.
- Range mode runs only when `github.event_name == 'pull_request'`, over `pull_request.base.sha` and `pull_request.head.sha`; the commit log uses the two-dot range, so only the pull request's own commits are checked (AC22 tests assert the exact argument lists).
- Secret absent: GitHub supplies an empty value; `_parse_patterns("")` yields no pattern; the local file is absent in CI; the scan prints the not-supplied line and its exit code depends only on the generic rules. The CI log of this run shows that state.
- Pinning: checkout and setup-python reuse the SHAs already pinned in `ci.yml`; `persist-credentials: false`; `fetch-depth: 0`; workflow `permissions: contents: read`; `timeout-minutes: 10`.
- Gate wiring: `privacy-scan` is in the `needs:` lists of `full-run-marker` and `ci-required-gate`.
- Info: on `pull_request` events the scanner code of the pull request itself runs; a pull request that weakens `scripts/privacy/` would be checked by its own weakened code. Review of `scripts/privacy/` changes is the control.

### Issue 58 carry-overs

- `("[ ]", True)` with its comment in `tests/controllers/test_transfer_guard.py`: present; passes.
- `saveStatusLine` singular form for `1`, plural for other counts; doc comment states both; Jest expectations updated in both test files; 100% / 100% coverage.
- `case_apply_splits` removed from the shared list; dedicated test with a recorder returning `3` asserts the recorded call and the value.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: **satisfied**. `.github/workflows/ci.yml` is modified. Workflow `CI` succeeded in every check on the pull-request run whose head equals the reviewed head `97875a4` (condition (a)). When the AC check-off, the CI and pull-request body records, and these review records are committed, the new head changes only paths inside the active feature folder; the orchestrator's S9 CI green gate remains responsible for `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head before DONE.
- Deviations: the three changes of `deviation.2026-12-03T16-23.md` are reflected in spec v0.3 (B2 module list, B5, D9, AC26, AC27, AC29) and in tests. Decision 1 is structural only. Decision 2 keeps the manifest-only limit for PRV011 entries. The stale-scope change is assessed above and does not weaken detection.
- Process-reduction ledger: `.dev/engineering/process-reductions/` is absent; not applicable.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: not in the diff; no entry added or increased.
- Harness-managed files: no path of `.push-down-manifest.json` is in the branch diff; `CLAUDE.md` is not a manifest key, and its edit is limited to the four items of D20 (diff read).
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- No blocking gap.
- The CI evidence records `ci-run.2026-12-03T16-41.md` and `pr-body.2026-12-03T16-41.md` are untracked in the working tree at review time; they are committed together with the AC check-off.
- Follow-up F1 (repository secret) is open: until it is created, CI enforces PRV011 only through the local tree run and the local pre-commit hook.
- Non-blocking: one Warning, three Low, and eight Info notes in `code-review.2026-12-03T16-48.md`.

### Approved Exceptions

- `config/privacy-baseline.json`: six entries for two push-down managed files, as specified by spec B5 v0.3 and the orchestrator decision in the deviation record; follow-up F2 removes them after the push-down source is fixed.
- `sources.py:133` S603 suppression: pre-authorized pattern.

### Removed/Skipped Tests

- `case_apply_splits` removed from the shared parametrized list and replaced by a dedicated test (AC39). No test skipped.

---

## 9. Summary of Changes

The branch removes the identity data found by the 2026-12-03 audit from repository-owned files, adds a standard-library privacy scanner with twelve rules, value-free output, an owner-pattern channel that never commits the patterns, and a push-down-only baseline, and makes it a required CI check and a local pre-commit hook. It also delivers the three issue 58 carry-over notes. Every new production file is at or above 99.23% line and 96.88% branch coverage, every toolchain stage passed in the final pass, and every check of the pull-request CI run on the reviewed head succeeded, including the new `Privacy scan`.

---

## 10. Compliance Verdict

### Overall Status: ✅ PASS

All policy rows pass at head `97875a4`. Non-blocking notes are recorded for follow-up.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes: spec, plan, `Phase 0 baseline`, preflight
- ✅ Design Principles: pure rules, injected I/O, Protocol seam
- ✅ Module & File Structure: largest production file 497 logical lines; one test file in the advisory tier (729)
- ✅ Naming, Docs, Comments
- ✅ Toolchain Execution: clean final pass; CI green
- ✅ Summarize & Document

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python: Black, Ruff, Pyright strict clean; one pre-authorized S603 suppression; standard library only
- ✅ TypeScript: no `any`, no suppression, boundaries clean

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ✅ Coverage & Scenarios; ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python: mirrored, unique basenames, no temporary files, no real git or process, synthetic run-time samples
- ✅ TypeScript: Jest expectations updated; per-file thresholds met

---

### Metrics Summary

- ✅ 1598/1598 pytest and 590/590 Jest tests passing
- ✅ Python 99.38% / 97.76%; TypeScript 100% / 100%; lowest new file 99.23% / 96.88%
- ⚠️ File size: `tests/scripts/privacy/test_privacy_cli.py` 729 logical lines (advisory Warning, non-blocking)
- ✅ Pull request 61 CI: all eight checks pass on the reviewed head

---

### Recommendation

**Approve**

1. Commit the AC check-off, the CI and pull-request body evidence, and these review records to the pull request branch.
2. At the S9 CI green gate, confirm the run on the final head.
3. Owner: create the repository secret (F1) so that CI enforces PRV011.

---

## Appendix A: Test Inventory

- Added: `tests/scripts/privacy/test_privacy_rules.py`, `tests/scripts/privacy/test_privacy_scan.py`, `tests/scripts/privacy/test_privacy_sources.py`, `tests/scripts/privacy/test_privacy_baseline.py`, `tests/scripts/privacy/test_privacy_cli.py`
- Modified: `tests/controllers/test_transfer_guard.py`, `tests/sidecar/test_sidecar_context.py`, `tests/desktop/renderer/merge/rowFormat.test.ts`, `tests/desktop/renderer/merge/TransactionMatchView.transfers.test.tsx`
- Deleted: none

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --cov=quicken_helper --cov=scripts --cov-branch --cov-report=term-missing
```

**For TypeScript:**
```bash
npm run format:check
npm run lint
npm run typecheck
npm run lint:arch
sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage
```

**Reviewer verification commands:**
```bash
git rev-parse HEAD origin/main
git merge-base HEAD origin/main
git log --oneline origin/main..HEAD
git diff --name-status origin/main...HEAD
git diff origin/main...HEAD -- .github/workflows/ci.yml .gitignore .pre-commit-config.yaml pyproject.toml CLAUDE.md desktop tests config/privacy-baseline.json docs/developer-tooling.md
grep -n "uses:" .github/workflows/*.yml
gh pr view 61 --repo <owner>/quicken_helper --json headRefOid,baseRefName,state
gh run view 47153136369 --json headSha,event,conclusion,jobs
gh run view --job 144419799971 --log   # summary lines only; counts
git grep -h '^- Author: ' -- .dev/      # counted, values not printed
git grep -cE '<PRV006 pattern>'         # counted
git log --format='%ae %ce' origin/main..HEAD   # classified noreply or not, values not printed
python -I SCRATCH/issue-60/probe.py     # synthetic probes of parse_diff, rule_prv011, rule_prv006, rule_prv007
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-03  
**Policy Version:** Current (as of audit date)
