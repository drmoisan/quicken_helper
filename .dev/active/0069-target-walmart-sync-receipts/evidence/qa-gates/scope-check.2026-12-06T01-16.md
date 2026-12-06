# Scope, Seam, and Size Check (remediation cycle 1, merged tree) [P2-T6]

Timestamp: 2026-12-06T01-16
Command: sh SCRATCH/issue-69-scope.sh (git diff --name-only MERGE_HEAD; git diff --name-only HEAD; comm against the INT_ONLY and FEAT_ONLY lists of the merge inventory; git status --porcelain; git ls-files test basenames; METHOD_NAMES entry count; wc -l per file); Glob of contracts/sidecar-protocol/v1/**/*.schema.json and quicken_helper/sidecar/*.py
EXIT_CODE: 0
Output Summary:
- Working tree vs MERGE_HEAD: 242 paths; intersection with INT_ONLY (93 paths): empty. Every integration-only file equals the integration side byte for byte.
- Working tree vs HEAD: 109 paths; intersection with FEAT_ONLY (228 paths): `tests/sidecar/test_sidecar_dispatcher.py` only. This is the planned [P1-T4] edit (one docstring line of `test_handshake_lists_sorted_d3_methods`, 43 to 44 sorted names; no assertion change). It is recorded as a deviation below. Every other #69-only file equals the feature side byte for byte.
- Untracked paths: only files under the feature folder (`remediation-inputs`, `remediation-plan`, and this cycle's evidence).
- Count pins derived from the merged tree: schema files under contracts/sidecar-protocol/v1/ = 49 (pin 49); METHOD_NAMES entries in desktop/shared/protocol/v1-methods.ts = 44 (pin 44); quicken_helper/sidecar/*.py = 22 (pin 22); renderer allowlist = 39, asserted by `isAllowedMethod accepts every allowlisted method`, which passed in [P2-T4] (pin 39). All equal.
- Duplicate test basenames: `git ls-files` listed `test_sidecar_contract.py` and `test_sidecar_main.py` more than once because both were still unmerged in the index (stages 1, 2, 3 of one path, tests/sidecar/). On disk and in HEAD and MERGE_HEAD each exists once. No real duplicate; re-confirmed after staging in [P2-T7].
- File size (logical lines): no file above 800. Advisory Warning (at or above 700, no split): desktop/shared/protocol/v1-methods.ts 739.

## Deviation

- `tests/sidecar/test_sidecar_dispatcher.py` is in FEAT_ONLY and is changed against HEAD. [P1-T4] of the same plan directs this one-line docstring edit, so the [P2-T6] condition "no path of FEAT_ONLY appears in the HEAD diff" and [P1-T4] cannot both hold. The edit is prose only and was kept as planned. Non-blocking; recorded for the orchestrator.

## Logical line counts

| File | Lines |
|---|---|
| .claude/agent-memory/atomic-planner/feedback_plan_design_traps.md | 21 |
| desktop/renderer/merge/useSidecarTask.ts | 270 |
| desktop/renderer/orders/sources.ts | 100 |
| quicken_helper/orders/adapters/__init__.py | 8 |
| quicken_helper/sidecar/context.py | 599 |
| quicken_helper/sidecar/dispatcher.py | 294 |
| tests/desktop/renderer/orders/OrdersView.test.tsx | 332 |
| tests/desktop/renderer/orders/sources.test.ts | 93 |
| tests/desktop/shared/ipc/channels.test.ts | 79 |
| tests/desktop/shared/protocol/v1-methods.test.ts | 112 |
| tests/sidecar/test_sidecar_contract.py | 627 |
| tests/sidecar/test_sidecar_main.py | 391 |
| desktop/shared/protocol/v1-methods.ts | 739 (advisory Warning) |
| tests/desktop/contracts/protocol-v1.contract.test.ts | 663 |
| tests/sidecar/sidecar_harness.py | 518 |
