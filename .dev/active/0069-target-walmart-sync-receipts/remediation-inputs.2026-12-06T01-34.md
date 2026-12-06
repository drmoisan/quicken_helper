# Remediation Inputs — Issue 69 (second merge conflict with the integration branch)

Timestamp: 2026-12-06T01-34
Feature folder: .dev/active/0069-target-walmart-sync-receipts
Branch: feature/target-walmart-sync-receipts-69-r4
Source: fast-mode merge conflict at S9 (synthetic finding; no feature-review produced it)
Review-Verdict: REMEDIATION_REQUIRED
Remediation-Mode: proportionate

## Context

- Cycle 1 merged the integration tip 03a3d8f185e430ecda62ae00d2297733219efd87 (sibling #65) into the feature branch as 01b2fba4d4b0ad605cbc5c9c57a71c9c7cc73ca1; the re-audit at that head passed (policy-audit, code-review, feature-audit stamped 2026-12-06T01-35).
- During cycle 1 the integration branch epic/all-in-one-helper-integration moved to 337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c, which adds the same-wave sibling #68 (split builder review screen).
- `git merge --no-commit --no-ff` of 337f4eb into the feature branch (HEAD e2e2af9) stopped with 13 conflicted files. The merge is in progress in the item worktree with the conflict markers in place; the non-conflicted paths are auto-merged and staged.
- `config/orchestration-regeneration.json` is absent, so the regenerate path does not apply. The additive index tool is not available in this session.

## Findings

### F1 — Feature head does not merge into the moved integration tip

Severity: Blocking
Remediability: autonomous

Conflicted files (from `git diff --name-only --diff-filter=U`):

1. `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md`
2. `desktop/renderer/merge/useSidecarTask.ts`
3. `desktop/shared/protocol/v1-methods.ts`
4. `quicken_helper/sidecar/context.py`
5. `quicken_helper/sidecar/dispatcher.py`
6. `quicken_helper/storage/catalog.py`
7. `tests/desktop/shared/ipc/channels.test.ts`
8. `tests/desktop/shared/protocol/v1-methods.test.ts`
9. `tests/sidecar/test_sidecar_contract.py`
10. `tests/sidecar/test_sidecar_main.py`
11. `tests/storage/test_storage_catalog.py`
12. `tests/storage/test_storage_postgres_integration.py`
13. `tests/storage/test_storage_selection.py`

Files that auto-merged with changes on both sides and need verification after the resolution: `.claude/agent-memory/atomic-executor/MEMORY.md`, `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md`, `jest.config.cjs`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/sidecar/sidecar_harness.py`, `tests/sidecar/test_sidecar_context.py`.

Required resolution:

- Keep the behavior of all merged features. The #65 Amazon, the #68 split builder, and the #69 Target, Walmart, and receipt registrations, handlers, services, storage catalog entries and migrations, protocol methods, and tests all remain.
- The #65 and #68 code is merged on the integration branch and is not changed beyond what the union requires.
- For the storage catalog, both features' packages and migrations remain registered; the order of entries follows the integration branch first, then this child's additions, unless a test or a migration dependency requires another order.
- For the agent-memory file, keep both sides.
- No spec acceptance criterion and no public interface of any feature changes.
- No file may exceed 800 logical lines after the resolution. `desktop/shared/protocol/v1-methods.ts` was at 739 lines before this merge; if the union exceeds 800 lines, move a cohesive group of type declarations into a sibling module under `desktop/shared/protocol/` (as `v1-categorize.ts` was split earlier) and keep the public re-exports unchanged. A file at or above 700 lines is reported.
- Count pins in tests and docstrings (schema files, method names, renderer allowlist, sidecar modules, storage catalog entries) are updated to the merged tree.
- After the resolution, the full final QA loop (Python and TypeScript, coverage mode, compared with the Phase 0 baseline) runs on the merged tree, and its artifacts are written under `evidence/qa-gates/`.
- The merge is committed by the orchestrator after execution; the executor stages the resolved paths and does not commit.

## Constraints

- Commit messages carry no `Claude-Session:` line and no session URL (owner directive OD-29).
- Owner directive OD-25 (report and skip unreconciled orders; no stored review flag) stays in force.
- No personal or financial data; synthetic examples only.
