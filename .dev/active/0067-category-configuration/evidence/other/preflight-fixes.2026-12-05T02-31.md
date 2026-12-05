# Preflight Fixes: remediation cycle 1 (#67)

Timestamp: 2026-12-05T02-31
Plan: .dev/active/0067-category-configuration/remediation-plan.2026-12-05T00-49.md

All fixes are in task text and preamble only; no task was added, removed, or reordered.

## Fix 1: `## Execution Terms` - stale diff anchor

- Defect: the plan asserts "unchanged in this cycle" against `BASE` (the merge base with the integration branch), but the feature already changed `tests/sidecar/sidecar_harness.py` (M), `quicken_helper/sidecar/context.py` (M), `quicken_helper/sidecar/payloads_categories.py` (A), `jest.config.cjs` (M), and 49 AC checkbox lines of `spec.md` since `BASE`. Each such acceptance condition was unsatisfiable before any edit.
- Change: defined `CYCLE_BASE` (the `git rev-parse HEAD` value recorded by [P0-T1] before its first write) and the pre-cycle `git status --porcelain` paths; "unchanged in this cycle" assertions compare against `CYCLE_BASE` plus porcelain minus the pre-cycle paths. The asserted meaning (this cycle does not change the path) is unchanged.

## Fix 2: [P0-T1] - record `CYCLE_BASE`

- Change: [P0-T1] first records `CYCLE_BASE` and the pre-cycle porcelain paths in `FEATURE/evidence/remediation-baseline/cycle-base.<timestamp>.md`; its acceptance names that artifact.

## Fix 3: [P1-T2] acceptance - `sidecar_harness.py` anchor

- Change: "no diff against `BASE`" replaced with "no diff against `CYCLE_BASE` and not listed by `git status --porcelain`".

## Fix 4: [P2-T3] acceptance - spec checkbox diff anchor

- Change: `git diff BASE -- FEATURE/spec.md` replaced with `git diff CYCLE_BASE -- FEATURE/spec.md`; the diff against `BASE` already holds 49 checked-off AC lines.

## Fix 5: [P3-T6] - scope check anchor

- Change: `git diff --name-status BASE` replaced with `git diff --name-status CYCLE_BASE`, porcelain minus the pre-cycle paths; acceptance "since the previous scope check" replaced with "since `CYCLE_BASE`", so the never-edited paths that the feature changed before this cycle do not fail the check.

## Fix 6: [P3-T8] and Pre-Mortem `Review checklists` - checklist source

- Change: the self-review walks the three templates `policy-audit.yyyy-MM-ddTHH-mm.md`, `code-review.yyyy-MM-ddTHH-mm.md`, and `feature-audit.yyyy-MM-ddTHH-mm.md` read in place from `.dev/templates/policy_audit/` of the local `drm-copilot` harness repository checkout (read-only, not copied); the `Checklist source:` line names that source without a host path, per the privacy rule.
