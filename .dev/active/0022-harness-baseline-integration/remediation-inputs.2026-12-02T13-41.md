# Remediation Inputs: harness-baseline-integration (#22)

Review-Verdict: AWAITING_CI
Remediation-Path: full

- Base: `main` (merge base `6185eaef8089655a6176225b5fadd6885dd9f9c4`)
- Reviewed head: `a25b5307f871121660917c273fede2383ec1a688`
- Review artifacts:
  - `.dev/active/0022-harness-baseline-integration/policy-audit.2026-12-02T13-41.md`
  - `.dev/active/0022-harness-baseline-integration/code-review.2026-12-02T13-41.md`
  - `.dev/active/0022-harness-baseline-integration/feature-audit.2026-12-02T13-41.md`

No finding is autonomous, so no remediation plan target is created. The verdict routes to the wait path.

## Blocking Findings

### Finding 1: modified-workflow-needs-green-run

- Severity: Blocker
- Files: `.github/workflows/ci.yml` (lines 1-131), `.github/workflows/devcontainer-ci.yml` (lines 3-6)
- Description: the branch modifies workflow files, and no successful run of workflow `CI` against the reviewed head, or a qualifying predecessor head, is evidenced. The PR-context summary reports CI status for the head as not available.
- Resolution: wait for workflow `CI` on the pull-request head. The S9 CI green gate confirms `ci_gate.conclusion == "success"` with `ci_gate.head_sha` equal to the final PR head, with `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` in bucket `pass` and the step `Enforce Python coverage thresholds` successful (AC-08, AC-09).
Remediability: awaiting_ci
Remediability-Evidence: The awaited workflow is `CI` (`.github/workflows/ci.yml`) on the pull-request head into `main`; the run is started by the pull request opened in parallel, and no branch change can substitute for its result.
Finding-Scope: contained

## Non-Blocking Notes (not remediation items)

- Record the `validate_push_down_integration` verdict for the final head in `evidence/qa-gates/` before AC-25 is checked off.
- Coverage thresholds are duplicated in `CLAUDE.md` lines 11-12 and `.github/workflows/ci.yml` lines 74-75; update both together when the interim figures are raised.
