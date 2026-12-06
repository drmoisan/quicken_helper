# Remediation Inputs for #68 (integration sync merge conflict)

Timestamp: 2026-12-06T00-50
Issue: 68
Branch: feature/split-builder-review-screen-68-r2
Head before cycle: 6124d28a9b95be1501637f22c10b11016854ec96
Integration tip: 03a3d8f185e430ecda62ae00d2297733219efd87 (epic/all-in-one-helper-integration, now holding #65)
Remediation-Mode: light

## Blocking Findings

### F-1: Branch does not merge cleanly with the integration tip

- Severity: Blocking (synthetic merge-conflict finding)
- Detail: the integration branch moved from 31e0ea0 to 03a3d8f when #65 (Amazon export adapter) merged. `git merge-tree` of HEAD and the tip reports content conflicts in eight files, all additive registrations where both sides appended entries: `quicken_helper/sidecar/context.py`, `quicken_helper/sidecar/dispatcher.py`, `desktop/renderer/merge/useSidecarTask.ts`, `tests/desktop/shared/ipc/channels.test.ts`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/sidecar/test_sidecar_contract.py`, `tests/sidecar/test_sidecar_main.py`, and `.claude/agent-memory/atomic-planner/feedback_plan_design_traps.md`. The regenerate path does not apply (no `config/orchestration-regeneration.json`).
- Remediability: autonomous
- Remediability-Evidence: the conflicts are additive registrations from two independent features; keeping both sides resolves them inside the repository with no external decision.
- Finding-Scope: contained

## Light Fix Tasks

- [ ] [L-T1] Merge the integration tip into the branch with `git merge --no-ff origin/epic/all-in-one-helper-integration` (fetch first). Resolve every conflict by keeping both sides: each feature's registrations, imports, context fields, dispatcher entries, channel and method lists, and test expectations stay present, with no duplicated entry and ordering consistent with the surrounding file. For the agent-memory file keep both notes. Commit the merge with `git commit -F <file>`.
- [ ] [L-T2] Sync check on the merged tree: Python static (Black check, Ruff, Pyright), TypeScript static (`npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run lint:arch`, `npm run build:renderer`), and confirm no production or test file exceeds 800 lines (`desktop/shared/protocol/v1-methods.ts` is expected near 762).
- [ ] [L-T3] Final QA confirmation pass on the merged head: the full pytest gate with coverage and the full Jest gate with coverage through the test-execution launcher, and the privacy scan in tree mode. Write new evidence files under `evidence/qa-gates/` (final-qc-python-static, final-qc-pytest, final-qc-typescript-static, final-qc-jest, privacy-scan, coverage-comparison) with `Head: <merge commit>`, Pass type: confirmation, and a comparison with the Phase 0 baselines; every file changed by #68 and every file touched by the conflict resolution meets 85% line and 75% branch.

## Exit Condition

The branch contains the integration tip, every gate passes in one clean pass, and a re-audit at the merged head reports no blocking finding.
