# Acceptance criteria verification

Timestamp: 2026-12-03T11-05
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage (final-qc-jest.2026-12-03T11-02) and the artifacts named per row
EXIT_CODE: 0
Output Summary: AC-1 to AC-16 of spec.md and the ten items of user-story.md are verified and checked off. No criterion is pending CI. AC-2 is verified by the row comparison below.

| AC | Result | Evidence |
|---|---|---|
| AC-1 | verified | tests/desktop/renderer/convert/ConvertView.test.tsx and ConvertView.errors.test.tsx (selection with cancelled dialogs, option changes, start, progress, cancel, success, each handled code, overwrite confirm and decline, starting and fatal statuses); final-qc-jest.2026-12-03T11-02 (413 passed) |
| AC-2 | verified | Row comparison below |
| AC-3 | verified | convertParams.test.ts `validateForm` cases; ConvertView.test.tsx empty-input and empty-output cases (exact messages, input checked first, no convert.run call) |
| AC-4 | verified | convertErrors.test.ts rows `-32602` with `data.field` or `data.param`; ConvertView.errors.test.tsx input_path and output_path cases |
| AC-5 | verified | convertParams.test.ts `deriveOutputPath` table (20 rows: blank output with and without input, replace in any case, append, unchanged, `/` and `\`, dotted directories, `.qif` segment, trailing separator) |
| AC-6 | verified | convertParams.test.ts `parsePayeeFilters` table (empty, commas, newlines, mixed, whitespace-only) |
| AC-7 | verified | ConvertView.test.tsx QIF disables profile and explode; convertContract.test.ts QIF request validates against the schema |
| AC-8 | verified | convertState.test.ts (48 tests: every transition, buffering and replay, stale task id, cancel then succeeded) |
| AC-9 | verified | convertErrors.test.ts exact-literal rows for every row of the mapping table; unknown and malformed codes return the generic presentation |
| AC-10 | verified | ConvertView.errors.test.tsx overwrite confirm, decline, and dialog-chosen path; convertState.test.ts overwrite transitions |
| AC-11 | verified | convertContract.test.ts (18 tests): params validate for every format, profile, match mode, combine mode, and overwrite; constants equal the schema enums |
| AC-12 | verified | final-qc-typescript-static (dependency-cruiser exit 0: renderer imports only renderer and shared); scope-check.2026-12-03T11-02 token search |
| AC-13 | verified | tests/desktop/renderer/app.convert.test.tsx; app.tsx diff is one import and one render; entry-test-disposition |
| AC-14 | verified | coverage-per-file.2026-12-03T11-02: every new production file 100% line and 100% branch; threshold entries in jest.config.cjs; coverage-threshold-map |
| AC-15 | verified | scope-check token search (no setTimeout, Date.now, tmp, fetch, Node module); fake timers in the view tests; no temporary file and no network |
| AC-16 | verified | scope-check never-edited diff is empty; final-qc-pytest.2026-12-03T11-02 (1465 passed, coverage equal to baseline) |

## AC-2 parity comparison (spec parity table against the Tk inventory of research.2026-12-03T06-07)

The Tk inventory has 25 rows; the parity table has one row per inventory row: input path field, input Browse, output path field, output Browse, output extension derivation, emit radios, CSV profile, explode splits, payee filters, match mode, case sensitive, combine, date fields, Run, Quit, log pane, path validation, overwrite confirmation, input loading and encoding, parse statistics, filter order, writer selection, error handling, logging, threading and progress. Each row is marked `same` or `intentional difference`, and each intentional difference states a reason. The implemented control labels follow the Tk text where the table says `same` (for example `Explode splits (CSV only)`, `Payee filters (comma or newline separated):`, the date format hint, and the dialog titles and filters).

User-story items US-1 to US-10 map to AC-2, AC-3 and AC-4, AC-5, AC-8, AC-9, AC-10, AC-1, AC-12, AC-14 and AC-15, AC-16 respectively and are checked off with the same evidence.
