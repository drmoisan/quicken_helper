# Scope, Seam, and Size Check (remediation cycle 2, merged tree) [P2-T6]

Timestamp: 2026-12-06T01-58
Command: sh SCRATCH/issue-69-scope2.sh (git diff --name-only MERGE_HEAD; git diff --name-only HEAD; comm against the [P0-T1] INT_ONLY and FEAT_ONLY lists; git status --porcelain; duplicate test basenames; schema-file, METHOD_NAMES, and sidecar-module counts; wc -l with a last-byte check)
EXIT_CODE: 0
Output Summary:
- Working tree vs MERGE_HEAD: 270 paths; intersection with INT_ONLY: none.
- Working tree vs HEAD: 179 paths; intersection with FEAT_ONLY: `tests/sidecar/test_sidecar_dispatcher.py` only, which is in PHASE1_FILES (the [P1-T5] prose count). No QA fix changed any file.
- Paths that differ from both sides: the 13 F1 files, `tests/sidecar/test_sidecar_dispatcher.py` (HEAD side only, prose), `tests/sidecar/sidecar_harness.py` (PHASE1_FILES), and the six other both-sides auto-merged files of F1 (`.claude/agent-memory/atomic-executor/MEMORY.md`, `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md`, `jest.config.cjs`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/renderer/app.test.tsx`, `tests/sidecar/test_sidecar_context.py`), which carry the union of both sides as merged by git.
- Untracked: only FEATURE paths (this cycle's plan, inputs, and evidence).
- Count pins derived from the merged tree: schema files under `contracts/sidecar-protocol/v1/` 57 (pin 57); `METHOD_NAMES` 44 literal entries plus 7 from `REVIEW_METHOD_NAME_RECORD` = 51 (pin 51, `D3_METHODS` 38 literals + 6 categorize + 7 review = 51); renderer allowlist 46 = 51 minus the five `MAIN_ONLY_METHODS` (pin 46, `isAllowedMethod accepts every allowlisted method` passes); `quicken_helper/sidecar/*.py` 24 (pin 24); `MIGRATION_PROVIDERS` 5 entries and 4 downstream packages (`test_build_registry_registers_core_v1` and `test_migration_providers_is_explicit_tuple` pass).
- Duplicate test basenames under `tests/`: none.
- Logical line counts (every file ends with one line terminator, so wc -l equals the logical count): all at most 800. Advisory Warning (at or above 700, no split): `desktop/shared/protocol/v1-methods.ts` 745.

## Line counts

| File | Logical lines |
|---|---|
| .claude/agent-memory/atomic-planner/feedback_plan_design_traps.md | 22 |
| desktop/renderer/merge/useSidecarTask.ts | 271 |
| desktop/shared/protocol/v1-methods.ts | 745 (advisory Warning) |
| quicken_helper/sidecar/context.py | 612 |
| quicken_helper/sidecar/dispatcher.py | 297 |
| quicken_helper/storage/catalog.py | 83 |
| tests/desktop/shared/ipc/channels.test.ts | 79 |
| tests/desktop/shared/protocol/v1-methods.test.ts | 112 |
| tests/sidecar/test_sidecar_contract.py | 633 |
| tests/sidecar/test_sidecar_main.py | 391 |
| tests/storage/test_storage_catalog.py | 75 |
| tests/storage/test_storage_postgres_integration.py | 205 |
| tests/storage/test_storage_selection.py | 391 |
| .claude/agent-memory/atomic-executor/MEMORY.md | 27 |
| .claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md | 27 |
| jest.config.cjs | 236 |
| tests/desktop/contracts/protocol-v1.contract.test.ts | 665 |
| tests/desktop/renderer/app.test.tsx | 122 |
| tests/sidecar/sidecar_harness.py | 520 |
| tests/sidecar/test_sidecar_context.py | 435 |
| tests/sidecar/test_sidecar_dispatcher.py | 516 |
