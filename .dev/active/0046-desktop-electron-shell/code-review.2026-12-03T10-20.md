# Code Review: Desktop Electron Shell (#46)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0046-desktop-electron-shell`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 46.
**Base Branch:** `origin/epic/gui-modernization-integration` (merge base `9168b6d15f647ae19904dc9e2b4b0d12f832f307`)
**Head Branch:** `feature/desktop-electron-shell-46` (reviewed head `aff7616cb1eb6f7cde9af1656e0c56f1c69e3013`; no pull request yet)
**Review Type:** Re-review after remediation cycle 1 (previous review `code-review.2026-12-03T09-52.md` at `011ae8e45984f7a13e32b5025f4437bc899614fa`)

---

## Executive Summary

The branch adds the Electron desktop shell of epic #44: the sidecar lifecycle state machine (D8), an NDJSON framer and JSON-RPC client, IPC handlers that check sender, allowlist, params, and lifecycle state and never reject (D7), a sandboxed preload bridge, window options with CSP and navigation denial, Python command resolution, a renderer client, status store, and status banner, ajv contract tests (D2), a dependency-cruiser rule for Electron value imports, and the Vite configurations. This re-review covers the full diff `9168b6d..aff7616` (131 paths), with particular attention to the cycle delta `011ae8e..aff7616`: `vite.config.ts` (two lines added), the new `tests/desktop/contracts/renderer-build-base.contract.test.ts` (43 lines), and the review, remediation, and evidence records. Evidence reviewed: the cycle code diff in full; `remediation-plan.2026-12-03T09-57.md` (all tasks checked); `renderer-base-fail-before.2026-12-03T10-09.md`, `phase-gate.P1.2026-12-03T10-13.md`, `renderer-build-base.2026-12-03T10-13.md`, `scope-check.2026-12-03T10-13.md`, `self-review.2026-12-03T10-13.md`, and the two new deviation records; the rebuilt `dist/renderer/index.html`; `artifacts/typescript/coverage/coverage-summary.json` (gate run, 617/617 lines, 299/299 branches); and `artifacts/pr_context.summary.txt` (generated 2026-12-03 10:16:15 UTC at the reviewed head).

**What changed in the cycle:**
- Configuration: `vite.config.ts` adds `base: "./"` with a comment stating that `loadFile` serves `index.html` under `file://`.
- Tests: `renderer-build-base.contract.test.ts` asserts the `base: "./"` line and the `outDir: "../../dist/renderer"` line of the committed `vite.config.ts` by reading the file as text.
- Records: previous review artifacts, remediation inputs and plan, remediation baselines, task checks, gate, build-base evidence, scope check, self-review, two deviation records, and one feature-review agent memory file.

**Top 3 risks:**
1. The base test checks the configuration text with anchored regular expressions, not the resolved Vite configuration; an equivalent but differently written key (for example a computed value) would fail the test, and a change in another file that also affects the base would not be detected (Info).
2. No automated check exercises the built renderer under `file://` (D10 forbids launching Electron); the build-output check is a one-time evidence record, not a gate (Info).
3. The Ajv contract tests relax three Ajv strict sub-options for the sidecar-owned schemas; recorded and justified (Info).

**PR readiness recommendation:** **Ready** — no blocking finding remains. AC-17 and AC-18 are orchestrator-owned and resolve at PR creation and S9.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Info | `vite.config.ts`; `desktop/main/index.ts` | `vite.config.ts` line 8 | Previous finding 1 (renderer assets not loadable under `loadFile`) is resolved. `base: "./"` makes the built `dist/renderer/index.html` reference `./assets/index-0dRcJvxs.js`, which resolves to `dist/renderer/assets/` under `file://`. The renderer `dev` server is unaffected by a relative base. | None. | Restores the runtime path of spec decision 3 and the user-story scenario "Application start and sidecar failure". | Reviewer read of `vite.config.ts` and the rebuilt `dist/renderer/index.html`; `renderer-build-base.2026-12-03T10-13.md` (0 root-absolute references); fail-before record exit 1 |
| Info | `tests/desktop/contracts/renderer-build-base.contract.test.ts` | lines 22-42 | The test reads `vite.config.ts` as text and matches `^\s*base: "\.\/",?$` and the `outDir` line, because importing the ESM `vite` and `@vitejs/plugin-react` packages under the CommonJS Jest transform is not possible; the TSDoc states this. Prettier fixes the quote style and layout, so the text form is stable under the toolchain. | Optional: if the Jest transform later supports ESM, assert on the imported configuration object instead. | Text matching is a reasonable guard given D10 and the ESM constraint. | Code read; TSDoc of `readRendererViteConfig` |
| Info | `tests/desktop/main/index.test.ts` | lines 167-175 | Previous Minor finding 2 (`jest.useFakeTimers()` outside the spec decision 11 allowance) is resolved by a deviation record giving the reason (the entry wires the real `systemTimers` adapter) and containment (`useRealTimers` in `afterEach`). | None. | Spec and tests are now reconciled through the record. | `deviation-index-fake-timers.2026-12-03T10-13.md` |
| Info | `.dev/active/0046-desktop-electron-shell/evidence/qa-gates/phase-gate.P1.2026-12-03T10-13.md` | Union and Rule | The remediation gate ran Jest over every test under `tests/desktop/` instead of the one-file union, because a coverage-mode run of one test fails the configured per-file thresholds. The extension measures the whole coverage population and lowers no threshold; it is directed by the remediation plan and recorded. | None. | Process deviation with no quality cost. | `deviation-remediation-gate-coverage-scope.2026-12-03T10-13.md` |
| Info | `desktop/main/sidecar-lifecycle.ts` | `launch()`; `attach()` | Carried from the previous review: an asynchronous spawn `error` arrives in `handshaking`, not `starting` as the spec table lists; end state and restart counting match the spec. | None required; optionally note the transient `handshaking` status in the spec table. | Behaviorally equivalent. | Code read |
| Info | `tests/desktop/contracts/protocol-v1.contract.test.ts` | `createAjv` | Carried: `strictTypes` and `strictRequired` off, `allowUnionTypes` on, `strictSchema` on, for the sidecar-owned schemas. | Revisit when the sidecar child next edits the schemas. | Recorded deviation. | `deviation-ajv-strict.2026-12-03T09-00.md` |
| Info | `package.json` | `devDependencies` | Carried: `electron`, `ajv`, and `@types/node` must be stated in the PR body (AC-18, orchestrator-owned). | Use `pr-statements.2026-12-03T09-39.md` for the PR body. | Epic owner constraint. | `dependency-check.2026-12-03T08-54.md` |
| Info | `artifacts/typescript/coverage/lcov.info` | untracked | The local `lcov.info` (09:35 UTC) predates the gate and lists only two files; `coverage-summary.json` (10:11 UTC) holds the gate run over the whole population. Not committed. | None; CI regenerates both. | Avoids reading a selection run as a repository-wide figure. | File times; `coverage-summary.json` 25 files |

---

## Detailed Review Notes

### Remediation delta

- `vite.config.ts`: the added key is placed beside `root`; `root`, `plugins`, and `build` are unchanged, so the dev server and the output folder are unaffected. `vite.desktop.config.ts` (main and preload library builds) is a separate configuration and does not inherit this key, which is correct because those bundles are loaded by Node `require`, not by URL.
- `renderer-build-base.contract.test.ts`: resolves the configuration path from `__dirname`, carries one single-line `security/detect-non-literal-fs-filename` suppression with a specific reason, resets mocks in `afterEach`, and uses AAA comments. The second test (`outDir`) pins the coupling with `desktop/main/index.ts`, which builds `indexPath` from `dist/renderer`.
- Fail-before evidence: the base test failed with exit 1 before the edit while the `outDir` test passed, which shows the test detects the defect it guards.

### Production code (unchanged in the cycle)

- `sidecar-lifecycle.ts`, `ipc-handlers.ts`, `window-options.ts`, and the two entries are unchanged since the previous review; the observations recorded there still hold, and every production file remains at 100% line and branch coverage.

### Typed-Python review

No `.py` file is in the diff. The cycle-0 Python regression run (Black, Ruff, Pyright clean; pytest 1465 passed) applies because the cycle changed no Python-relevant file.

---

## File Size Advisory

No covered file in the diff is at or above 700 logical lines; the largest is `desktop/main/sidecar-lifecycle.ts` at 466 and the largest test file `tests/desktop/contracts/protocol-v1.contract.test.ts` at 376. The cycle's files are `vite.config.ts` (14) and `renderer-build-base.contract.test.ts` (43). No Warning row applies. `config/file-size-baseline.json` is not changed.

---

## Verdict

No blocking finding. Previous Major finding 1 and Minor finding 2 are resolved. Eight Info notes are non-blocking. Recommendation: proceed to the pull request.
