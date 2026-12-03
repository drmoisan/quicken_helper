# Feature Audit: Desktop Front-End TypeScript Toolchain and CI Job (#45)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0045-desktop-frontend-toolchain`
**Base Branch:** `origin/epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-frontend-toolchain-45`
**Work Mode:** `full-feature`
**Audit Type:** First review

---

## Scope and Baseline

- **Base branch:** `origin/epic/gui-modernization-integration` (commit `546ad3f8868960b70dd6f9c2e13b0fa4118bde58`; pull request #51 targets `epic/gui-modernization-integration`)
- **Head branch/commit:** `feature/desktop-frontend-toolchain-45` (commit `a415a7b9d326f3f7edc598b0a08e69ceb8fb3658`, pull request #51)
- **Merge base:** `546ad3f8868960b70dd6f9c2e13b0fa4118bde58`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 08:08:24 UTC at head `a415a7b9d326f3f7edc598b0a08e69ceb8fb3658`) and `git diff 546ad3f..a415a7b`
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0045-desktop-frontend-toolchain/evidence/**`
  - Additional evidence: `gh run view 47064293652 --json headSha,conclusion,event` and the job logs, `gh pr checks 51`, `gh pr view 51 --json headRefOid,baseRefName,body` (reviewer runs); reviewer read of `artifacts/typescript/coverage/coverage-summary.json` and `artifacts/python/coverage.json` of the final runs
  - Epic constraints: `.dev/epics/gui-modernization/epic.md` `## Owner Constraints` and `## Shared Design Decisions` (D6, D11)
- **Feature folder used:** `.dev/active/0045-desktop-frontend-toolchain`
- **Requirements source:** `spec.md` (`## Acceptance Criteria`, 18 criteria) and `user-story.md` (`## Acceptance Criteria`, 18 criteria with the same text, except that two items name "spec DD17" and "spec `## Dependencies`")
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The early-draft criteria in `issue.md` are superseded by the spec.
- **Scope note:** At the committed head, 11 criteria are checked in each source. This review checked off AC-17 in both. Six criteria (AC-1, AC-2, AC-5, AC-6, AC-12, AC-13) depend on CI at the PR head; they are verified PASS here against run 47064293652 and stay unchecked for the orchestrator S9 check-off. Policy conditions are recorded in `policy-audit.2026-12-03T08-15.md`.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0045-desktop-frontend-toolchain/spec.md` — AC-1 to AC-18 (numbered here in source order)
- `.dev/active/0045-desktop-frontend-toolchain/user-story.md` — US-1 to US-18 (same criteria in the same order)

### From spec.md

1. AC-1: `npm ci`, `format:check`, `lint`, `typecheck`, `lint:arch`, and Jest with coverage exit 0 locally with evidence and in the `desktop / TypeScript toolchain` job on the PR head.
2. AC-2: `npm run build:renderer` exits 0 locally and in the job.
3. AC-3: the boundary-violation fixture is rejected naming `renderer-no-node-builtins`; the CI step fails otherwise; local output under `evidence/other/`.
4. AC-4: `.dependency-cruiser.cjs` defines the D6 rules plus `no-circular` and `not-to-unresolvable`; `lint:arch` reports zero violations.
5. AC-5: `dependabot.yml` lists `npm` at `/` in `all-dependencies` with semver-major ignores for `typescript` and `eslint`, and passes `Validate dependabot.yml`.
6. AC-6: existing Python CI jobs pass on the PR head; local Black, Ruff, Pyright, and pytest coverage match the Phase 0 baseline.
7. AC-7: every TypeScript production file meets the `CLAUDE.md` thresholds per file; no production file excluded from `collectCoverageFrom`.
8. AC-8: `jest.config.cjs` reads both thresholds from `CLAUDE.md`, has no literal figure, and throws naming the missing metric.
9. AC-9: `eslint.config.mjs` satisfies each ESLint requirement of `typescript.md`.
10. AC-10: no `@ts-ignore`, `@ts-nocheck`, file-level `eslint-disable`, or unauthorized suppression.
11. AC-11: each production module has a mirrored test with `jest.resetAllMocks()` in `afterEach`, no real timers, no temporary file.
12. AC-12: `ci.yml` job `typescript-checks` (name, `windows-latest`) in both `needs:` lists; every `uses:` SHA-pinned; `Workflow lint` passes.
13. AC-13: `CI full run` and `CI Required Gate` succeed on the PR head with `typescript-checks` among their needs.
14. AC-14: `.gitattributes` sets `eol=lf` only for the DD17 paths; no `.py` file changed.
15. AC-15: `pyproject.toml` excludes `node_modules` for Pyright and Black; `.gitignore` has `/node_modules/`, `/dist/`, `/coverage/`.
16. AC-16: `CLAUDE.md` and `docs/developer-tooling.md` describe the toolchain, the new check and gate membership, and the `npm` ecosystem, consistent with `ci.yml`.
17. AC-17: the PR body lists every added runtime and development dependency with its reason.
18. AC-18: no harness-managed file and none of the four Tk modules modified.

### From user-story.md

US-1 to US-18 repeat AC-1 to AC-18 in the same order and are evaluated with them.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 / US-1 TypeScript stages | PASS | Local: `final-qc-typescript-static.2026-12-03T08-03.md` (`npm ci`, `format:check`, `lint` 0 problems, `typecheck` 0 errors, `lint:arch` 0 violations, all exit 0) and `final-qc-jest.2026-12-03T08-03.md` (launcher Jest with coverage, 8 passed, exit 0). CI: run 47064293652 job `desktop / TypeScript toolchain` success at head `a415a7b`; log shows `Tests: 8 passed, 8 total` and the per-file table. | `gh run view 47064293652 --json headSha,conclusion`; `gh run view --log --job 144107201728` | CI-dependent; left unchecked for the S9 check-off |
| 2 | AC-2 / US-2 renderer build | PASS | Local `renderer-build.2026-12-03T07-51.md` and the restart pass (exit 0); CI log `✓ built in 128ms` in the same job. | as row 1 | CI-dependent; left unchecked for the S9 check-off |
| 3 | AC-3 / US-3 boundary violation | PASS | `evidence/other/boundary-violation.2026-12-03T07-52.md` (exit 1, names `renderer-no-node-builtins`); `ci.yml` step fails on exit 0 or a missing rule name; CI log `error renderer-no-node-builtins: tests/desktop/architecture/fixtures/boundary-violation/desktop/renderer/imports-node-builtin.ts → fs`. | reviewer file read; CI log | Already checked |
| 4 | AC-4 / US-4 dependency-cruiser rules | PASS | `.dependency-cruiser.cjs` defines `renderer-only-renderer-and-shared`, `renderer-no-node-builtins`, `preload-allowed-imports`, `main-not-renderer`, `shared-no-other-layers`, `shared-no-node-or-electron`, `no-circular`, `not-to-unresolvable`, all `error`; `lint:arch` 0 violations (6 modules, 5 dependencies). | reviewer file read | Already checked |
| 5 | AC-5 / US-5 Dependabot | PASS | `dependabot.yml` diff adds `package-ecosystem: npm`, `directory: "/"`, `patterns: ["*"]`, `multi-ecosystem-group: all-dependencies`, and `ignore` of `version-update:semver-major` for `typescript` and `eslint`; local `check-jsonschema` pass (`workflow-check.2026-12-03T07-53.md`); `Workflow lint` success at the PR head. | `git diff 546ad3f..HEAD -- .github/dependabot.yml`; `gh pr checks 51` | CI-dependent; left unchecked for the S9 check-off |
| 6 | AC-6 / US-6 Python regression | PASS | `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)` success at the PR head; CI log `Line coverage 95.36%`, `Branch coverage 92.85%`. Local Black 174 unchanged, Ruff passed, Pyright 0 errors, pytest 1177 passed, totals 95.36% / 92.85% equal to the Phase 0 baseline, 0 of 83 files changed (`coverage-comparison.2026-12-03T08-04.md`). | `gh pr checks 51`; CI log | CI-dependent; left unchecked for the S9 check-off |
| 7 | AC-7 / US-7 per-file thresholds | PASS | `coverage-summary.json`: `clock.ts` 6/6, 2/2; `mount.tsx` 10/10, 2/2; `app.tsx` 2/2; `main.tsx` 2/2; `coverageThreshold` key `./desktop/**/*.{ts,tsx}`; `collectCoverageFrom` excludes only `desktop/**/*.d.ts`; `roots` includes `desktop` (proven by `self-review-fix.jest-roots.2026-12-03T08-02.md`). | reviewer read of the coverage summary and `jest.config.cjs` | Already checked |
| 8 | AC-8 / US-8 thresholds from `CLAUDE.md` | PASS | `jest.config.cjs` reads `CLAUDE.md` with `fs.readFileSync`; no numeric threshold literal; `readThreshold` throws `CLAUDE.md "## Coverage Thresholds" has no "- <metric> coverage >= NN%" line.`; `jest-threshold-check.2026-12-03T07-42.md` records the Line and Branch removal cases. | reviewer file read | Already checked |
| 9 | AC-9 / US-9 ESLint requirements | PASS | `strictTypeChecked`, `stylisticTypeChecked`, `parserOptions.project: true`, `no-floating-promises`, `no-misused-promises`, and every `no-unsafe-*` rule at `error`; plugins `office-addins`, `promise`, `security`, `import`, `react`, `react-hooks`; `no-restricted-syntax` at `error` for `desktop/**` and `tests/desktop/**`; seven probes rejected (`task-check.P1-T7.2026-12-03T07-48.md`). | reviewer file read; `eslint-config-check.2026-12-03T07-39.md` | Already checked |
| 10 | AC-10 / US-10 suppressions | PASS | Reviewer scan of the added lines under `desktop` and `tests/desktop`: no `eslint-disable`, `@ts-ignore`, `@ts-nocheck`, or `@ts-expect-error`. `import/no-unresolved` is off in configuration with a stated reason (code review Minor; not an inline suppression form). | `git diff ... | grep` | Already checked |
| 11 | AC-11 / US-11 mirrored tests | PASS | Four production modules, four mirrored test files, each with `afterEach` calling `jest.resetAllMocks()`; no timer call or temporary file (reviewer scan). | reviewer file read; Grep | Already checked |
| 12 | AC-12 / US-12 CI job | PASS | `ci.yml` job `typescript-checks`, name `desktop / TypeScript toolchain`, `runs-on: windows-latest`, `timeout-minutes: 15`; listed in `needs:` of `full-run-marker` and `ci-required-gate`; `actions/checkout@3d3c42e5... # v7.0.1`, `actions/setup-node@8fccf151... # v7.2.0`, `actions/upload-artifact@cf430e03... # v7.0.2`; `Workflow lint` success at the PR head. | `git diff ... -- .github/workflows/ci.yml`; `gh pr checks 51` | CI-dependent; left unchecked for the S9 check-off |
| 13 | AC-13 / US-13 gate jobs | PASS | `CI full run` pass and `CI Required Gate` pass on run 47064293652 at head `a415a7b`; both `needs:` lists contain `typescript-checks`. | `gh pr checks 51`; `gh run view 47064293652 --json headSha,conclusion` | CI-dependent; left unchecked for the S9 check-off |
| 14 | AC-14 / US-14 `.gitattributes` | PASS | Eleven `eol=lf` lines, exactly the DD17 paths; `git diff --name-only` lists no `.py` file; `git ls-files --eol` shows `i/lf w/lf` for the workspace files. | reviewer file read; `git ls-files --eol` | Already checked |
| 15 | AC-15 / US-15 Python isolation | PASS | `pyproject.toml` Black `extend-exclude` `'^/(\.claude|\.agents|\.codex|artifacts|node_modules)/'` and Pyright `exclude` with `"node_modules"`; `.gitignore` adds `/node_modules/`, `/dist/`, `/coverage/`. | `git diff ... -- pyproject.toml .gitignore` | Already checked |
| 16 | AC-16 / US-16 documentation | PASS | `CLAUDE.md` `## Toolchain` adds the seven-step TypeScript loop; `## Trunk and CI` lists six checks including `desktop / TypeScript toolchain`, its steps, its membership in both gates, and `npm` in the Dependabot sentence; `docs/developer-tooling.md` adds the TypeScript section, the CI table row (six checks), the five-ecosystem Dependabot list, and local validation. Consistent with the `ci.yml` job list. | reviewer diff read | Already checked |
| 17 | AC-17 / US-17 PR body dependencies | PASS | PR #51 body `## New npm Dependencies` lists all 24 direct packages (2 runtime, 22 development) with section, range, resolved version, and the spec reason, plus notes on transitive `ajv` and the absence of `electron`. | `gh pr view 51 --json body` | Newly checked off by this review in both sources (working tree) |
| 18 | AC-18 / US-18 protected files | PASS | `git diff --name-only 546ad3f..HEAD` contains no path under `AGENTS.md`, `.claude/`, `quicken_helper/`, `config/`, or `.push-down-manifest.json`; `CLAUDE.md` is not a push-down manifest key. | `git diff --name-only`; Grep of `.push-down-manifest.json` | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion in both sources is met at the reviewed head, including the six CI-dependent criteria, which are verified against CI run 47064293652 at head `a415a7b9d326f3f7edc598b0a08e69ceb8fb3658`. The policy audit `policy-audit.2026-12-03T08-15.md` records no blocking finding.

**Criteria summary:**
- **PASS:** 36 criteria (18 spec, 18 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 0 criteria
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None.

**Assessment of the disclosed handling:**

- Jest `roots` deviation: adds `desktop` to the planned value so untested production files are reported; required by DD12, proven, recorded, and disclosed in the PR body. Acceptable.
- `@testing-library/jest-dom` `^8`: the DD6 condition is met and recorded with the `npm view` output. Acceptable.
- `import/no-unresolved` off: reason stated in the configuration and the PR body; resolution covered by `tsc` and `not-to-unresolvable`. Acceptable; Minor improvement noted in the code review.
- Transitive `ajv`: dependency of ESLint 9 only; no direct dependency, consistent with the non-goal. Acceptable.
- Transitive advisories: disclosed as a follow-up. Acceptable.

**Recommended follow-up verification steps:**

1. Commit the AC-17 check-offs and these review records.
2. At S9, check off AC-1, AC-2, AC-5, AC-6, AC-12, and AC-13 (and US-1, US-2, US-5, US-6, US-12, US-13) and confirm CI on the resulting head.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** may be checked off in the authoritative source files where not already checked.
- CI-dependent criteria are checked off by the item's own orchestrator run at S9 after the CI green gate, under `### CI-Dependent Criteria`; this review leaves them unchecked although it verified them.
- No criterion is PARTIAL, FAIL, or UNVERIFIED.

Newly checked off by this review: AC-17 in `spec.md` and the matching item in `user-story.md` ("The pull-request body lists every added runtime and development dependency with its reason ..."). Only the checkbox state changed; the criterion text was not edited. The change is in the working tree and must be committed.

### AC Status Summary

- Source: `.dev/active/0045-desktop-frontend-toolchain/spec.md`, `.dev/active/0045-desktop-frontend-toolchain/user-story.md`
- Total AC items: 36 (18 spec, 18 user story)
- Checked off (delivered): 24 (12 per source, two of them by this review in the working tree)
- Remaining (unchecked): 12 (6 per source)
- Items remaining: AC-1 / US-1 (TypeScript stages locally and in the job), AC-2 / US-2 (renderer build), AC-5 / US-5 (Dependabot `npm` and schema step), AC-6 / US-6 (Python CI jobs and baseline match), AC-12 / US-12 (`typescript-checks` job, pins, `Workflow lint`), AC-13 / US-13 (`CI full run` and `CI Required Gate`). All six are verified PASS by this review and await the orchestrator S9 check-off.

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0045-desktop-frontend-toolchain/spec.md` | 18 | 12 | 6 | Checkbox-backed. AC-17 check-off uncommitted; six CI-dependent items verified PASS, pending S9 check-off. |
| `.dev/active/0045-desktop-frontend-toolchain/user-story.md` | 18 | 12 | 6 | Checkbox-backed. US-17 check-off uncommitted; six CI-dependent items verified PASS, pending S9 check-off. |
