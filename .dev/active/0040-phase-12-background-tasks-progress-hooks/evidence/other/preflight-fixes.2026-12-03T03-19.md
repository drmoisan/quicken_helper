# Preflight Fixes — Issue #40, Round Two

Timestamp: 2026-12-03T03-19
Plan: .dev/active/0040-phase-12-background-tasks-progress-hooks/plan.2026-12-02T21-52.md
Command: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) after the fixes
EXIT_CODE: 0
Output Summary: the three round-one defects are resolved and the seven round-one fixes are present; two trivial wording fixes were made in [P5-T2]; no task added, removed, or reordered; the installed MCP validator reports the plan valid. Round-one record: `evidence/other/preflight-fixes.2026-12-03T03-16.md`.

## Fixes

1. [P5-T2] `test_auto_match_pre_cancelled_token_raises_after_start`, fixture clarification: the session holds `m` ≥ 1 bank transactions. With an empty session the hook shape runs no cancellation check, so no `OperationCancelledError` is raised and the test could not pass as stated. The asserted behavior is unchanged.
2. [P5-T2] `test_auto_match_reports_each_bank_transaction`, wording clarification: the transaction without a candidate and the transaction below the threshold belong to the `m` = 3 case; the `m` = 0 case has no transactions. The asserted behavior is unchanged.
