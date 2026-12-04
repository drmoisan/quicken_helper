# Preflight Fixes

Timestamp: 2026-12-04T01-24
Plan: .dev/active/0064-order-model-matcher/plan.2026-12-03T12-07.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan), run after the fixes. The repository has no `scripts/dev_tools/validate_orchestration_artifacts.py`, so the MCP validator is the available route.

## Fixes

1. [P5-T3] | stale heading anchor | `docs/README.md` has the heading `## Repository Layout (high level)`, not `## Repository Layout`. The task text now names the exact heading. No assertion changed.
2. `### Helpers and Selections` (`issue-64-pytest-coverage.py --files`, inherited by `issue-64-jest-coverage.cjs`) | validator-blind (division by zero) | The two new `__init__.py` files and the docstring-only edit of `quicken_helper/sidecar/__init__.py` can report zero branches, so a percent computed from counts divides by zero. The helper description now states that a measure with zero statements or zero branches reports 100% for that measure. The 85% and 75% thresholds are unchanged.
3. [P5-T2] | validator-blind (unchanged test coupling) | `OrdersView` is mounted by `App` inside `MergeApiProvider`; the unchanged tests `app.status-banner.test.tsx` (`getByRole("status")`) and `app.test.tsx` (`getByRole("tab", ...)`) fail with multiple matches if the view renders either role. The task text now states that `OrdersView` renders no element with role `status` or `tab`. No assertion changed; the dispositions of both test files stay unchanged.
