# Preflight Fixes

Timestamp: 2026-12-03T06-18
Plan: .dev/active/0048-desktop-convert-view/plan.2026-12-03T01-04.md

## Fix 1

- Task: [P2-T7]
- Defect class: citation correction (phase-gate union rule)
- Change: the unit-stage union was stated as "the test files of [P2-T1] to [P2-T5]". It now reads the union of the task-check test selections of [P2-T1] to [P2-T6], as `## Test Cadence (Mandatory)` defines the phase-gate union. [P2-T2] can edit `convertTypes.ts` and `convertParams.ts`, so `convertParams.test.ts` belongs in the union.
