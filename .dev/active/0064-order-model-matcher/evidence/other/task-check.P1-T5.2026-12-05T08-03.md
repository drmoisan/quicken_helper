# Task Check P1-T5 (v1-methods.ts)

Timestamp: 2026-12-05T08-03
Command: npx prettier --check desktop/shared/protocol/v1-methods.ts
EXIT_CODE: 0
Output Summary: "All matched files use Prettier code style!" (exit 0); conflict-marker lines 0. The #64 `Orders*` types through `OrdersMatchListResult` (closed once) are followed by the #67 types `ValidationIssue` through `ProfileSetParams` (closed once). `methodNameRecord` holds 31 keys, including six `orders.*` and six `categories.*`; `MethodMap` holds the same keys (auto-merged).

## Changed files

- desktop/shared/protocol/v1-methods.ts

## Selection and rule

Prettier check only (`### Task Checks During the Merge`); ESLint, tsc, and the Jest selection (`tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/desktop/contracts/protocol-v1.contract.test.ts`, `tests/desktop/shared/ipc/channels.test.ts`, and every test importing the module) run in P1-T10.
