# Preflight Fixes

Timestamp: 2026-12-03T06-32
Plan: .dev/active/0049-desktop-merge-views/plan.2026-12-03T01-04.md

## Fix 1

- Location: [P1-T5]
- Defect class: typo (count of the phase's test files)
- Change: "the four Phase 1 test files" now reads "the six Phase 1 test files". Phase 1 creates six test files: `mergeApi.test.tsx` ([P1-T1]), `errorMessages.test.ts` and `rowFormat.test.ts` ([P1-T2]), `transactionMatchReducer.test.ts` and `categoryMatchReducer.test.ts` ([P1-T3]), and `useSidecarTask.test.tsx` ([P1-T4]). The gate's unit stage is the union of the test selections of the phase's tasks, so the intent is unambiguous and no assertion changes.
