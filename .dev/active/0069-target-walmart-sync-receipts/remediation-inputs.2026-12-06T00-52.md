# Remediation Inputs — Issue 69 (merge conflict with the integration branch)

Timestamp: 2026-12-06T00-52
Feature folder: .dev/active/0069-target-walmart-sync-receipts
Branch: feature/target-walmart-sync-receipts-69-r4
Source: fast-mode merge conflict at S9 (synthetic finding; no feature-review produced it)
Review-Verdict: REMEDIATION_REQUIRED
Remediation-Mode: proportionate

## Context

- Reviewed head: 95578159b7eeb88cec78abc316e36c980af3f628 (review PASS; local QC gate recorded by the previous run).
- Integration branch: epic/all-in-one-helper-integration, tip 03a3d8f185e430ecda62ae00d2297733219efd87, which now carries the same-wave sibling #65 (Amazon export adapter).
- `git merge --no-commit --no-ff` of the integration tip into the feature branch stopped with 12 conflicted files. The merge is in progress in the item worktree with the conflict markers in place; the non-conflicted paths are auto-merged and staged.
- `config/orchestration-regeneration.json` is absent, so the regenerate path does not apply. The additive index tool is not available in this session.

## Findings

### F1 — Feature head does not merge into the integration tip

Severity: Blocking
Remediability: autonomous
Finding-Scope: design

Conflicted files (from `git diff --name-only --diff-filter=U`):

1. `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md`
2. `desktop/renderer/merge/useSidecarTask.ts`
3. `desktop/renderer/orders/sources.ts`
4. `quicken_helper/orders/adapters/__init__.py` (add/add)
5. `quicken_helper/sidecar/context.py`
6. `quicken_helper/sidecar/dispatcher.py`
7. `tests/desktop/renderer/orders/OrdersView.test.tsx`
8. `tests/desktop/renderer/orders/sources.test.ts`
9. `tests/desktop/shared/ipc/channels.test.ts`
10. `tests/desktop/shared/protocol/v1-methods.test.ts`
11. `tests/sidecar/test_sidecar_contract.py`
12. `tests/sidecar/test_sidecar_main.py`

Files that auto-merged with changes on both sides and need verification after the resolution: `desktop/shared/protocol/v1-methods.ts` (file-size advisory tier; 734 lines before the merge), `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/sidecar/sidecar_harness.py`.

Required resolution:

- Keep the behavior of both features. The #65 Amazon and the #69 Target and Walmart registrations, handlers, order sources, adapter exports, and tests all remain.
- The #65 code is merged on the integration branch and is not changed beyond what the union requires.
- For the agent-memory file, keep both sides.
- No spec acceptance criterion and no public interface of either feature changes.
- No file may exceed 800 logical lines after the resolution; a file at or above 700 lines is reported.
- After the resolution, the full final QA loop (Python and TypeScript, coverage mode, compared with the Phase 0 baseline) runs on the merged tree, and its artifacts are written under `evidence/qa-gates/`.
- The merge is committed by the orchestrator after execution; the executor stages the resolved paths and does not commit.

## Constraints

- Commit messages carry no `Claude-Session:` line and no session URL (owner directive OD-29).
- Owner directive OD-25 (report and skip unreconciled orders; no stored review flag) stays in force.
- No personal or financial data; synthetic examples only.
