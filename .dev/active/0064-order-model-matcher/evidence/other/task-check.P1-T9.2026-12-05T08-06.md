# Task Check P1-T9 (TypeScript contract and count tests)

Timestamp: 2026-12-05T08-06
Command: npx prettier --check tests/desktop/contracts/protocol-v1.contract.test.ts tests/desktop/shared/protocol/v1-methods.test.ts tests/desktop/shared/ipc/channels.test.ts
EXIT_CODE: 0
Output Summary: "All matched files use Prettier code style!" (exit 0); conflict-marker lines 0 in each file. The contract test keeps the #64 shared fixtures (`orderTarget`, `orderSummary`, `orderMatch`, `orderReview`) and the #67 shared fixtures (`activeVersion`, `validResult`, `familyProfile`), each closed once; `methodFixtures` (auto-merged) references both sets. `METHOD_NAMES lists the twenty-five v1 methods` renamed to `METHOD_NAMES lists the thirty-one v1 methods` with `expectedCount` 31. `isAllowedMethod accepts every allowlisted method` length assertion set to 28 (31 methods minus the three `system.*` methods).

## Changed files

- tests/desktop/contracts/protocol-v1.contract.test.ts
- tests/desktop/shared/protocol/v1-methods.test.ts
- tests/desktop/shared/ipc/channels.test.ts

## Selection and rule

Prettier check only (`### Task Checks During the Merge`); the three files run in the P1-T10 Jest selection.
