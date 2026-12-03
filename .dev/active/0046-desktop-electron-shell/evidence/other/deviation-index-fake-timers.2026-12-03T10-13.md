# Deviation: jest.useFakeTimers() in tests/desktop/main/index.test.ts (N1)

Timestamp: 2026-12-03T10-13
Command: Grep `useFakeTimers` under tests/desktop/ (content mode); Grep `systemTimers|useFakeTimers` under desktop/
EXIT_CODE: 0
Output Summary: Three test files call `jest.useFakeTimers()`: `tests/desktop/main/system-timers.test.ts`, `tests/desktop/main/system-clock.test.ts`, and `tests/desktop/main/index.test.ts`. The third is outside the allowance of spec `## Design Decisions` row 11 and is kept as a recorded deviation.
- Rule: spec `## Design Decisions` row 11 reserves Jest fake timers for `system-timers.test.ts` and `system-clock.test.ts`; other tests use the fake scheduler of `tests/desktop/support/fake-scheduler.ts`.
- Reason the `index.test.ts` call is kept: `desktop/main/index.ts` imports `systemTimers` from `./system-timers` at module scope and passes it to `SidecarLifecycle` in `onReady` (`timers: systemTimers`). The fake scheduler cannot be injected without changing the entry's composition, and decision 7 keeps the entry as thin wiring. Fake timers in this test stop the real adapter from scheduling wall-clock callbacks during the test.
- Containment: the `beforeEach` of `describe("desktop main entry")` calls `jest.useFakeTimers()` and its `afterEach` calls `jest.useRealTimers()`; the Grep of `desktop/` finds no production file that uses fake timers.
- `tests/desktop/main/index.test.ts` is unchanged in this cycle: `git status --porcelain -- tests/desktop/main/index.test.ts` lists no path.
- Severity: Minor, non-blocking
