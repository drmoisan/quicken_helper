# Task Check P5-T2

Timestamp: 2026-12-05T23-24
Task: [P5-T2] the grocery report state and port under `desktop/renderer/grocery/`

## Changed files

- New production files: `desktop/renderer/grocery/groceryApi.ts` (type-only, 63 lines), `groceryApiAdapter.ts` (131), `groceryResults.ts` (276), `groceryState.ts` (279).
- New test files under `tests/desktop/renderer/grocery/`: `groceryApiAdapter.test.ts` (300), `groceryResults.test.ts` (242), `groceryState.test.ts` (322), and the synthetic fixtures `groceryFixtures.ts` (122).

## Selection and rule

Rule: the mirrored tests of each changed production file.

- Jest: `tests/desktop/renderer/grocery`.

## Commands

Command: `npm run format:check`
EXIT_CODE: 0

Command: `npm run lint`
EXIT_CODE: 0 (0 findings)

Command: `npm run typecheck`
EXIT_CODE: 0 (0 errors)

Command: `npm run lint:arch`
EXIT_CODE: 0 (no dependency violations)

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/grocery`
EXIT_CODE: 0
Output Summary: 3 suites, 89 tests passed, 0 failed.

Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/grocery --coverage --collectCoverageFrom="desktop/renderer/grocery/**" --coverageDirectory=SCRATCH/cov-grocery`
Output Summary: read for the figures only. `groceryApiAdapter.ts`, `groceryResults.ts`, and `groceryState.ts` each report 100% statements, branches, functions, and lines.

## Acceptance

- Analysis start and finish: `opens once on the first ready status`, `runs the started task and completes with its summary`, `replays a task end that arrived before the task id`, `fails when the request is rejected and ignores a late response` (`groceryState.test.ts`); `starts the analysis and returns the task id` (`groceryApiAdapter.test.ts`).
- `disabled`: `ends as disabled without a further report request`.
- Report load: `stores a loaded report`; `loads the report with its range params`.
- -32007 retry: `retries grocery.report.get after the running task finishes on -32007` (a busy answer sets no error; the end of the analysis task or of another task counts one further report request).
- Correction submit: `tracks a submitted correction and reports that it was saved`, `shows the error of a failed correction`; `submits a correction with its params`.
- Override status: `stores the override status and retries it after a busy answer`; `loads the override status with empty params`.
- Malformed result: `rejects a malformed result as an error state` (a report whose `premium` total is the number 2.45 is answered as a -32603 outcome, and the reducer shows its message and stores no report); `groceryResults.test.ts` rejects one malformed member per case for each of the five results.
- Decimals: `keeps every decimal a string` (a report with `"2.45"` keeps the string `"2.45"` in state; the eight amounts are strings).
- Bridge use: `uses only the existing bridge members and subscribes to status once` (accessed members `getStatus`, `invoke`, `onNotification`, `onStatus`).

## Notes

- The reducer opens the view on the first `ready` status: it counts one analysis, one report request, and one override status request. The view of P5-T3 sends one request per counter value, so a re-render sends nothing.
- A decimal is validated without a regular expression that nests quantifiers: an optional minus sign, then one or two digit groups separated by a point. No reader converts an amount to a number.
- `grocery.lists.get` is validated and exposed by the port (`getLists`), as the task names five results.
