# 2026-12-06-amazon-export-adapter - Remediation Plan (cycle 1)

- **Issue:** #65
- **Parent (optional):** epic #62 all-in-one-helper, child 4 (integration branch `epic/all-in-one-helper-integration`)
- **Owner:** repository owner
- **Last Updated:** 2026-12-06T00-15
- **Status:** Draft
- **Version:** 1.0
- **Work Mode:** full-feature
- **Remediation-Mode:** proportionate
- **Runtime tiers:** pytest=CURRENT jest=CURRENT

## Required References

- Policies: `CLAUDE.md`, `.claude/rules/general-code-change.md`, `.claude/rules/general-unit-test.md`, `.claude/rules/typescript.md`, `.claude/rules/typescript-suppressions.md`, `.claude/rules/tonality.md`.
- Inputs: `remediation-inputs.2026-12-06T00-15.md` (Finding 1, `unit-price-and-item-tax-not-shown`), `feature-audit.2026-12-05T15-03.md` (U2 PARTIAL), `user-story.md` criterion U2, parent plan `plan.2026-12-03T12-08.md`. `<FEATURE>` is `.dev/active/0065-amazon-export-adapter`; evidence is `<FEATURE>/evidence/<kind>/<name>.<timestamp>.md` and a consumer reads the lexicographically greatest match. `SCRATCH` resolves to `<session scratchpad>/issue-65/`.
- Tool routes and launchers come from the `execution-environment` skill and are not restated.
- Owner directive OD-26 (scope narrowing, recorded by the coordinator): the parent plan's rule against editing #64 files is lifted for `desktop/renderer/orders/OrdersView.tsx` and `tests/desktop/renderer/orders/OrdersView.test.tsx` only, limited to an additive display of each item's unit price and item tax. OD-24 stays in force. No other #64 file is edited, including `ordersViewFixtures.ts`, `ordersFormat.ts`, and `v1-methods.ts`.
- Design: `OrdersOrderItem` types `unit_price` and `item_tax` as `string | null`, and the existing `amountText` helper maps null to the text `Not stated`, so no new null handling or branch is needed. The `OrderDetail` item `li` keeps its existing text node (description, quantity, line total) unchanged and gains one child `span` holding the added text, so exact-text queries on the `li` still match.
- Existing tests that assert the item line, searched by `Synthetic widget`, `name: "Items"`, and `aria-label="Items"` across `tests/desktop`: `tests/desktop/renderer/orders/OrdersView.test.tsx` test `shows the detail pane from orders.get for the selected row` asserts the substring `Synthetic widget: 1 for 40.00` on the Items list and stays unchanged and passing (the substring is still present). `tests/desktop/renderer/orders/OrdersView.pairing.test.tsx` does not query the item list (unchanged). `tests/desktop/contracts/protocol-v1.contract.test.ts` and `tests/desktop/contracts/categorize-fixtures.ts` hold the same description only as protocol payloads and render nothing (unchanged).

## Implementation Plan (Atomic Tasks)

### Phase 0 — Baselines
- [x] [P0-T1] Capture TypeScript static baselines (`format:check`, `lint`, `typecheck`, `lint:arch`) of the current tree in `<FEATURE>/evidence/remediation-baseline/ts-static.<timestamp>.md`, and cite the orchestration's `Phase 0 baseline` Jest artifact (the greatest `<FEATURE>/evidence/baseline/jest-baseline.*.md`) in the same file without re-running the Jest suite.
  - Acceptance: the artifact holds `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:` per step with finding counts, and names the cited Jest baseline file with its per-file percent for `desktop/renderer/orders/OrdersView.tsx`.

### Phase 1 — Show unit price and item tax in the Orders view
- [x] [P1-T1] Edit `OrderDetail` in `desktop/renderer/orders/OrdersView.tsx`: leave the existing `li` template text node unchanged and add one child `span` after it whose text is the unit price and item tax of the item, each through `amountText` (unit price first, then item tax, with the labels `unit price` and `item tax`). No import, helper, prop, or branch is added.
  - Acceptance: the Jest test `shows the detail pane from orders.get for the selected row` and every test of `OrdersView.pairing.test.tsx` pass without edit, and `npm run typecheck` reports 0 errors.
  - Task check: format, lint, and type check on the file, then `tests/desktop/renderer/orders/OrdersView.test.tsx` and `tests/desktop/renderer/orders/OrdersView.pairing.test.tsx`; evidence `<FEATURE>/evidence/other/task-check.P1-T1.<timestamp>.md`.
- [x] [P1-T2] Add tests to `tests/desktop/renderer/orders/OrdersView.test.tsx` (fixtures from `ordersViewFixtures.ts` are reused through object spread of `detail`, so the fixture file is not edited): `shows unit price and item tax on each item line` (an item with `unit_price` `12.34` and `item_tax` `0.99` renders the exact text `unit price 12.34, item tax 0.99` in the Items list) and `shows Not stated for a null unit price and item tax` (an item with both fields null renders `unit price Not stated, item tax Not stated`); a third assertion in the first test confirms the existing line text `Synthetic widget: 1 for 40.00` remains matchable by exact-text `getByText` on the `li`.
  - Acceptance: both new tests pass, and fail if either field is dropped or the amounts are altered; every pre-existing test of the file passes without edit.
  - Task check: format, lint, and type check on the file, then `OrdersView.test.tsx` and `OrdersView.pairing.test.tsx`; evidence `<FEATURE>/evidence/other/task-check.P1-T2.<timestamp>.md`.
- [x] [P1-T3] [phase-gate] Remediation gate: stages 1 to 6 across the repository for TypeScript (format, lint, type check, `lint:arch`, contract checks), then the unit stage over the union of the P1 test selections (`tests/desktop/renderer/orders/OrdersView.test.tsx`, `tests/desktop/renderer/orders/OrdersView.pairing.test.tsx`, and `tests/desktop/renderer/app.test.tsx`, which renders the default Orders view) run in Jest coverage mode so per-file coverage of `desktop/renderer/orders/OrdersView.tsx` is recorded; record `<FEATURE>/evidence/qa-gates/phase-gate.P1.<timestamp>.md` with the union, its rule, and the per-file line and branch percent read from `artifacts/typescript/coverage/coverage-summary.json`.
  - Acceptance: zero failures; `OrdersView.tsx` is at 100 percent line and branch coverage, not below the cited baseline; no Python file changed, so the Python gate is N/A.

### Phase 2 — Final QA
- [x] [P2-T1] Run the TypeScript static loop (`format:check`, `lint`, `typecheck`, `lint:arch`, `build:renderer`) and record one artifact `<FEATURE>/evidence/qa-gates/final-ts-static.<timestamp>.md`; restart from format on any failure or rewrite.
  - Acceptance: each step's command, exit code, and finding count; all exit codes 0; the format step reports every file unchanged.
- [x] [P2-T2] Run the Jest gate once with coverage (one run, normal parallel workers) and record `<FEATURE>/evidence/qa-gates/final-jest.<timestamp>.md` with Pass type, Tier, Restart reason, Trigger files, Duration seconds, pass and fail counts, repo-wide percent, and per-file percent of `desktop/renderer/orders/OrdersView.tsx` from `coverage-summary.json`.
  - Acceptance: zero failures; `OrdersView.tsx` at 100 percent line and branch; per-file thresholds of `CLAUDE.md` hold for every `desktop/` file.
- [x] [P2-T3] Compare the final Jest run with the orchestration's `Phase 0 baseline` (the greatest `<FEATURE>/evidence/baseline/jest-baseline.*.md`) in `<FEATURE>/evidence/qa-gates/coverage-compare.<timestamp>.md`.
  - Acceptance: no new failing test, no per-file or repo-wide coverage drop; Python coverage recorded as `N/A - no Python file changed`.
- [x] [P2-T4] AC tracking: after P2-T2 and P2-T3 are clean, check the U2 box (the bullet beginning `After an import, each Amazon order shows its items`) in `<FEATURE>/user-story.md`, and record the verifying tests `shows unit price and item tax on each item line` and `shows Not stated for a null unit price and item tax` in `<FEATURE>/evidence/other/ac-tracking.U2.<timestamp>.md`.
  - Acceptance: `user-story.md` holds that bullet as `- [x]` and no other checkbox changes; the artifact names both tests and the final-jest artifact. Verified after implementation only; the box stays unchecked if either test or the gate failed.
- [x] [P2-T5] Self-review: walk the branch diff from the merge base of `origin/epic/all-in-one-helper-integration` and `HEAD` against the checklist items of `.claude/rules/general-code-change.md`, `general-unit-test.md`, `typescript.md`, `typescript-suppressions.md`, `tonality.md`, the `.dev/templates/policy_audit/` templates when present, Finding 1, and criterion U2; write `<FEATURE>/evidence/qa-gates/self-review.<timestamp>.md` with one PASS, FAIL, or N/A row per item, including rows confirming that the only #64 files changed by this cycle are `OrdersView.tsx` and `OrdersView.test.tsx` (OD-26, OD-24) and that no existing test was edited.
  - Acceptance: no FAIL row; a FAIL is fixed and P2-T1 to P2-T3 re-run before the rewrite.

## Pre-Mortem

- Review checklists: P2-T5 walks the rules, Finding 1, and U2 against the diff, with an explicit row for the OD-26 file boundary, and P2-T4 ties the U2 checkbox to named tests.
- Coverage: no new branch is introduced because `amountText` already handles null; the two new tests exercise present and null values, and the P1-T3 gate records per-file coverage of `OrdersView.tsx` against 100 percent and the cited baseline, with P2-T3 comparing the final run.
- Mirror parity: not applicable, because no `.claude`, `.agents`, bundle, or execution-environment brief fact changes and no protocol or contract file is touched.
- File size: `OrdersView.tsx` stays near 345 logical lines and `OrdersView.test.tsx` near 320, both under the 500-line guidance.
- Test isolation: tests are in-memory with the existing fake API and fake timers, no temporary file, real wait, or network; the gate is Jest through its normal parallel workers, re-run only after a fix, and the pytest and Pester gates are not applicable.
- CI-only behavior: not applicable beyond the Windows TypeScript job; no path, drive-letter, or gitignored-state dependency is added, and the coverage JSON read is produced by the same run.
- Evidence: every artifact is `<FEATURE>/evidence/<kind>/<name>.<timestamp>.md` with `Timestamp:`, `Command:`, `EXIT_CODE:`, `Output Summary:`; baselines go under `remediation-baseline`, scratch is recorded as the token `SCRATCH`.

## Test Plan

- Unit: Jest `tests/desktop/renderer/orders/OrdersView.test.tsx` (two new tests), with `OrdersView.pairing.test.tsx` and `tests/desktop/renderer/app.test.tsx` unchanged.
- Integration and manual: none.
- Coverage evidence: cited baseline `evidence/baseline/jest-baseline`; gate `evidence/qa-gates/phase-gate.P1`; final `evidence/qa-gates/final-jest` and `coverage-compare`.

## Open Questions / Notes

- No Python change is made; the Python gates are N/A for this cycle.
- AC15 of `spec.md` stays pending integration CI, as in the parent plan.
