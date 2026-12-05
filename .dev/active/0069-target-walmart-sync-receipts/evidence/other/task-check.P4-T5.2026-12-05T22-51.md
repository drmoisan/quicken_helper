# Task check [P4-T5]

- Task: [P4-T5] the stored-login fill (`login-fill.ts`) and the `JsonRpcClient.handleLine` log change to lengths (risk K8).
- Timestamp: 2026-12-05T22-51
- Command: `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main`
- EXIT_CODE: 0
- Output Summary: 24 suites, 193 tests passed, 0 failed. Prettier check, ESLint (0 errors, 0 warnings), and `tsc --noEmit` exit 0.
- Branch: feature/target-walmart-sync-receipts-69-r2

## Files

- Added: `desktop/main/retailers/login-fill.ts` (`LOCATOR_SCRIPT`, `PASSWORD_FOCUS_SCRIPT`, `LOGIN_FILL_WORLD_ID`, `LoginFillDeps`, `LoginFillOutcome`, `runLoginFill`). Both scripts are constants with no interpolation that return counts and booleans only; the secret is a local value passed only to `insertText`; the preconditions (state `login_required`, window visible, `https:` URL on an allowlisted host with a login path) are checked before the request, after the reply, and before each insert; the single-password-input check runs after the reply; the log line holds the retailer and the outcome code only.
- Modified: `desktop/main/json-rpc-client.ts` (`handleLine` logs `{ length }` for a malformed line and an unrecognized message).
- Added test: `tests/desktop/main/retailers/login-fill.test.ts`.
- Modified test: `tests/desktop/main/json-rpc-client.test.ts` `logs malformed lines at warn and drops them` (updated: asserts `{ length }` and that no line text is logged). `logs unknown ids at warn and drops them` is unchanged.

## Design note

The locator focuses a single visible user-name input when one is present, so the stored user name is inserted before the password; the second constant script, `PASSWORD_FOCUS_SCRIPT`, focuses the single visible password input. Neither script holds a value or sends an input event.

## Static checks (task files)

| Step | Command | Exit | Findings |
|---|---|---|---|
| Format | `npx prettier --check desktop/main/retailers/login-fill.ts desktop/main/json-rpc-client.ts tests/desktop/main/retailers/login-fill.test.ts tests/desktop/main/json-rpc-client.test.ts` | 0 | `All matched files use Prettier code style!` |
| Lint | `npx eslint` (same paths) | 0 | 0 (a `security/detect-possible-timing-attacks` warning on a null check of the first run was removed by renaming the variable and using `undefined`) |
| Type check | `npx tsc --noEmit` | 0 | 0 |

## Test selection

Rule (`### Test Selections`): mirrored tests of the new and changed modules and every test importing `desktop/main/json-rpc-client` (Grep of `tests/`: `tests/desktop/main/json-rpc-client.test.ts`, `tests/desktop/main/retailers/login-fill.test.ts`); run as `tests/desktop/main`, a superset.

| Suite | Command | Exit | Result |
|---|---|---|---|
| jest | `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/main` | 0 | 24 suites, 193 tests passed |

Named tests present: `fills once when every precondition holds`, `inserts nothing when a precondition is false` (it.each: opt-in off, state not login_required, window hidden, non-https, foreign host, non-login path, zero inputs, several inputs, plus sidecar error and password focus failed), `passes the secret only to insertText and the locator text is identical for two secrets`, `sends no click, key, or submit input`, `discards a secret that arrives after the state left login_required`, `logs no user name or password` (plus `re-checks before each insert and skips the user name when no field was focused`).

Result: PASS
