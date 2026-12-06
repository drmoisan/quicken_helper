---
name: desktop-epic-review-checks
description: GUI-modernization epic (#44) desktop children - runtime checks unit tests miss (Vite base under Electron loadFile), where TS coverage lives, and AC-17/18 orchestrator-owned handling
metadata:
  type: project
---

The issue #46 review (2026-12-03, head 011ae8e) found that `vite.config.ts` has no `base`, so `dist/renderer/index.html` loads `/assets/...`; `desktop/main/index.ts` uses `loadFile`, so under `file://` the renderer script does not load. Every gate passed because D10 forbids launching Electron. Raised as a blocking autonomous finding, Remediation-Path full (vite.config.ts was outside the branch diff).

Re-audit at aff7616 (2026-12-03T10-20) passed: `base: "./"` plus a text-matching contract test (`tests/desktop/contracts/renderer-build-base.contract.test.ts`). Remediation gates run Jest over all of `tests/desktop/` because one-file coverage runs fail the per-file thresholds; that is the whole Jest population, so its `coverage-summary.json` is usable as a full figure.

The issue #50 review (2026-12-03T12-44, head dad1709, pre-PR) returned AWAITING_CI: the only blocking item was `modified-workflow-needs-green-run` (new job `Desktop packaging smoke`). Seven AC per source were pending-CI/pending-PR. The workflow default shell is `bash` (`defaults.run.shell`), so bash syntax in a step with no `shell:` on `windows-latest` is valid. After #50, `desktop/main/python-command.ts` `resolveSidecarCommand` has no production caller (follow-up). Re-review at 7f3ff41 (2026-12-03T12-54) returned PASS: the orchestrator ran `gh workflow run CI --ref <branch>` (workflow_dispatch, run 47109545499) on parent head 375d0dd; the reviewer accepted it as a qualifying predecessor head after confirming that `375d0dd..HEAD` changes only an evidence `.md` file. CI-dependent AC were evaluated PASS but left unchecked for the orchestrator's S9 check-off.
Issue #49 (merge views, head 9f20316, PR #55, 2026-12-03) passed with no blocking finding. Open non-blocking item worth re-checking on #50: `desktop/renderer/merge/useSidecarTask.ts` never resolves an in-flight task after a sidecar restart, and a -32005 cancel reply leaves the view disabled (follow-up FU-2 understates this).

Fan-in merge re-audits (issue #49 cycle 1, head 7a1b04a, 2026-12-03T11-50): siblings collide in `desktop/renderer/app.tsx` and the `jest.config.cjs` per-file lists. Verify against the NEW merge base that only the item's lines are added (sibling lines appear as context), scan for conflict markers, and check that root listener-count assertions were adjusted test-only (Convert adapter adds its own `onStatus` listener). PR context artifacts predate the merge; use `git diff <new-base>..HEAD`.

**Why:** desktop children are reviewed only through unit tests and evidence; built-output checks (`dist/renderer/index.html`, `dist/desktop/preload.cjs` requires) are the only runtime signal available.
**How to apply:** on later desktop children (#48, #49, #50), read the built `dist/` files if present and confirm relative asset paths and that the preload bundle requires only `electron`. TypeScript coverage is `artifacts/typescript/coverage/coverage-summary.json` (the local `lcov.info` may be a stale selection run). Epic children target `epic/gui-modernization-integration`; the orchestrator may delegate review before the PR exists, so CI-dependent criteria are UNVERIFIED and orchestrator-owned, not findings. Related: [[review-validator-format]].
