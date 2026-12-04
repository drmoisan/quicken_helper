# Policy Compliance Audit: Storage, Settings, and Credential Foundation (Issue #63)

---

**Audit Date:** 2026-12-04  
**Code Under Test:** merge base `2f4e93851d24e9ead17eea0030fea584895494ed` of the base branch `origin/epic/all-in-one-helper-integration` and reviewed head `ee63acd6d5bf489ec08ec2e76add0ed12ed2e670` (branch `feature/storage-settings-foundation-63-r1`); the diff between them lists 141 changed paths (11711 insertions, 139 deletions)  
**Review Type:** Initial review (epic #62 child in fast mode with `child_ci: integration_only`; no child pull request and no workflow run exist for the branch)

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 51 Python files: 22 production files added (`quicken_helper/storage/` 10 modules, `quicken_helper/settings/` 6, `quicken_helper/credentials/` 4, `quicken_helper/sidecar/foundation_services.py`, `quicken_helper/sidecar/handlers_settings.py`), 4 production files modified (`sidecar/__init__.py`, `sidecar/context.py`, `sidecar/dispatcher.py`, `scripts/privacy/sources.py`); 20 test files added, 5 test files modified | 1906 tests | ✅ 1906 pass, 0 fail | 99.38% lines, 97.76% branches (`Phase 0 baseline`) | 99.46% lines (5862/5894), 98.03% branches (1545/1576) | 99.73% lines (1118/1121 new production lines covered; 207/208 branches; every changed line of the four modified files covered) |
| TypeScript (`.ts`) | 4 TypeScript files: 1 production file modified (`desktop/shared/protocol/v1-methods.ts`), 3 test files modified | 590 tests in 57 suites | ✅ 590 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines (1506/1506), 100% branches (881/881) | 100% lines (`v1-methods.ts` 100% line and branch) |
| Configuration and workflow (`.yml`, `.json`, `.toml`) | `.github/workflows/ci.yml`, `deploy/postgres/compose.yaml` (new), `pyproject.toml`, `poetry.lock`, `contracts/sidecar-protocol/v1/common.schema.json`, 3 method schemas and 6 examples (new) | N/A | ✅ actionlint clean (local, `task-check.P7-T2`); `poetry check --lock` exit 0; contract tests pass on both sides | N/A | N/A | N/A |
| Markdown and other | `CLAUDE.md`, `docs/developer-tooling.md`, `quicken_helper/storage/README.md`, `.dev/epics/all-in-one-helper/epic.md`, `LICENSE`, `.gitignore`, feature folder, two `.claude/agent-memory/orchestrator/` files | N/A | N/A (documentation, evidence, agent memory) | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0063-storage-settings-foundation/evidence/baseline/pytest-coverage-baseline.2026-12-04T12-28.md` (full suite, 99.38% / 97.76%)
- Python post-change coverage artifact: `.dev/active/0063-storage-settings-foundation/evidence/qa-gates/final-qc-pytest.2026-12-04T22-15.md` and `coverage-per-file.2026-12-04T22-16.md`; reviewer read of `artifacts/python/coverage.json` written by that full run (meta timestamp 2026-12-04T17:15:01 local, 22:15 UTC; 5862/5894 lines, 1545/1576 branches)
- TypeScript baseline coverage artifact: `.dev/active/0063-storage-settings-foundation/evidence/baseline/jest-coverage-baseline.2026-12-04T12-28.md` (100% / 100%)
- TypeScript post-change coverage artifact: `.dev/active/0063-storage-settings-foundation/evidence/qa-gates/final-qc-jest.2026-12-04T22-16.md`; reviewer read of `artifacts/typescript/coverage/coverage-summary.json` (1506/1506 lines, 881/881 branches; `v1-methods.ts` 100% / 100%)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below

Baseline coverage is read from the plan's `Phase 0 baseline` artifact, one run of the language's gate.

Assumption: the agent definition names `coverage/lcov.info` as the TypeScript coverage artifact. This repository configures Jest to write `artifacts/typescript/coverage/`; the reviewer reads `coverage-summary.json` of the final-QC full run.

**CI-proven checks:** none. `gh run list --branch feature/storage-settings-foundation-63-r1` and `gh pr list --head feature/storage-settings-foundation-63-r1 --state all` return nothing. The epic runs children with `child_ci: integration_only`, so workflow `CI` first runs on the integration pull request. Format, lint, type-check, boundary, and test results are read from the final-QC artifacts and were not re-run by the reviewer.

---

## Executive Summary

The branch delivers epic #62 child 1: the storage package (`ExactDecimal`, `Database`, engine factories, `upsert`, the migration registry and runner, the core catalog, `StorageSelector`, the Postgres container helper), the settings package (data-directory resolution, defaults, validation split into `validation.py` and `field_checks.py`, the atomic `SettingsStore`), the credentials package (store protocol, in-memory store, keyring adapter, retailer password policy), three additive sidecar methods (`settings.get`, `settings.update`, `storage.status`) with schemas, examples, and contract tests on both sides, the `Postgres integration (Linux)` CI job, the privacy-scanner diff unquoting and git option pins, `deploy/postgres/compose.yaml`, `LICENSE`, and updates to `CLAUDE.md`, `docs/developer-tooling.md`, and epic E2.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` is absent on the head; tier classification not applicable)
- ✅ `.claude/rules/self-explanatory-code-commenting.md`
- ✅ `.claude/rules/tonality.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md`
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no `.ps1` or `.psm1` file in the branch diff)
- N/A Bash (no `.sh` or `.bats` file in the branch diff)

Toolchain results: the final-QC records (pass 3 of the final loop) show Black (236 files unchanged), Ruff (clean), Pyright (0 errors), `poetry check --lock` (exit 0, one pre-existing advisory warning), Prettier, ESLint, `tsc`, dependency-cruiser (0 violations, 57 modules), pytest (1906 passed), and Jest with coverage (590 passed, every per-file threshold met), each exit 0.

Two blocking findings:

1. `invalid-settings-file-rewritten-and-engine-switched` (classified `autonomous`, `Finding-Scope: design`). When the settings file is invalid, `StorageSelector` probes the default SQLite engine and its identity adoption calls `SettingsStore.update`, which overwrites the invalid file with defaults. A file that configured `storage.engine = "postgres"` is replaced by one with `"engine": "sqlite"`. Reproduced by the reviewer (section 8). This contradicts spec `### Settings` ("is not overwritten until the next successful update", which research names as the next successful `settings.update`), US7 ("the file is left unchanged"), and the story statement that storage "never silently splits across two engines".
2. `modified-workflow-needs-green-run` with the CI-dependent criteria AC23, AC29 (Privacy scan part), US13, and the Postgres half of US2 (classified `awaiting_ci`, `Finding-Scope: contained`).

Non-blocking notes are listed in `code-review.2026-12-04T22-29.md`.

**Temporary artifacts cleanup:**
- ✅ No temporary or one-time script was added to the repository; coverage, scope, and docstring helpers lived in the session scratch directory.
- ✅ No generated output (`artifacts/`, coverage files, `.sqlite`, `.db`, `.env`) is in the diff; `.gitignore` adds `*.sqlite3`, `*.sqlite`, `*.db`, `/settings.json`, `/.env`, `/deploy/postgres/.env`.
- Scripts created during development: scratch-only.

---

## Rejected Scope Narrowing

None. The delegation names the base, merge base, head, feature folder, AC sources, and evidence, and asks for the full review. It proposes classifying AC23, AC29 (CI part), and US13 as `awaiting_ci`; the reviewer agrees on the evidence (no workflow run can exist before the integration pull request) and records them as a blocking `awaiting_ci` finding rather than as failures. It names `.claude/agent-memory/orchestrator/` as an expected out-of-feature path; the reviewer confirmed the two files are agent memory and not harness push-down paths. Neither statement narrows the audit, which covers the full branch diff against `origin/epic/all-in-one-helper-integration` (141 paths).

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** - Tests run in any order | ✅ PASS | Function-scoped fakes (in-memory SQLite with `StaticPool`, `InMemorySettingsFileSystem`, `InMemoryCredentialStore`, fake keyring API, recording process runner); the suite passes under `pytest -n auto`. |
| **Isolation** - Each test targets single behavior | ✅ PASS | One mirrored test file per module (for example `tests/settings/test_settings_field_checks.py`, `tests/storage/test_storage_upsert.py`); one behavior per test. |
| **Fast Execution** - Tests complete quickly | ✅ PASS | pytest full suite 10 s; Jest 3 s (`final-qc-pytest.2026-12-04T22-15.md`, `final-qc-jest.2026-12-04T22-16.md`). |
| **Determinism** - Consistent results | ✅ PASS | Injected clock (`FIXED_TIME`) and id factories; no real waits; the only environment read is the integration-lane URL in `tests/storage/test_storage_postgres_integration.py`, which is integration-marked and skipped locally. |
| **Readability & Maintainability** - Clear structure | ✅ PASS | Arrange-Act-Assert and docstrings in the new tests; parametrized ids for boundary matrices. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | **Baseline:** Python 99.38% lines, 97.76% branches; TypeScript 100% lines, 100% branches<br>**Command:** launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch`; launcher `jest --coverage`<br>**Artifact:** `evidence/baseline/pytest-coverage-baseline.2026-12-04T12-28.md`, `jest-coverage-baseline.2026-12-04T12-28.md`<br>**Timestamp:** 2026-12-04 12:28 |
| **No Coverage Regression** | ✅ PASS | **Post-change coverage:** Python 99.46% / 98.03%; TypeScript 100% / 100%<br>**Change:** Python +0.08% lines, +0.27% branches; TypeScript +0.00% / +0.00%<br>**Status:** `--compare-all phase0` 92 entries, drops=0; `--compare-all phase0-jest` 48 entries, drops=0 (`coverage-per-file.2026-12-04T22-16.md`) |
| **Changed Files Meet Thresholds** | ✅ PASS | **Post-change coverage:** lowest `storage/postgres_container.py` 99.12% line, 95.00% branch; `sidecar/foundation_services.py` 97.37% line, 100% branch; every other new or modified production file 100% / 100%<br>**Thresholds:** 85% line, 75% branch (root `CLAUDE.md` `## Coverage Thresholds`)<br>**Status:** PASS |
| **New Code Coverage ≥90%** | ✅ PASS | Python 99.73% lines (1118/1121 new production lines; 207/208 branches); TypeScript 100% lines. |
| **Comprehensive Coverage** | ⚠️ PARTIAL | Units are well covered, but no test exercises the selector with an `invalid_file` settings source; that path holds the defect of blocking finding 1. |
| **Positive Flows** - Valid inputs | ✅ PASS | Decimal round trip, upsert insert and update, migration ordering, selector `ready`, container `up`, settings load and update. |
| **Negative Flows** - Invalid inputs | ✅ PASS | `ExactDecimal` type and value rejection; settings validation matrix; handler -32602 cases; malformed quoted diff paths. |
| **Edge Cases** - Boundary conditions | ✅ PASS | Trailing-zero scale, precision overflow, port and timeout bounds, empty `upsert` rows, octal escapes, trailing tab. |
| **Error Handling** - Error paths | ✅ PASS | `MigrationGapError`, `SchemaAheadError`, failed migration rollback, `StorageUnavailableError`, container helper errors and exit codes, `SettingsIOError` to -32003. |
| **Concurrency** - If applicable | ✅ PASS | `create_memory_database()` shared across threads; selector lock tests through the factory `on_call` hook; busy gate -32007. |
| **State Transitions** - If applicable | ✅ PASS | `not_initialized`, `ready`, `unavailable`, `identity_mismatch`, `schema_ahead`, `invalidate()` reset, identity adoption after `database_id` null. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.38% lines / 97.76% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.46% lines / 98.03% branches (5862/5894 lines, 1545/1576 branches). Change: +0.08% lines / +0.27% branches. New/changed-code coverage: 99.73% lines (1118/1121 new production lines covered; 207/208 branches; every changed line of the four modified files covered). New files: `storage/postgres_container.py` 99.12% line and 95.00% branch (113/114, 19/20; the uncovered line is the `__main__` guard); `sidecar/foundation_services.py` 97.37% / 100% (74/76, 10/10; lines 196 and 201, the production id and clock defaults); `storage/catalog.py`, `database.py`, `engines.py`, `errors.py`, `migrations.py`, `selection.py`, `types.py`, `upsert.py`, `__init__.py`, `settings/*` (6 modules), `credentials/*` (4 modules), `sidecar/handlers_settings.py` 100% / 100%. Modified files: `sidecar/__init__.py` 100% (4/4; Phase 0 100%); `sidecar/context.py` 100% / 100% (81/81, 8/8; Phase 0 100% / 100%); `sidecar/dispatcher.py` 100% / 100% (94/94, 24/24; Phase 0 100% / 100%); `scripts/privacy/sources.py` 100% / 100% (158/158, 54/54; Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-coverage-baseline.2026-12-04T12-28.md`, `evidence/qa-gates/final-qc-pytest.2026-12-04T22-15.md`, `evidence/qa-gates/coverage-per-file.2026-12-04T22-16.md`, `artifacts/python/coverage.json`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches (1506/1506 lines, 881/881 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (`desktop/shared/protocol/v1-methods.ts` 100% line and 100% branch; Phase 0 100% / 100%). No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-coverage-baseline.2026-12-04T12-28.md`, `evidence/qa-gates/final-qc-jest.2026-12-04T22-16.md`, `artifacts/typescript/coverage/coverage-summary.json`.
- PowerShell, C#: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions on full result objects and error codes; parametrized ids. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Present in the new test files reviewed. |
| **Document Intent** | ✅ PASS | Docstrings on every new test and fake (`selection_fakes.py`). |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | No network, Docker process, or vault access in unit tests; the Postgres tests are integration-marked and run only in CI. |
| **Use Mocks/Stubs** | ✅ PASS | Recording engine factory, fake process runner, fake `KeyringApi`, in-memory settings file system; `LocalSettingsFileSystem` tested with monkeypatched file operations. |
| **Environment Stability** | ✅ PASS | No temporary files (`scope-check.2026-12-04T22-17.md` Grep for `tmp_path`, `tmpdir`, `tempfile`: 0 matches in new and changed tests). |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document is the required policy audit for the branch at the reviewed head. |

---

## 2. General Code Change Policy Compliance

### 2.1 Before Making Changes

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify the objective** | ✅ PASS | `issue.md` (Work Mode `full-feature`), `spec.md` (AC1-AC31), `user-story.md` (US1-US14), research. |
| **Read existing change plans** | ✅ PASS | `plan.2026-12-03T12-07.md`, every task checked; preflight records. |
| **Document the plan** | ✅ PASS | Task checks P1-T1 to P7-T5, phase gates P1-P7, final-QC records, scope check, self-review, two deviation records, follow-ups. |

### 2.2 Design Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Simplicity first** | ✅ PASS | SQLAlchemy Core without ORM; explicit provider tuple; small modules. |
| **Reusability** | ✅ PASS | `Database` and `upsert` shared by downstream children; field checks reused by validation. |
| **Extensibility** | ✅ PASS | Per-package migrations; `CredentialStore` and `EngineFactory` protocols; keyword-only constructors. |
| **Separation of concerns** | ⚠️ PARTIAL | I/O isolated behind adapters. The selector writes settings during a probe without regard to the settings source, which causes blocking finding 1. |

### 2.3 Module & File Structure

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Cohesive modules** | ✅ PASS | `validation.py` split into parsing and `field_checks.py` during final QA. |
| **At or below the 800-line hard limit** | ✅ PASS | Reviewer logical line counts at the head (split on line terminators): largest changed covered file `tests/scripts/privacy/test_privacy_cli.py` 730 (729 at the merge base); largest production file `scripts/privacy/sources.py` 477; largest new module `settings/validation.py` 407. `config/file-size-baseline.json` unchanged. One non-blocking 700-line Warning (code review). |
| **Public vs internal** | ✅ PASS | Underscore-prefixed helpers; explicit `__all__`. |
| **No circular dependencies** | ✅ PASS | `field_checks` imports nothing from `settings`; dependency-cruiser clean. |

### 2.4 Naming, Docs, and Comments

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Descriptive names** | ✅ PASS | `StorageSelector`, `ExactDecimal`, `apply_retailer_password_policy`, `DiffParseError`. |
| **Docs/docstrings** | ✅ PASS | Google-style docstrings throughout; `StorageSelector._check_identity` repeats its `Args:` section (Low note). |
| **Comment why, not what** | ✅ PASS | Branch and loop intent comments in the new modules. |

### 2.5 After Making Changes - Toolchain Execution

| Requirement | Status | Evidence |
|------------|--------|----------|
| **1. Formatting** | ✅ PASS | **Command:** `poetry run black --check .`; `npm run format:check`<br>**Result:** 236 files unchanged; Prettier clean |
| **2. Linting** | ✅ PASS | **Command:** `poetry run ruff check --no-fix`; `npm run lint`<br>**Result:** clean; ESLint 0 |
| **3. Type checking** | ✅ PASS | **Command:** `poetry run pyright`; `npm run typecheck`<br>**Result:** 0 errors each |
| **4. Architecture boundaries** | ✅ PASS | **Command:** `npm run lint:arch`<br>**Result:** 0 violations (57 modules, 157 dependencies) |
| **5. Testing** | ✅ PASS | **Command:** launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch`; launcher `jest --coverage`<br>**Result:** pytest 1906 passed; Jest 590 passed |
| **Full toolchain loop** | ✅ PASS | Pass 3 clean after two recorded restarts (`deviation-final-qa-restart.2026-12-04T22-14.md`); contract tests inside pytest and Jest; integration lane runs in CI. |
| **Explicit reporting** | ✅ PASS | Commands and exit codes under `evidence/baseline/`, `evidence/other/`, `evidence/qa-gates/`. |

### 2.6 Summarize and Document

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Summarize changes** | ✅ PASS | Commit messages; `scope-check.2026-12-04T22-17.md`. |
| **Design choices explained** | ✅ PASS | `deviation-integration-lane.2026-12-04T22-02.md`, `deviation-final-qa-restart.2026-12-04T22-14.md`. |
| **Update supporting documents** | ✅ PASS | `CLAUDE.md` `## Architecture` and `## Trunk and CI`, `docs/developer-tooling.md`, `quicken_helper/storage/README.md`, epic E2. |
| **Provide next steps** | ✅ PASS | `follow-ups.2026-12-04T22-19.md` (seven follow-ups, integration pull request statements). |

---

## 3. Language-Specific Code Change Policy Compliance

### Section 3A: Python Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Black, Ruff, Pyright strict** | ✅ PASS | `final-qc-python-static.2026-12-04T22-15.md`: 0 findings each. |
| **Type annotations** | ✅ PASS | Complete annotations; `cast` with string types instead of suppressions; no `Any` outside the `TypeEngine[Any]` return required by SQLAlchemy's `load_dialect_impl`. |
| **Suppressions** | ✅ PASS | Two `# noqa: S603 - static analysis can't verify runtime validation` (executables resolved with `shutil.which`) and nine `# noqa: S105 - test fixture data` in tests, all in the pre-authorized form; no `type: ignore` or `pragma: no cover`. |
| **Error handling** | ✅ PASS | Specific exception types; the only broad handler is the pre-existing dispatcher boundary. |
| **Import side effects** | ✅ PASS | `keyring` and `psycopg` imported lazily (`test_foundation_modules_defer_keyring_and_psycopg_imports`). |
| **New dependencies** | ✅ PASS | `sqlalchemy`, `psycopg[binary]`, `keyring` named by spec D8; reasons drafted for the integration pull request in `follow-ups.2026-12-04T22-19.md`. |

### Section 3B: TypeScript Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Prettier, ESLint, tsc** | ✅ PASS | `final-qc-typescript-static.2026-12-04T22-16.md`. |
| **Strong typing** | ✅ PASS | Three method entries added to `v1-methods.ts`; no `any`. |
| **Suppressions** | ✅ PASS | None added (`self-review.2026-12-04T22-20.md`). |
| **Architecture boundaries** | ✅ PASS | `desktop/shared` change only; dependency-cruiser clean. |

---

## 4. Language-Specific Unit Test Policy Compliance

### Section 4A: Python Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use pytest; mirrored layout** | ✅ PASS | `tests/storage/`, `tests/settings/`, `tests/credentials/`, `tests/deploy/postgres/`, `tests/sidecar/`; no duplicate basenames. |
| **No temporary files** | ✅ PASS | In-memory adapters; `os.replace` verified with monkeypatched file operations. |
| **Property tests** | ✅ PASS | `hypothesis` quote-then-unquote round trip for `parse_diff` (AC28). |

### Section 4B: TypeScript Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Use Jest; `*.test.ts`** | ✅ PASS | `protocol-v1.contract.test.ts`, `channels.test.ts`, `v1-methods.test.ts` updated. |
| **Use the launcher** | ✅ PASS | **Command:** `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage`<br>**Result:** 590 passed |

---

## 5. Test Coverage Detail

| Test Name | Scenario Type | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `tests/storage/test_storage_types.py` | Decimal round trip, rejection matrix, dialect compile | `types.py` 45/45, 16/16 | ✅ |
| `tests/storage/test_storage_migrations.py` | Registry errors, ordering, rollback, schema ahead | `migrations.py` 113/113, 34/34 | ✅ |
| `tests/storage/test_storage_selection.py`, `test_storage_selection_identity.py` | Engine selection, unavailable, identity | `selection.py` 147/147, 28/28 | ✅ (no `invalid_file` scenario) |
| `tests/storage/test_storage_postgres_container.py` | Fake-runner scenarios, exit codes | `postgres_container.py` 113/114, 19/20 | ✅ |
| `tests/settings/*` | Paths, defaults, validation, store | `settings/*` 100% / 100% | ✅ |
| `tests/credentials/*` | Stores, keyring mapping, policy | `credentials/*` 100% / 100% | ✅ |
| `tests/sidecar/test_sidecar_settings_handlers.py`, `test_sidecar_foundation_services.py`, `test_sidecar_contract.py` | Handlers, lazy wiring, contracts | `handlers_settings.py` 45/45; `foundation_services.py` 74/76 | ✅ |
| `tests/scripts/privacy/test_privacy_sources.py` | Unquoting, pinned arguments | `sources.py` 158/158, 54/54 | ✅ |

**Not covered:** `postgres_container.py` line 397 (`__main__` guard) and one branch; `foundation_services.py` lines 196 and 201 (production id and clock defaults).

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 1906 pytest; 590 Jest | ✅ |
| Tests Passed | 1906 (100%); 590 (100%) | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | pytest 10 s; Jest 3 s | ✅ Fast |
| Functions/Classes Tested | every new public function and class has a direct test | ✅ |
| Test File Size | largest changed test file 730 logical lines (`test_privacy_cli.py`) | ⚠️ Warning (non-blocking, at or above 700) |
| Code Coverage | Python 99.46% / 98.03%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For Python:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Black Formatting | `poetry run black --check .` | 236 files unchanged | ✅ |
| Ruff Linting | `poetry run ruff check --no-fix` | All checks passed | ✅ |
| Pyright Type Checking | `poetry run pyright` | 0 errors, 0 warnings | ✅ |
| Lock consistency | `poetry check --lock` | exit 0 (pre-existing advisory warning) | ✅ |
| Pytest Tests | launcher `pytest --cov=quicken_helper --cov=scripts --cov-branch` | 1906 passed | ✅ |

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | clean | ✅ |
| ESLint | `npm run lint` | 0 findings | ✅ |
| tsc | `npm run typecheck` | 0 errors | ✅ |
| dependency-cruiser | `npm run lint:arch` | 0 violations | ✅ |
| Jest | launcher `jest --coverage` | 590 passed; per-file thresholds met | ✅ |

**For the workflow:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| actionlint | `actionlint .github/workflows/ci.yml` (local, `task-check.P7-T2.2026-12-04T22-03.md`) | exit 0 | ✅ |
| SHA pins | pin check over `uses:` lines (local) | the new job reuses the pinned `checkout`, `setup-python`, and `cache` SHAs | ✅ |

**Notes:**
Static stages were read from the final-QC artifacts (22:15 and 22:16 UTC) and were not re-run by the reviewer.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 236 unchanged; Ruff 0; Pyright 0 errors; `poetry check --lock` exit 0 | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `evidence/qa-gates/final-qc-python-static.2026-12-04T22-15.md` |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 1906 passed | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `evidence/qa-gates/final-qc-pytest.2026-12-04T22-15.md` |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.46% line, 98.03% branch against 85% / 75% | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `final-qc-pytest.2026-12-04T22-15.md`; reviewer read of `artifacts/python/coverage.json`. CI result pending (no run for the branch) |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 590 passed; 100% / 100% | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `final-qc-typescript-static.2026-12-04T22-16.md`, `final-qc-jest.2026-12-04T22-16.md` |
| Workflow lint (local equivalent) | pass | actionlint exit 0; pins verified | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `evidence/other/task-check.P7-T2.2026-12-04T22-03.md`. CI result pending |
| Privacy scan (tree mode, local equivalent) | pass | PRV001-PRV012 all 0; baselined 3; stale 0 (generic rules, no owner patterns) | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `evidence/qa-gates/privacy-tree-scan.2026-12-04T22-18.md`. CI result pending (AC29) |
| Postgres integration (Linux) | fail | not run (no local equivalent; no CI run exists) | ee63acd6d5bf489ec08ec2e76add0ed12ed2e670 | `evidence/other/deviation-integration-lane.2026-12-04T22-02.md`. Recorded as `fail` because no passing evidence exists; it is pending, not a failed run (AC23, US13) |

The reviewed head from `git rev-parse HEAD` is `ee63acd6d5bf489ec08ec2e76add0ed12ed2e670`; `artifacts/pr_context.summary.txt` was generated at 2026-12-04 22:23:24 UTC at the same head with merge base `2f4e93851d24e9ead17eea0030fea584895494ed`.

---

## Evidence Location Compliance

- `git diff --name-status 2f4e938..HEAD` lists no path under `artifacts/` (reviewer run). All feature evidence is under `.dev/active/0063-storage-settings-foundation/evidence/<kind>/` (`baseline`, `other`, `qa-gates`).
- `validate_evidence_locations.py --root .` could not run: the repository has no copy of the script. The manual diff scan replaces it. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

No `vendored-coverage-exemptions.json` beside either coverage output. `.push-down-manifest.json` is not in the branch diff. `[tool.coverage.run]` and `jest.config.cjs` are unchanged; no `omit` or `exclude` entry was added. Verdict: PASS.

## Other Workflow Rules

- `modified-workflow-needs-green-run`: **triggered**. `.github/workflows/ci.yml` adds job `postgres-integration` and extends `needs` of `full-run-marker` and `ci-required-gate`. No run of workflow `CI` exists for the head. Blocking, classified `awaiting_ci`; the run occurs on the integration pull request (`child_ci: integration_only`).
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.
- Harness-managed files: `.claude/agent-memory/orchestrator/MEMORY.md` and `feedback_owner_pause_directive.md` are in the diff under the owner rule that agent memory is committed with the work; neither is a key of `.push-down-manifest.json`. `CLAUDE.md` is edited in `## Architecture` and `## Trunk and CI` only.
- Privacy: fixtures use synthetic values (`synthetic-db-secret`, `db.example.invalid`, `/synthetic/data`); `compose.yaml` holds no password literal; the CI service uses trust authentication.
- Owner directives: the delegation carries no `Owner directives:` block; no decision is recorded.

---

## 8. Gaps and Exceptions

### Identified Gaps

- Blocking (`autonomous`, design): `invalid-settings-file-rewritten-and-engine-switched`. Reviewer reproduction with the branch's own fakes (`tests/storage/selection_fakes.make_selector`) and a settings document `{"storage": {"engine": "postgres", "postgres": {"port": 70000}}}`: `load()` returns `invalid_file` with error `storage.postgres.port`; `status()` returns engine `sqlite`, state `ready`; the engine factory received one `sqlite` call; the settings file changed and now holds `"engine": "sqlite"` and `"port": 55432`. Cause: `StorageSelector._probe` uses `SettingsStore.current()` (defaults for an invalid file) and `_check_identity` calls `SettingsStore.update({"storage": {"database_id": ...}})`, which writes the defaults over the file.
- Blocking (`awaiting_ci`): no green run of workflow `CI` for a branch that modifies `.github/workflows/ci.yml`; AC23, AC29 (Privacy scan part), US13, and the Postgres half of US2 depend on that run.
- Non-blocking: see `code-review.2026-12-04T22-29.md` (one Medium, four Low, one Warning, Info notes).

### Approved Exceptions

- Integration lane not run locally, recorded in `deviation-integration-lane.2026-12-04T22-02.md` (test-execution policy).
- Final-QA restarts recorded in `deviation-final-qa-restart.2026-12-04T22-14.md`.
- No baseline entry, coverage exclusion, or unauthorized suppression was added.

### Removed/Skipped Tests

- None removed. `tests/storage/test_storage_postgres_integration.py` skips at module level when `QUICKEN_HELPER_TEST_POSTGRES_URL` is unset (by design; runs in the `postgres-integration` job).

---

## 9. Summary of Changes

The branch adds the storage, settings, and credential foundation of epic #62, three sidecar methods, a Postgres container helper, a Linux Postgres integration CI job, and the privacy-scanner fixes. Local evidence shows every toolchain stage clean and every new or modified production file above the coverage thresholds. One behavioral defect in the selector's interaction with an invalid settings file requires a code change.

---

## 10. Compliance Verdict

### Overall Status: ❌ REMEDIATION REQUIRED

All toolchain and coverage rows pass at head `ee63acd`. Blocking finding 1 needs a code change in the selector (and a test for the `invalid_file` path); blocking finding 2 is resolved by the integration pull request's CI run, not by a code change.

---

### Policy-by-Policy Summary

#### General Code Change Policy (Section 2)
- ✅ Before Making Changes
- ⚠️ Design Principles: probe writes settings regardless of an invalid source (blocking finding 1)
- ✅ Module & File Structure: no covered file above 800 lines; one 700-line Warning
- ✅ Naming, Docs, Comments
- ✅ Toolchain Execution: pass 3 clean
- ✅ Summarize & Document

#### Language-Specific Code Change Policy (Section 3)
- ✅ Python: Black, Ruff, Pyright strict clean; authorized suppressions only
- ✅ TypeScript: no `any`, no suppression, boundaries clean

#### General Unit Test Policy (Section 1)
- ✅ Core Principles; ⚠️ Coverage & Scenarios (missing `invalid_file` selector scenario); ✅ Test Structure; ✅ External Dependencies; ✅ Policy Audit

#### Language-Specific Unit Test Policy (Section 4)
- ✅ Python: mirrored, unique basenames, no temporary files, property test
- ✅ TypeScript: Jest with per-file thresholds

---

### Metrics Summary

- ✅ 1906/1906 pytest and 590/590 Jest tests passing
- ✅ Python 99.46% / 98.03%; TypeScript 100% / 100%; lowest changed production file 97.37% line, 95.00% branch
- ⚠️ File size: `tests/scripts/privacy/test_privacy_cli.py` 730 lines (Warning)
- ⚠️ No CI run for the branch at review time

---

### Recommendation

**Request changes**

1. Make `StorageSelector` refuse to open storage or write settings while the settings source is `invalid_file` (for example state `unavailable` with detail `settings file is invalid`), expose the source from `SettingsStore` for that check, and add selector tests for an invalid file with engine `postgres` and with engine `sqlite` asserting no engine call and an unchanged file.
2. After remediation, carry the CI-dependent criteria to the integration pull request's CI run.

---

## Appendix A: Test Inventory

- Added: 20 test files under `tests/storage/`, `tests/settings/`, `tests/credentials/`, `tests/deploy/postgres/`, `tests/sidecar/` (including `selection_fakes.py`)
- Modified: `tests/sidecar/sidecar_harness.py`, `test_sidecar_contract.py`, `test_sidecar_main.py`, `tests/scripts/privacy/test_privacy_cli.py`, `test_privacy_sources.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`
- Deleted: none

---

## Appendix B: Toolchain Commands Reference

**For Python:**
```bash
env -u VIRTUAL_ENV poetry run black --check .
env -u VIRTUAL_ENV poetry run ruff check --no-fix
env -u VIRTUAL_ENV poetry run pyright
env -u VIRTUAL_ENV poetry check --lock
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
git rev-parse HEAD
git merge-base origin/epic/all-in-one-helper-integration HEAD
git diff --stat 2f4e938..HEAD
git diff --name-status 2f4e938..HEAD
git diff 2f4e938..HEAD -- .github/workflows/ci.yml pyproject.toml .gitignore CLAUDE.md .dev/epics/all-in-one-helper/epic.md deploy/postgres/compose.yaml scripts/privacy/sources.py quicken_helper/sidecar
python <scratch>/cov.py artifacts/python/coverage.json      # per-file and total figures
python <scratch>/sizes63.py <scratch>/changed.txt           # logical line counts and TypeScript summary
env -u VIRTUAL_ENV poetry run python <scratch>/probe_invalid63.py   # invalid-settings reproduction
gh run list --branch feature/storage-settings-foundation-63-r1 --limit 5
gh pr list --head feature/storage-settings-foundation-63-r1 --state all
```

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-04  
**Policy Version:** Current (as of audit date)
