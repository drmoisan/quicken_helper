# Fast-Mode Revision

Timestamp: 2026-12-03T18-05
Plan: .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md
Source: epic manifest `.dev/epics/all-in-one-helper/epic.md` (`fast_mode: true`, `child_ci: integration_only`), relayed by the epic planner.
Classification: in-place rewording only; no task added, removed, or reordered, so no planner return was used.

## Changes

1. spec.md `## Constraints`: the PostgreSQL-variant statement and the `Privacy scan` CI statement are marked (pending integration CI); one bullet added stating that this child opens no pull request, has no per-child CI run, and that no acceptance criterion depends on CI.
2. spec.md `## Risks` (Frozen sidecar build): marked (pending integration CI).
3. plan `Inputs`: tier evidence reference changed to `evidence/baseline/test-cadence-tier.2026-12-03T18-04.md`, written by a resolve run with `-ChildCi integration_only -FastMode`.
4. plan `## Execution Terms`: the `Runtime tiers:` line names the fast-mode resolve inputs (result unchanged: pytest=CURRENT jest=CURRENT, reason TIER_CONFIG_MISSING); one bullet added stating that the plan has no pull-request or per-child CI task.
5. plan [P2-T2] task text: the PostgreSQL integration variant is marked pending integration CI.
6. plan `## Pre-Mortem` (CI-only behavior) and `## Test Plan` (Integration): CI-dependent items marked (pending integration CI).

## Acceptance-Criteria Review

The 41 criteria of spec.md `## Acceptance Criteria` and the 15 criteria of user-story.md were read; none depends on a CI result (coverage, privacy scan, dependency-cruiser, and contract tests are verified locally), so no criterion text was changed.

## Tier Statement Consistency

The plan's tier statement (`**Runtime tier rule:**`, pytest and jest at CURRENT) matches its `Runtime tiers:` line.
