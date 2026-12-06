# Preflight Fixes: remediation cycle 3 (#70)

Timestamp: 2026-12-06T02-36
Plan: .dev/active/0070-probe-view-grocery-baseline/remediation-plan.2026-12-06T02-25.md

## Validator

- `mcp__drm-copilot__validate_orchestration_artifacts` with `artifact_type: "plan"`: ok before and after the fixes.

## Fixes

1. Heading: Binding Decisions, File-size rule.
   - Defect class: trivial (stale anchor; the intent is unambiguous).
   - Finding: the rule names `desktop/shared/protocol/v1-categorize.ts` as a new module. The integration tip already holds this module with the declarations from `CategorizeTokenUsage` to `CategorizeRunFinishedResult`; the planner could not read the remote ref.
   - Change made: the sentence now states that the tip holds the module, that the merged tree takes the tip's module, and that `v1-methods.ts` keeps no second copy. The order of the rule and the second step (`v1-orders.ts`) are unchanged.

2. Task: [P1-T3], acceptance.
   - Defect class: trivial (validator-blind command form; the correction keeps the meaning of the assertion).
   - Finding: `node --check jest.config.cjs` is refused by the test-execution hook as a hidden suite launch, so the condition could not be observed.
   - Change made: the syntax evidence for `jest.config.cjs` is now Prettier and ESLint with zero findings and the Jest launcher run of P1-T7, which loads the file.

3. Task: [P1-T7], allowlist length derivation.
   - Defect class: trivial (stale literal in a derivation; the Binding Decision "count pins are derived" states the intent).
   - Finding: the derivation subtracted 3. The integration tip defines `MAIN_ONLY_METHODS` in `desktop/shared/ipc/channels.ts` with five entries (three `system.` methods, `orders.sync.submit`, `orders.sync.login_secret`), and its tests pin the allowlist as the method count minus 5.
   - Change made: the subtrahend is the number of entries of `MAIN_ONLY_METHODS` in the merged `channels.ts`, and the same number applies to the allowlist length assertion of `renderer allowlist equals method map keys minus system methods`.

4. Task: [P1-T7], pin list and test selection.
   - Defect class: trivial (incomplete enumeration under the Binding Decision that P1-T7 checks every pin, conflicted or not).
   - Finding: `tests/grocery/test_grocery_migrations.py` pins the position of the grocery provider in `MIGRATION_PROVIDERS` (a slice bound and an index), and `tests/desktop/renderer/app.test.tsx` pins `statusListeners.size`. Neither was in the derivation list, and the grocery test file was outside the selection of P1-T7.
   - Change made: both derivations are listed, and `tests/grocery/test_grocery_migrations.py` is in the P1-T7 selection. No task was added, removed, or reordered.

## Tree observations (no change required)

- The fetched integration tip is the commit the inputs file names; the merge base equals the base the inputs file names.
- Every test name the plan cites was found in the file the plan names. The pins 6, 5, and 8 context of `tests/sidecar/test_sidecar_contract.py` and the pin of 6 in `protocol-v1.contract.test.ts` are present.
- The review templates are present under `SCRATCH/templates/`.
- `desktop/shared/protocol/v1-methods.ts` holds 795 lines on this branch and 745 on the tip.
- Method schema files: 45 at the merge base, 51 on each parent.

## Design check

The one finding of the inputs file has an implementing task and a failing test or check for each of its rules: the merge with both sides kept in the 12 conflicted files and the auto-merged files (P1-T1 to P1-T8; the registration-table and contract tests named in those tasks and the derived pins of P1-T7), the ordering rules (P1-T2 to P1-T5; the sorted-list and explicit-tuple tests), the file-size limit of `v1-methods.ts` (P1-T3, P2-T5; the file-size check and `typecheck`), the sync check (P1-T9), the full final QA with coverage against the `Phase 0 baseline` (P2-T1 to P2-T4), the acceptance-criteria recheck (P2-T6), the local final-QC evidence bound to the merged code head (P2-T7), the rewritten self-review (P2-T8), and the stop rule for a user-visible scope conflict (Binding Decisions). No substantive defect was found.
