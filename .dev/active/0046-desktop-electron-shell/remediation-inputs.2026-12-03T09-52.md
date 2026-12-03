# Remediation Inputs: desktop-electron-shell (#46)

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: design

- Base: `origin/epic/gui-modernization-integration` (merge base `9168b6d15f647ae19904dc9e2b4b0d12f832f307`)
- Reviewed head: `011ae8e45984f7a13e32b5025f4437bc899614fa` (no pull request yet)
- Review artifacts:
  - `.dev/active/0046-desktop-electron-shell/policy-audit.2026-12-03T09-52.md`
  - `.dev/active/0046-desktop-electron-shell/code-review.2026-12-03T09-52.md`
  - `.dev/active/0046-desktop-electron-shell/feature-audit.2026-12-03T09-52.md`

One finding routes to remediation. The path is `full` because the fix edits `vite.config.ts`, which is not in the branch diff. AC-17 and AC-18 are orchestrator-owned and await PR creation and S9; they are not listed as findings.

## Blocking Findings

### Finding 1: renderer-assets-not-loadable-under-loadFile

- Severity: Major
- Files: `vite.config.ts` (add `base`); consumer `desktop/main/index.ts` lines 31 and 71; new test under `tests/desktop/contracts/` (for example `renderer-build-base.contract.test.ts`)
- Description: the renderer build uses the Vite default `base: "/"`, so `dist/renderer/index.html` references `/assets/index-<hash>.js`. The new main entry loads that file with `loadFile`, and under `file://` the root-absolute URL resolves to the file-system root, not `dist/renderer/assets/`. The renderer script is not loaded, so `npm run desktop:start` shows no React root and no `SidecarStatusBanner`.
- Resolution: set `base: "./"` in `vite.config.ts`; add a Jest test that loads the renderer Vite configuration and asserts the relative base (no build or Electron launch in the test, per D10); run `npm run build:desktop` and record in `evidence/qa-gates/` that `dist/renderer/index.html` references `./assets/`; run the toolchain loop and keep every per-file coverage entry at or above the thresholds.
Remediability: autonomous
Remediability-Evidence: The change is a one-key edit to a repository configuration file plus a unit test, both on the branch, with no external service, owner decision, or policy change involved.
Finding-Scope: contained

## Non-Blocking Notes (not remediation items)

- `tests/desktop/main/index.test.ts` uses `jest.useFakeTimers()`, which spec decision 11 reserves for the adapter tests; add a deviation record (Minor).
- Spawn `error` events arrive in `handshaking`, not `starting` as the spec table states; behaviorally equivalent (Info).
- Ajv strict sub-options relaxed for the sidecar-owned schemas; recorded (Info).
- Include `electron`, `ajv`, and `@types/node` in the PR body (AC-18), then confirm the Python CI jobs at S9 (AC-17).
