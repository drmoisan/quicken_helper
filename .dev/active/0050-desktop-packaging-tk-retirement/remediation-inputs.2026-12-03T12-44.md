# Remediation Inputs: desktop-packaging-tk-retirement (#50)

Review-Verdict: AWAITING_CI
Remediation-Path: full

- Base: `origin/epic/gui-modernization-integration` (merge base `2afadf2ba22c49ede8871a1185ca5ade17ba4515`)
- Reviewed head: `dad1709142f088e867a38de1f99d05926e4bcf16`
- Review artifacts:
  - `.dev/active/0050-desktop-packaging-tk-retirement/policy-audit.2026-12-03T12-44.md`
  - `.dev/active/0050-desktop-packaging-tk-retirement/code-review.2026-12-03T12-44.md`
  - `.dev/active/0050-desktop-packaging-tk-retirement/feature-audit.2026-12-03T12-44.md`

No finding is autonomous, so no remediation plan target is created. The verdict routes to the wait path.

## Blocking Findings

### Finding 1: modified-workflow-needs-green-run

- Severity: Blocker
- Files: `.github/workflows/ci.yml` (job `desktop-package-smoke`; `needs` of `full-run-marker` and `ci-required-gate`; the `quality-checks` comment)
- Description: the branch modifies the workflow, and no run of workflow `CI` against the reviewed head or a qualifying predecessor head exists. `gh run list --branch feature/desktop-packaging-tk-retirement-50` returns no run, no pull request exists, and the PR-context summary reports CI status for the head as not available. The local build, handshake, actionlint, and pin checks passed (`evidence/other/task-check.P2-T3.2026-12-03T12-27.md`, `task-check.P2-T4.2026-12-03T12-29.md`) but do not substitute for the workflow run.
- Resolution: open the pull request into `epic/gui-modernization-integration` and wait for workflow `CI`. The S9 CI green gate confirms `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head, with `Desktop packaging smoke`, `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `desktop / TypeScript toolchain`, `CI full run`, and `CI Required Gate` passing. The same run verifies AC-3, AC-12, AC-15, AC-17, and AC-18; the pull request body verifies AC-11 and AC-19.
Remediability: awaiting_ci
Remediability-Evidence: The awaited workflow is `CI` (`.github/workflows/ci.yml`), including the new job `Desktop packaging smoke`, on the pull-request head into `epic/gui-modernization-integration`; the run starts only when the pull request is opened, and no branch change can substitute for its result.
Finding-Scope: contained

## Non-Blocking Notes (not remediation items)

- `desktop/main/python-command.ts` still exports an unused `resolveSidecarCommand` with the same name as the new resolver; remove it and its tests in a follow-up (Medium).
- `npm audit` reports one added high finding (`tar` 7.5.24, build-time transitive via `electron-builder`); state it in the pull request body (Medium).
- `tkinter` was removed from the sidecar import guard in `tests/sidecar/test_sidecar_main.py` to satisfy the AC-7 search (Low).
- Use the text of `evidence/other/pr-statements.2026-12-03T12-37.md` for the pull request body (dependencies with reasons, Probe intended difference, DPK-8 edits, deviations).
