# Feature Audit: Desktop Electron Shell (#46)

---

**Audit Date:** 2026-12-03
**Feature Folder:** `.dev/active/0046-desktop-electron-shell`
**Base Branch:** `origin/epic/gui-modernization-integration`
**Head Branch:** `feature/desktop-electron-shell-46`
**Work Mode:** `full-feature`
**Audit Type:** Re-audit after remediation cycle 1 (previous audit `feature-audit.2026-12-03T09-52.md`)

---

## Scope and Baseline

- **Base branch:** `origin/epic/gui-modernization-integration` (commit `9168b6d15f647ae19904dc9e2b4b0d12f832f307`; the pull request will target `epic/gui-modernization-integration`)
- **Head branch/commit:** `feature/desktop-electron-shell-46` (commit `aff7616cb1eb6f7cde9af1656e0c56f1c69e3013`; no pull request yet)
- **Merge base:** `9168b6d15f647ae19904dc9e2b4b0d12f832f307`
- **Evidence sources:**
  - Primary: `artifacts/pr_context.summary.txt` (generated 2026-12-03 10:16:15 UTC at head `aff7616cb1eb6f7cde9af1656e0c56f1c69e3013`, merge base above) and `git diff 9168b6d..aff7616` (131 paths)
  - Secondary baseline diff: `artifacts/pr_context.appendix.txt`
  - Feature evidence: `.dev/active/0046-desktop-electron-shell/evidence/**` (cycle-0 final QA; cycle-1 gate `phase-gate.P1.2026-12-03T10-13.md`, `renderer-build-base.2026-12-03T10-13.md`, `renderer-base-fail-before.2026-12-03T10-09.md`, `scope-check.2026-12-03T10-13.md`, `self-review.2026-12-03T10-13.md`, deviation records)
  - Additional evidence: reviewer read of `artifacts/typescript/coverage/coverage-summary.json`, the rebuilt `dist/renderer/index.html`, `vite.config.ts`, and the new contract test
  - Epic constraints: `.dev/epics/gui-modernization/epic.md` D2, D6, D7, D8, D10
- **Feature folder used:** `.dev/active/0046-desktop-electron-shell`
- **Requirements source:** `spec.md` `## Acceptance Criteria` (18 criteria) and `user-story.md` `## Acceptance Criteria` (9 criteria)
- **Work mode resolution note:** `issue.md` states `- Work Mode: full-feature`, so `spec.md` and `user-story.md` are the authoritative sources. The `spec.md` `## Definition of Done` checklist is a template checklist, not an AC section, and is not counted.
- **Scope note:** At the committed head, 16 spec criteria and all 9 user-story criteria are checked. AC-17 and AC-18 are orchestrator-owned and resolve at PR creation and S9. The previous blocking runtime finding (renderer assets under `loadFile`) is closed, so the user-story scenario "Application start and sidecar failure" is now observable in the built shell as far as asset loading is concerned.

---

## Acceptance Criteria Inventory

**Authoritative AC source files for this run:**
- `.dev/active/0046-desktop-electron-shell/spec.md` — AC-1 to AC-18 (numbered here in source order)
- `.dev/active/0046-desktop-electron-shell/user-story.md` — US-1 to US-9 (numbered here in source order)

### From spec.md

1. AC-1: lifecycle tests with injected fakes cover start, handshake success, major mismatch (including -32001) to `fatal` without restart, handshake timeout, and a second missed ping triggering a restart.
2. AC-2: at most three consecutive restarts before `fatal` `restart_limit_reached`; counter resets on the first ok ping, not on handshake success.
3. AC-3: graceful shutdown sends `system.shutdown`, ends stdin, does not kill a process that exits in time, kills one that does not.
4. AC-4: a command resolution error enters `fatal` without restart; every transition publishes a `SidecarStatus`.
5. AC-5: `resolveSidecarCommand` covers the env override, `.venv` on Windows and other platforms, fallback to `python`, and `isPackaged`.
6. AC-6: preload exposes `quickenHelper` once with only the listed members; listeners never receive the IPC event.
7. AC-7: allowlist and untrusted sender return error envelopes with the stated codes and write no request; exactly four channels registered.
8. AC-8: NDJSON framer covers split chunks, several messages per chunk, CRLF, empty lines, oversize line.
9. AC-9: JSON-RPC client covers out-of-order correlation, `request_timeout`, malformed lines and unknown ids, notification dispatch, rejection on exit.
10. AC-10: window option security values; CSP meta equals `buildContentSecurityPolicy()`.
11. AC-11: contract tests validate every example and a typed fixture per method and notification with ajv draft 2020-12 strict; set-equality assertions.
12. AC-12: dependency-cruiser rules pass including the Electron value-import rule; recorded deliberate-violation check.
13. AC-13: renderer client and store tests in jsdom cover absent bridge, typed calls, subscription, banner states.
14. AC-14: every new production file meets 85% / 75% with its own per-file entry; entries are thin wiring.
15. AC-15: banned time and randomness APIs only in the two adapters; ESLint passes with the determinism rule.
16. AC-16: no test needs a display, launches Electron, or spawns a real process.
17. AC-17: the four Tk modules unchanged, and the existing Python CI jobs pass.
18. AC-18: the PR body lists `electron` and `ajv` (and `ajv-formats` when added) with reasons.

### From user-story.md

1. US-1: banner shows `starting` then `ready` after a handshake, shown by lifecycle and banner tests.
2. US-2: repeated exits show `restarting` then `fatal` `restart_limit_reached`.
3. US-3: incompatible major produces `fatal` `protocol_version_mismatch` with no restart.
4. US-4: on quit the shell sends `system.shutdown` and ends a sidecar that does not exit within the kill timeout.
5. US-5: the renderer sees only `window.quickenHelper` with the six members and no Node or Electron object.
6. US-6: a method outside the allowlist returns -32601 without reaching the sidecar.
7. US-7: the typed client fails fast when the bridge is absent.
8. US-8: `task.progress` and `task.finished` through `onNotification`; status through `onStatus`.
9. US-9: a canceled dialog returns `null`.

---

## Acceptance Criteria Evaluation

| # | Criterion | Status | Evidence | Verification command(s) | Notes |
|---|-----------|--------|----------|--------------------------|-------|
| 1 | AC-1 lifecycle core scenarios | PASS | `sidecar-lifecycle.handshake.test.ts` and `.health.test.ts`; production code unchanged since the previous audit. | `phase-gate.P1.2026-12-03T10-13.md` (204 passed) | Already checked |
| 2 | AC-2 restart limit and counter | PASS | Restart tests and `planRestart`; unchanged. | gate run | Already checked |
| 3 | AC-3 graceful shutdown | PASS | `sidecar-lifecycle.shutdown.test.ts`; unchanged. | gate run | Already checked |
| 4 | AC-4 resolution error and status publication | PASS | `launch()` fatal on resolution error; `transition()` publishes every change; unchanged. | gate run | Already checked |
| 5 | AC-5 command resolution | PASS | `python-command.test.ts`; unchanged. | gate run | Already checked |
| 6 | AC-6 preload | PASS | `preload/index.test.ts`, `create-bridge.test.ts`; unchanged. | gate run | Already checked |
| 7 | AC-7 IPC rejection and channel set | PASS | `ipc-handlers.test.ts`; unchanged. | gate run | Already checked |
| 8 | AC-8 NDJSON framer | PASS | `ndjson-framer.test.ts`; 36/36 lines, 14/14 branches. | `coverage-summary.json` | Already checked |
| 9 | AC-9 JSON-RPC client | PASS | `json-rpc-client.test.ts`; 46/46 lines, 18/18 branches. | `coverage-summary.json` | Already checked |
| 10 | AC-10 window options and CSP | PASS | `window-options.test.ts`; the rebuilt `dist/renderer/index.html` still carries the CSP meta tag. | reviewer read | Already checked |
| 11 | AC-11 contract tests | PASS | `protocol-v1.contract.test.ts`; Ajv deviation recorded. | gate run | Already checked |
| 12 | AC-12 boundaries | PASS | `lint:arch` 0 violations in the remediation gate; `boundary-violation-check.2026-12-03T09-21.md`. | evidence read | Already checked |
| 13 | AC-13 renderer client, store, banner | PASS | jsdom renderer tests; unchanged. | gate run | Already checked |
| 14 | AC-14 per-file coverage and thin entries | PASS | 22 per-file entries all 100% / 100% in the gate; totals 617/617 lines, 299/299 branches. | `coverage-summary.json`; `phase-gate.P1.2026-12-03T10-13.md` | Already checked |
| 15 | AC-15 determinism | PASS | Banned APIs only in the two adapters; ESLint 0 findings in the gate; the new test uses none. | gate; code read | Already checked |
| 16 | AC-16 no display, Electron launch, or real process | PASS | The new test reads one committed file and runs no build or process; other tests unchanged. | code read | Already checked |
| 17 | AC-17 Tk modules unchanged and Python CI | UNVERIFIED | First part verified: `git diff --name-only 9168b6d..HEAD -- quicken_helper pyproject.toml poetry.lock` is empty; local Python toolchain clean, pytest 1465 passed. Second part awaits CI on the pull request. | `git diff --name-only`; `gh pr list --head feature/desktop-electron-shell-46 --state all` (none) | Orchestrator-owned; awaits PR creation and S9; not an implementation defect |
| 18 | AC-18 PR body dependencies | UNVERIFIED | Statements drafted in `pr-statements.2026-12-03T09-39.md` (`electron`, `ajv`, `@types/node`; `ajv-formats` not added). No PR body exists yet. | file read | Orchestrator-owned; awaits PR creation |
| 19 | US-1 starting then ready | PASS | Handshake and banner tests. The renderer that shows the banner now loads under `loadFile`: `dist/renderer/index.html` references `./assets/index-0dRcJvxs.js`. | gate run; reviewer read of the built file | Already checked; previous note on the running shell is resolved |
| 20 | US-2 restarting then fatal | PASS | Restart tests and banner rendering. | gate run | Already checked |
| 21 | US-3 protocol mismatch | PASS | Handshake tests for major `2` and -32001. | gate run | Already checked |
| 22 | US-4 quit sequence | PASS | Shutdown tests; `index.test.ts` quit sequence. | gate run | Already checked |
| 23 | US-5 single bridge object | PASS | As row 6. | gate run | Already checked |
| 24 | US-6 allowlist -32601 | PASS | As row 7. | gate run | Already checked |
| 25 | US-7 absent bridge fails fast | PASS | `quicken-helper-client.test.ts`. | gate run | Already checked |
| 26 | US-8 notifications and status | PASS | `create-bridge.test.ts`, `notification-forwarder.test.ts`, store tests. | gate run | Already checked |
| 27 | US-9 canceled dialog returns null | PASS | `dialog-adapter.test.ts`, `ipc-handlers.dialogs.test.ts`. | gate run | Already checked |

---

## Summary

**Overall Feature Readiness:** PASS

Every acceptance criterion within the executor's scope is met at the reviewed head (16 spec, 9 user story), and the previous blocking runtime finding is closed with a regression test (fail-before, pass-after) and built-output evidence. AC-17 and AC-18 await the pull request and S9; they are orchestrator-owned and are not implementation defects.

**Criteria summary:**
- **PASS:** 25 criteria (16 spec, 9 user story)
- **PARTIAL:** 0 criteria
- **UNVERIFIED:** 2 criteria (AC-17, AC-18; orchestrator-owned, awaiting PR and CI)
- **FAIL:** 0 criteria

**Top gaps preventing PASS:**

1. None within the implementation scope.
2. AC-17 and AC-18: open the pull request with the drafted dependency statements, then confirm the Python CI jobs at S9 (orchestrator-owned).

**Assessment of the disclosed handling:**

- Relative renderer base pinned by a text-matching contract test: appropriate under D10 and the ESM import constraint. Acceptable.
- Entry-test fake timers: recorded with reason and containment. Acceptable.
- Remediation gate coverage scope extended to `tests/desktop/`: measures the full coverage population; no threshold lowered. Acceptable.
- Cycle-0 deviations (Ajv strict sub-options, thresholds read from `CLAUDE.md`, lifecycle split, preload shape guards, ports `Clock` re-export): unchanged and acceptable.

**Recommended follow-up verification steps:**

1. At PR creation, include the three dependencies in the PR body; at S9, check off AC-17 and AC-18 after the CI green gate.

---

## Acceptance Criteria Check-off

Per the acceptance-criteria tracking rules:
- Criteria evaluated as **PASS** are checked off in the authoritative source files; all 25 were already checked at the committed head.
- AC-17 and AC-18 are UNVERIFIED pending the pull request and CI; they stay unchecked for the orchestrator S9 check-off under `### CI-Dependent Criteria`.
- No criterion was newly checked off by this review, and no source file was edited.

### AC Status Summary

- Source: `.dev/active/0046-desktop-electron-shell/spec.md`, `.dev/active/0046-desktop-electron-shell/user-story.md`
- Total AC items: 27 (18 spec, 9 user story)
- Checked off (delivered): 25 (16 spec, 9 user story)
- Remaining (unchecked): 2
- Items remaining: AC-17 (`quicken_helper/gui_viewers/merge_tab.py`, `convert_tab.py`, `app.py`, and `scaling.py` are unchanged on the branch, and the existing Python CI jobs pass); AC-18 (the pull request body lists `electron` and `ajv`, and `ajv-formats` when added, with the reason for each).

| Source File | Total AC | Checked (PASS) | Unchecked | Notes |
|-------------|----------|----------------|-----------|-------|
| `.dev/active/0046-desktop-electron-shell/spec.md` | 18 | 16 | 2 | Checkbox-backed. AC-17 and AC-18 orchestrator-owned, pending PR and S9. |
| `.dev/active/0046-desktop-electron-shell/user-story.md` | 9 | 9 | 0 | Checkbox-backed. |
