# Policy Compliance Audit: Amazon Export Adapter (Issue #65), remediation cycle 1 re-audit

---

**Audit Date:** 2026-12-06  
**Code Under Test:** base `origin/epic/all-in-one-helper-integration` at merge base `31e0ea028d6401993e8132d82cf971756691e0bc` and reviewed head `b9e2a9425fb3c8972298d66367b76df5304cd2f5` (branch `feature/amazon-export-adapter-65-exec-r3`, working tree clean); feature change at `83f74bca3fa9821b042c7a0ede06a4d08fa3af17`.  
**Review Type:** Remediation re-audit (cycle 1 exit; epic #62 child 4, fast mode, `child_ci: integration_only`; no pull request and no workflow run)

**Coverage Metrics by Language:**

| Language | Files Changed | Tests | Test Result | Baseline Coverage | Post-Change Coverage | New Code Coverage |
|----------|--------------|-------|-------------|-------------------|---------------------|-------------------|
| Python (`.py`) | 32 files on the branch (11 production files added, 2 modified, 19 test and support files); none changed in this cycle | 3173 tests (`final-pytest.2026-12-05T14-53.md`) | ✅ 3173 pass, 0 fail | 99.57% lines, 98.37% branches (`Phase 0 baseline`) | 99.67% lines, 98.65% branches (artifact at `cc75526`; no Python file changed since) | 100% lines (737/737 statements of the 11 new production files), 99.4% branches (157/158) |
| TypeScript (`.ts`) | 3 production files added, 4 modified (`v1-methods.ts`, `useSidecarTask.ts`, `sources.ts`, and `OrdersView.tsx` this cycle), tests added or modified (including `OrdersView.test.tsx`) | 770 tests in 78 suites | ✅ 770 pass, 0 fail | 100% lines, 100% branches (`Phase 0 baseline`) | 100% lines, 100% branches (2000/2000 lines, 1111/1111 branches) | 100% lines (103/103 added production lines covered: 102 new panel lines plus the 1 changed `OrdersView.tsx` line), 100% branches |
| JSON contracts (`.json`) | 4 added, 1 modified; none changed this cycle | Python and TypeScript contract tests | ✅ pass | N/A (data files) | N/A (data files) | N/A |
| Markdown and other | feature folder, evidence, agent-memory notes | N/A | N/A | N/A | N/A | N/A |

### Coverage Evidence Checklist

- Python baseline coverage artifact: `.dev/active/0065-amazon-export-adapter/evidence/baseline/pytest-baseline.2026-12-05T09-20.md`
- Python post-change coverage artifact: `.dev/active/0065-amazon-export-adapter/evidence/qa-gates/final-pytest.2026-12-05T14-53.md`. The local `artifacts/python/coverage.json` is absent in this worktree (untracked output); `git diff cc75526..HEAD` lists no Python file, so the artifact figures, which the previous review re-read from the JSON file, apply to the reviewed head.
- TypeScript baseline coverage artifact: `.dev/active/0065-amazon-export-adapter/evidence/baseline/jest-baseline.2026-12-05T09-34.md`
- TypeScript post-change coverage artifact: `.dev/active/0065-amazon-export-adapter/evidence/qa-gates/final-jest.2026-12-06T00-28.md`; reviewer re-read of `artifacts/typescript/coverage/coverage-summary.json` (2000/2000 lines, 1111/1111 branches; `OrdersView.tsx` 76/76 lines, 25/25 branches)
- PowerShell baseline coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- PowerShell post-change coverage artifact: N/A - out of scope (no PowerShell file in the branch diff)
- Per-language comparison summary: section 1.2.1 below; `evidence/qa-gates/coverage-compare.2026-12-06T00-29.md`

**CI-proven checks:** none. No child pull request or workflow run exists (`child_ci: integration_only`).

---

## Executive Summary

The remediation commit `83f74bc` adds one line to `desktop/renderer/orders/OrdersView.tsx` and two tests to `tests/desktop/renderer/orders/OrdersView.test.tsx`, the two #64 files that owner directive OD-26 permitted for this cycle. The change is additive: the existing item text node and every existing assertion are unchanged. The previous blocking finding (U2, unit price and item tax not shown) is resolved. Toolchain, coverage, file-size, suppression, dependency, evidence-location, privacy, and scope checks pass on the reviewed head. No blocking finding remains. AC15 (CI-dependent) is pending integration CI and is not counted as a finding.

**Policy documents evaluated:**
- ✅ `.claude/rules/general-code-change.md`
- ✅ `.claude/rules/general-unit-test.md`
- ✅ `.claude/rules/quality-tiers.md` (not adopted: `quality-tiers.yml` absent; not applicable)
- ✅ `.claude/rules/tonality.md`
- ✅ `.claude/rules/architecture-boundaries.md`

**Language-specific policies evaluated:**
- ✅ `.claude/rules/python.md` + `.claude/rules/python-suppressions.md` (no Python change this cycle; previous audit stands)
- ✅ `.claude/rules/typescript.md` + `.claude/rules/typescript-suppressions.md`
- N/A `.claude/rules/powershell.md` (no PowerShell file in the diff)

**Temporary artifacts cleanup:**
- ✅ No generated output or temporary file is in the diff since the previous head.

---

## Rejected Scope Narrowing

The delegation restricts attention to the OD-26 change and states "do not re-run format, lint, or type checks (read the final-QC static artifact)". The audit scope stays the full branch diff `31e0ea0..b9e2a94`; the statement is applied as an evidence-model instruction (results are read from the final-QC artifacts) and removes no file, language, or check. All criteria and policies are re-evaluated for the full branch, with unchanged areas tied to the previous review by the empty diff `cc75526..HEAD` outside `OrdersView.tsx`, its test, and the review and evidence records. No caller text was rejected.

---

## 1. General Unit Test Policy Compliance

### 1.1 Core Principles

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Independence** | ✅ PASS | Jest parallel workers, 770 passed; added tests build their own fake bridge. |
| **Isolation** | ✅ PASS | One behavior per added test (values; null amounts). |
| **Fast Execution** | ✅ PASS | Jest about 5 s for 770 tests. |
| **Determinism** | ✅ PASS | No timer, file, or network use in the added tests. |
| **Readability & Maintainability** | ✅ PASS | Descriptive names and Arrange/Act/Assert comments. |

### 1.2 Coverage and Scenarios

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Baseline Coverage Documented** | ✅ PASS | Python 99.57% / 98.37%; TypeScript 100% / 100% (`evidence/baseline/`). |
| **No Coverage Regression** | ✅ PASS | TypeScript 100% / 100% to 100% / 100%; `OrdersView.tsx` baseline 100% to 100% (`coverage-compare.2026-12-06T00-29.md`). |
| **Changed Files Meet Thresholds** | ✅ PASS | All changed production files at or above 85% line and 75% branch (root `CLAUDE.md`); `OrdersView.tsx` 76/76 and 25/25. |
| **New Code Coverage** | ✅ PASS | The changed line of `OrdersView.tsx` is covered by both added tests; both `amountText` branches are exercised on the item line. |
| **Comprehensive Coverage** | ✅ PASS | No uncovered line in any changed TypeScript production file. |
| **Positive Flows** | ✅ PASS | Test `shows unit price and item tax on each item line`. |
| **Negative Flows** | ✅ PASS | Test `shows Not stated for a null unit price and item tax`. |
| **Edge Cases** | ✅ PASS | Null amounts. |
| **Error Handling** | ✅ PASS | Not affected by this change. |
| **Concurrency / State Transitions** | ✅ PASS | Not affected by this change. |

### 1.2.1 Per-Language Coverage Comparison

- Python (`.py`): Baseline: 99.57% lines / 98.37% branches (from the `Phase 0 baseline` artifact) -> Post-change: 99.67% lines / 98.65% branches (full final-QC run of `cc75526`; 9377/9408 lines, 2269/2300 branches; no Python file changed since). Change: +0.10% lines / +0.28% branches. New/changed-code coverage: 100% lines (737/737 statements of the 11 new production files covered) and 99.4% branches (157/158); the 2 modified production files 100% / 100%. No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/pytest-baseline.2026-12-05T09-20.md`, `evidence/qa-gates/final-pytest.2026-12-05T14-53.md`.
- TypeScript (`.ts`): Baseline: 100% lines / 100% branches (from the `Phase 0 baseline` artifact) -> Post-change: 100% lines / 100% branches (2000/2000 lines, 1111/1111 branches). Change: +0.00% lines / +0.00% branches. New/changed-code coverage: 100% lines (103/103 added production lines covered) and 100% branches; changed `OrdersView.tsx` 76/76 lines and 25/25 branches (baseline 100% / 100%); new panel files `AmazonImportPanel.tsx`, `amazonImportApi.ts`, `amazonImportState.ts` and modified `v1-methods.ts`, `useSidecarTask.ts`, `sources.ts` each 100% / 100%. No regression on changed lines. Governing thresholds: 85% line and 75% branch (root `CLAUDE.md`). Disposition: PASS. Evidence: `evidence/baseline/jest-baseline.2026-12-05T09-34.md`, `evidence/qa-gates/final-jest.2026-12-06T00-28.md`, `evidence/qa-gates/coverage-compare.2026-12-06T00-29.md`.
- PowerShell, C#, Bash: zero changed files on the branch; no coverage verdict required.

### 1.3 Test Structure and Diagnostics

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clear Failure Messages** | ✅ PASS | Assertions on exact item text within the `Items` list. |
| **Arrange-Act-Assert Pattern** | ✅ PASS | Section comments in both added tests. |
| **Document Intent** | ✅ PASS | Descriptive Jest titles. |

### 1.4 External Dependencies and Environment

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Avoid External Dependencies** | ✅ PASS | Fake merge bridge only. |
| **Use Mocks/Stubs** | ✅ PASS | `createFakeMergeApi`. |
| **Environment Stability** | ✅ PASS | No temporary file, wall-clock wait, or network call. |

### 1.5 Policy Audit Requirement

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Pre-submission Review** | ✅ PASS | This document; executor self-review `evidence/qa-gates/self-review.2026-12-06T00-31.md` (25 rows, 0 FAIL). |

---

## 2. General Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| **Clarify objective / read plans / document the plan** | ✅ PASS | `remediation-inputs.2026-12-06T00-15.md`, `remediation-plan.2026-12-06T00-15.md`, task-check and phase-gate evidence for P1-T1 and P1-T2. |
| **Simplicity and reusability** | ✅ PASS | One JSX line reusing `amountText`. |
| **Module & file structure; 800-line limit** | ✅ PASS | `OrdersView.tsx` 343 and `OrdersView.test.tsx` 332 logical lines; no file at or above 700 lines changed this cycle; `v1-methods.ts` 755 (advisory Warning in the code review, unchanged); `config/file-size-baseline.json` not in the diff. |
| **Naming, docs, comments** | ✅ PASS | Existing TSDoc kept; test titles descriptive. |
| **Formatting** | ✅ PASS | `final-ts-static.2026-12-06T00-27.md`: `format:check` exit 0. |
| **Linting** | ✅ PASS | `lint` exit 0. |
| **Type checking** | ✅ PASS | `typecheck` exit 0. |
| **Architecture boundaries** | ✅ PASS | `lint:arch` exit 0. |
| **Testing** | ✅ PASS | `final-jest.2026-12-06T00-28.md`: 78 suites, 770 passed, 0 failed, exit 0. |
| **Renderer build** | ✅ PASS | `build:renderer` exit 0. |
| **Summarize changes** | ✅ PASS | Commit messages of `83f74bc` and `b9e2a94`; self-review. |

## 3. Language-Specific Code Change Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| TypeScript: no suppression, no `any`, no `as`, no new dependency | ✅ PASS | The diff `62c2aed..HEAD` adds none; `package.json` and `package-lock.json` not in the diff. |
| Python: unchanged since the previous audit | ✅ PASS | `git diff cc75526..HEAD` lists no Python path; previous audit section 3A stands. |
| JSON contracts: unchanged | ✅ PASS | No contract path in the diff since `cc75526`. |
| Test location | ✅ PASS | `tests/desktop/renderer/orders/OrdersView.test.tsx` mirrors the production path. |

---

## 4. Language-Specific Unit Test Policy Compliance

| Requirement | Status | Evidence |
|------------|--------|----------|
| Jest, mirrored layout, launcher | ✅ PASS | `tests/desktop/renderer/orders/OrdersView.test.tsx` mirrors `desktop/renderer/orders/OrdersView.tsx`; run through the launcher (770 passed). |
| Per-file thresholds | ✅ PASS | `jest.config.cjs` applies the `CLAUDE.md` thresholds to each file under `desktop/`; the run passed with no threshold failure. |
| Fake timers; no wall-clock wait | ✅ PASS | No timer use added. |
| Python | ✅ PASS | No Python test changed since the previous audit. |

---

## 5. Test Coverage Detail

| Module group | Tests | Lines Covered | Status |
|-----------|--------------|---------------|--------|
| `desktop/renderer/orders/OrdersView.tsx` (changed this cycle) | `tests/desktop/renderer/orders/OrdersView.test.tsx` | 76/76 lines, 25/25 branches | ✅ |
| Other changed TypeScript production files (`amazon/` panel, `sources.ts`, `useSidecarTask.ts`, `v1-methods.ts`) | `tests/desktop/renderer/orders/**`, merge and protocol tests | 100% lines, 100% branches each | ✅ |
| Changed Python production files (unchanged since `cc75526`) | `tests/orders/adapters/amazon/**`, `tests/sidecar/**` | 100% lines each; branches at least 95.45% | ✅ |

**Not covered:** no uncovered line in any changed production file.

---

## 6. Test Execution Metrics

| Metric | Value | Status |
|--------|-------|--------|
| Total Tests | 3173 pytest and 770 Jest | ✅ |
| Tests Passed | 100% | ✅ |
| Tests Failed | 0 | ✅ |
| Execution Time | Jest about 5 s; pytest 42.06 s (previous head) | ✅ Fast |
| Test File Size | largest test file touched this cycle 332 logical lines | ✅ PASS |
| Code Coverage | Python 99.67% / 98.65%; TypeScript 100% / 100% | ✅ |

---

## 7. Code Quality Checks

**For TypeScript:**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Prettier | `npm run format:check` | exit 0 (`final-ts-static.2026-12-06T00-27.md`) | ✅ |
| ESLint | `npm run lint` | exit 0 | ✅ |
| tsc | `npm run typecheck` | exit 0 | ✅ |
| dependency-cruiser | `npm run lint:arch` | exit 0 | ✅ |
| Renderer build | `npm run build:renderer` | exit 0 | ✅ |
| Jest | launcher `jest --coverage` | 770 passed (`final-jest.2026-12-06T00-28.md`) | ✅ |

**For Python:** unchanged since `cc75526`; Black, Ruff, Pyright, and pytest results in `final-python-static.2026-12-05T14-53.md` and `final-pytest.2026-12-05T14-53.md` (3173 passed) apply.

**Reviewer checks (check-only):**

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Cycle scope | `git diff 62c2aed..HEAD` over non-`.dev` paths | only `OrdersView.tsx` (+1) and `OrdersView.test.tsx` (+51); no deletion | ✅ |
| Prior-to-review scope | `git diff cc75526..62c2aed --name-only` | review records and agent-memory notes only | ✅ |
| Coverage re-read | `artifacts/typescript/coverage/coverage-summary.json` | totals 2000/2000 and 1111/1111; `OrdersView.tsx` 76/76 and 25/25 | ✅ |
| Commit identity | `git log` bodies over `31e0ea0..HEAD` | no `Claude-Session` trailer | ✅ |

The reviewer did not re-run the static toolchains or the test suites, as the delegation directed.

---

## CI Cross-check

| Check | Claimed outcome | Claimed figure | Head | Source |
|-------|-----------------|----------------|------|--------|
| quality-checks7 / Python 3.13 static (local equivalent) | pass | Black 381 unchanged; Ruff 0; Pyright 0 errors (no Python change since `cc75526`) | b9e2a9425fb3c8972298d66367b76df5304cd2f5 | `final-python-static.2026-12-05T14-53.md`; CI result pending |
| quality-checks7 / Code Quality & Tests (3.13) (local equivalent) | pass | pytest 3173 passed | b9e2a9425fb3c8972298d66367b76df5304cd2f5 | `final-pytest.2026-12-05T14-53.md`; CI result pending |
| Enforce Python coverage thresholds (step, local equivalent) | pass | 99.67% line, 98.65% branch against 85% / 75% | b9e2a9425fb3c8972298d66367b76df5304cd2f5 | `final-pytest.2026-12-05T14-53.md`; CI result pending |
| desktop / TypeScript toolchain (local equivalent) | pass | Prettier, ESLint, tsc, dependency-cruiser clean; Jest 770 passed; 100% / 100%; renderer build | b9e2a9425fb3c8972298d66367b76df5304cd2f5 | `final-ts-static.2026-12-06T00-27.md`, `final-jest.2026-12-06T00-28.md`; CI result pending |
| Privacy scan (local equivalent) | pass | PRV001-PRV012 all 0 at `cc75526`; the cycle adds only synthetic test values | b9e2a9425fb3c8972298d66367b76df5304cd2f5 | previous review range run; owner-pattern leg pending CI (AC15) |
| Desktop packaging smoke | fail | not run locally; no CI run | b9e2a9425fb3c8972298d66367b76df5304cd2f5 | Recorded as `fail` because no passing evidence exists; pending integration CI, non-blocking under `child_ci: integration_only`. |

The reviewed head from `git log -1` is `b9e2a9425fb3c8972298d66367b76df5304cd2f5`.

---

## Evidence Location Compliance

- All evidence of this feature is under `.dev/active/0065-amazon-export-adapter/evidence/<kind>/` (`baseline/`, `other/`, `qa-gates/`, `remediation-baseline/`). `git diff --name-only 31e0ea0..HEAD` lists no path under `artifacts/baselines/`, `artifacts/qa/`, `artifacts/evidence/`, or `artifacts/coverage/`. `remediation-baseline/` holds the cycle baseline under the feature evidence folder. Verdict: PASS.

## Documentation Surface Check

`docs/documentation-estate/docs-profile.json` is absent on the branch head; the check is not applicable and produces no finding.

## Vendored Push-Down Exemptions

`.push-down-manifest.json`, `config/`, `pyproject.toml`, and `jest.config.cjs` are not in the diff; no `omit`, `exclude`, or `coveragePathIgnorePatterns` entry was added. Verdict: PASS.

## Owner Directive Compliance

| Rule | Status | Evidence |
|------|--------|----------|
| OD-26: only `OrdersView.tsx` and `OrdersView.test.tsx` changed among #64 files | ✅ PASS | `git diff 62c2aed..HEAD` over non-`.dev` paths lists exactly those two files; `ordersViewFixtures.ts` unchanged. |
| OD-26: additive; existing behavior and tests unchanged | ✅ PASS | The production diff adds one line and removes none; the test diff adds 51 lines and removes none; the existing item text node is unchanged. |
| OD-24: per-order imports, no emulated atomicity | ✅ PASS | No change to `quicken_helper/**` since `cc75526`. |

OD-24 and OD-26 are named in the delegation prose and applied as recorded in the remediation inputs. OD-29 (`accept_nonblocking_deviation`, the commit-history deviation) reached this agent through the pass-down hook; the decision is recorded in `artifacts/orchestration/owner-directive-decisions/a04cf3e995453a358/OD-29.md`:

`OWNER-DIRECTIVE-DECISION: OD-29 | accept_nonblocking_deviation | honored | 2026-12-06T00:25:30Z | The review raises no finding on commit-history trailers (no Claude-Session line found in 31e0ea0..HEAD bodies); the directive changes no verdict and the rule is applied going forward.`

## Other Workflow Rules

- CI-dependent items (`Privacy scan` with owner patterns for AC15, `Desktop packaging smoke`, `CI Required Gate`) are non-blocking and pending integration CI.
- Tier classification: `quality-tiers.yml` is absent; not applicable.
- File-size baseline: unchanged.

---

## 8. Gaps and Exceptions

### Identified Gaps

- None blocking. The previous finding `unit-price-and-item-tax-not-shown` is resolved (see the feature audit, U2).
- Non-blocking notes (code review): folder-path error mapping (`os.walk`), result counts re-derived from the start date, `v1-methods.ts` at 755 logical lines (advisory Warning).
- Pending integration CI (non-blocking): AC15, `Desktop packaging smoke`, `CI Required Gate`.

### Approved Exceptions

- None requested.

### Removed/Skipped Tests

- None.

---

## 9. Summary of Changes

The cycle adds one line to `OrdersView.tsx` (unit price and item tax in a child element of each item line) and two tests in `OrdersView.test.tsx`, plus cycle evidence, the remediation plan and inputs, and the U2 check-off in `user-story.md`. The rest of the branch (the Amazon export adapter, the sidecar method, the contracts, and the import panel) is unchanged since the previous review.

---

## 10. Compliance Verdict

### Overall Status: ✅ COMPLIANT

All local policy checks pass on the reviewed head; the previous blocking finding is resolved; AC15 and the CI jobs are pending integration CI and are not findings.

### Recommendation

Proceed to the integration branch. There, confirm `Privacy scan`, `quality-checks7`, `desktop / TypeScript toolchain`, `Desktop packaging smoke`, and `CI Required Gate`, then check off AC15.

---

## Appendix A: Test Inventory

- Added this cycle: two Jest tests in `tests/desktop/renderer/orders/OrdersView.test.tsx` (`shows unit price and item tax on each item line`, `shows Not stated for a null unit price and item tax`).
- Earlier branch tests (unchanged): `tests/orders/adapters/amazon/**`, `tests/sidecar/test_sidecar_handlers_orders_amazon.py`, `tests/desktop/renderer/orders/amazon/**`, and the modified contract and pin tests listed in the previous audit.
- No test removed or skipped.

---

## Appendix B: Toolchain Commands Reference

```bash
git log -1
git diff 62c2aed..HEAD
git diff cc75526..62c2aed --name-only
git diff --name-only 31e0ea028d6401993e8132d82cf971756691e0bc..HEAD
```

The static and test results are read from `final-ts-static.2026-12-06T00-27.md` and `final-jest.2026-12-06T00-28.md`.

---

**Audit Completed By:** feature-review agent  
**Audit Date:** 2026-12-06  
**Policy Version:** Current (as of audit date)
