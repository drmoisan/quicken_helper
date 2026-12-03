# Code Review: Desktop Front-End TypeScript Toolchain and CI Job (#45)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0045-desktop-frontend-toolchain`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 45.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `546ad3f8868960b70dd6f9c2e13b0fa4118bde58`)
**Head Branch:** `feature/desktop-frontend-toolchain-45` (reviewed head `a415a7b9d326f3f7edc598b0a08e69ceb8fb3658`, pull request #51)
**Review Type:** First review

---

## Executive Summary

The branch adds the root TypeScript workspace for the desktop front end (epic #44, decisions D6 and D11): npm package and lockfile, `tsconfig.json`, Prettier, ESLint flat configuration, Jest with `ts-jest` and per-file thresholds read from `CLAUDE.md`, dependency-cruiser layer rules, a Vite renderer build, four small production modules with mirrored tests, a committed boundary-violation fixture, the required CI job `typescript-checks`, a Dependabot `npm` entry, Python toolchain isolation, and documentation. Evidence reviewed: the full diff from `546ad3f` to `a415a7b` except the generated `package-lock.json` body; every new source, test, and configuration file in full; the `ci.yml`, `dependabot.yml`, `pyproject.toml`, `.gitignore`, `CLAUDE.md`, and `docs/developer-tooling.md` diffs; the baseline, task-check, phase-gate, final-QC, coverage-comparison, dependency-resolution, and self-review-fix records; `artifacts/typescript/coverage/coverage-summary.json` and `artifacts/python/coverage.json` of the final runs; `artifacts/pr_context.summary.txt` (generated 2026-12-03 08:08 UTC at the reviewed head); the PR #51 body; and CI run 47064293652 (job list, head SHA, logs of the TypeScript and Python test jobs).

**What changed:**
- Production: `desktop/shared/clock.ts` (`Clock`, `elapsedMilliseconds`), `desktop/renderer/app.tsx` (`App`), `mount.tsx` (`mountApp`, `applicationTitle`), `main.tsx` (entry wiring), `index.html`.
- Tests: four mirrored Jest files (8 tests); fixture importing `node:fs` under `tests/desktop/architecture/fixtures/boundary-violation/`.
- Configuration: `package.json`, `package-lock.json`, `.nvmrc`, `tsconfig.json`, `eslint.config.mjs`, `jest.config.cjs`, `run-jest.cjs`, `.dependency-cruiser.cjs`, `vite.config.ts`, `.prettierrc.json`, `.prettierignore`, `.gitattributes`.
- CI and automation: job `typescript-checks` with a fixture-inversion step; `needs:` of `full-run-marker` and `ci-required-gate`; Dependabot `npm` with semver-major ignores for `typescript` and `eslint`.
- Python isolation: `node_modules` in Pyright `exclude` and Black `extend-exclude`; `.gitignore` adds `/node_modules/`, `/dist/`, `/coverage/`.

**Top 3 risks:**
1. `import/no-unresolved` is disabled for every file in `eslint.config.mjs`. Resolution is still enforced by `tsc` and the dependency-cruiser `not-to-unresolvable` rule, so the practical gap is small, but the rule-off is configuration-wide rather than scoped (Minor).
2. `npm install` reported 18 moderate-severity advisories in transitive development dependencies. They do not affect production output, and the grouped Dependabot update now covers npm (Info).
3. The `.gitattributes` patterns `*.ts`, `*.tsx`, `*.cjs`, and `*.mjs` apply repository-wide, including to any harness file with those extensions pushed down later. No such file is tracked today (Info).

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. The items below are optional improvements and records housekeeping.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `eslint.config.mjs` | line 80 | `"import/no-unresolved": "off"` is set in the shared rule block, so it applies to every linted file. The comment states the reason (the import plugin's Node resolver ignores package `exports` maps) and that `tsc` and dependency-cruiser `not-to-unresolvable` cover resolution; the PR body records it as a deviation. It is a configuration-level rule change, not an inline suppression, so `typescript-suppressions.md` does not govern it directly. | In a later change, consider `eslint-import-resolver-typescript` (or the import plugin's TypeScript resolver settings) and re-enable the rule; otherwise keep the comment as the record. | Keeps the import plugin's resolution check meaningful once the shell adds more import surfaces. | Code read; `final-qc-typescript-static.2026-12-03T08-03.md` (`tsc` 0 errors, `lint:arch` 0 violations) |
| Info | `jest.config.cjs`, `run-jest.cjs`, `.dependency-cruiser.cjs` | whole files | `typescript.md` `## Coding Standards` says not to introduce CommonJS patterns. These three files are JavaScript tool configuration loaded as CommonJS by Jest, the launcher, and dependency-cruiser (spec DD3, DD11, DD15), not TypeScript code; ESLint applies `disableTypeChecked` and CommonJS globals to them only. | None required. If the policy is later clarified for configuration files, reference DD3, DD11, and DD15. | The rule targets TypeScript source; the configuration form is specified. | Spec DD3, DD11, DD15; `eslint.config.mjs` lines 104-117 |
| Info | `package-lock.json` | transitive development dependencies | `npm install` reported 18 moderate-severity advisories in transitive development dependencies and an unapproved install script for `@parcel/watcher` that was not run (`evidence/other/dependency-resolution.2026-12-03T07-35.md`). The PR body lists this under Risks and Follow-ups. | Review the advisories after the first grouped Dependabot run that includes npm. | Development-only exposure; tracked as a follow-up. | Dependency-resolution record; PR #51 body |
| Info | `jest.config.cjs` | lines 20-50 | The threshold pattern is `^- Line coverage >= ([\d.]+)%` with post-validation, while the CI step uses `(\d+(?:\.\d+)?)%`. The reviewer checked the accepted forms: both accept `85` and `85.5`; both reject `85.`, `.5`, and multi-dot figures (the CI pattern by not matching, the Jest reader by the `startsWith`/`endsWith` and `Number` checks). Behavior is equivalent; the textual difference is explained in the JSDoc. | None required. | Two readers of the same lines stay consistent. | Code read; CI step script in `ci.yml` lines 144-170; `jest-threshold-check.2026-12-03T07-42.md` |
| Info | `.gitattributes` | lines 5-8 | `*.ts text eol=lf`, `*.tsx`, `*.cjs`, and `*.mjs` match those extensions anywhere in the repository, not only under the workspace paths. `git ls-files` lists no tracked file with these extensions outside the new workspace files, so nothing is renormalized today. | If harness push-down later adds `.mjs` or `.ts` files under `.claude/`, confirm that LF is acceptable for them. | Avoids an unplanned line-ending change in pushed-down files. | `git ls-files '*.ts' '*.tsx' '*.cjs' '*.mjs'`; `git ls-files --eol` (all `i/lf w/lf`) |
| Info | `.dev/active/0045-desktop-frontend-toolchain/spec.md`, `user-story.md` | `## Acceptance Criteria` | This review checked off AC-17 (PR body) in both files in the working tree. The six CI-dependent criteria are verified PASS by this review and remain for the orchestrator check-off at S9. | Commit the check-offs with the review records; check off the CI-dependent criteria at S9 and confirm CI on the resulting head. | `acceptance-criteria-tracking` `### CI-Dependent Criteria`. | `git diff` of the two files (checkbox state only) |

---

## Detailed Review Notes

### Production code

- `desktop/shared/clock.ts`: pure; reads the injected clock once; throws `RangeError` with both instants in ISO form. No Node or DOM dependency, consistent with `shared-no-node-or-electron`.
- `desktop/renderer/mount.tsx`: rejects a null container with a message naming `#root`; wraps the app in `StrictMode`; returns the `Root` so callers can unmount. Explicit `JSX.Element` and `Root` return types.
- `desktop/renderer/main.tsx`: one call, `mountApp(document.getElementById("root"))`, as DD14 requires; measured and covered.
- `desktop/renderer/app.tsx`: `readonly` prop; semantic `main` and `h1`.

### Tests

- `main.test.tsx` uses `jest.isolateModulesAsync` with a mocked `mount` module so the entry's import-time side effect runs inside the test and the assertion reads the mock calls from the same registry. The pattern is correct for a module with a top-level side effect.
- `mount.test.tsx` unmounts in `act` during teardown; `root` is reset to `undefined` so the null-container test does not unmount a stale root.
- No timers are involved in any unit, so the absence of `jest.useFakeTimers()` is consistent with the testing standard ("where time is involved").

### Configuration

- `jest.config.cjs`: `roots` includes `desktop` so `collectCoverageFrom` sees untested production files; proven by the recorded diagnostic run. One glob threshold key; no `global` key; no literal figure.
- `.dependency-cruiser.cjs`: the `(^|/)desktop/<layer>/` form lets the same rules apply inside the fixture folder; `renderer-no-node-builtins` uses `dependencyTypes: ["core"]`; `shared-no-node-or-electron` builds its pattern from `builtinModules`, covering `node:`-prefixed and bare names.
- `ci.yml`: the fixture step suspends `errexit` only around the expected failure, checks both the exit status and the rule name, and ends with an explicit `exit 0`. The job is Windows-hosted; the workflow-level `defaults.run.shell: bash` (`ci.yml` lines 25-27) makes the step run under bash rather than the Windows default `pwsh`, and the run 47064293652 log shows the rejection line `error renderer-no-node-builtins: ... → fs` followed by the step's success message.
- `dependabot.yml`: the `npm` entry mirrors the existing entries and adds the two semver-major ignores of DD20; schema-validated in `Workflow lint`.

### Typed-Python review

No `.py` file is in the diff. The `pyproject.toml` change adds `node_modules` to two exclusion lists; Black, Ruff, Pyright, and pytest results are identical to the `Phase 0 baseline`.

---

## File Size Advisory

No covered file in the diff is at or above 700 logical lines; the largest is `eslint.config.mjs` at 118. No Warning row applies. `config/file-size-baseline.json` is not changed.

---

## Verdict

No Blocker or Major finding. One Minor and five Info findings, none blocking. Recommendation: approve after the review records and the AC-17 check-offs are committed.
