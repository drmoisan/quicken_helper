# Self-Review Fix: Jest roots and untested production files

Timestamp: 2026-12-03T08-02
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest --coverage (before and after the fix, with a temporary diagnostic file `desktop/shared/probe-untested.ts` that no test imports; the file was deleted after the check)
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: Before the fix (`roots: ["<rootDir>/tests/desktop"]`), the untested diagnostic file was absent from the coverage report and Jest exited 0. After the fix (`roots: ["<rootDir>/desktop", "<rootDir>/tests/desktop"]`), the file is reported at 0% lines and Jest exits 1 with `Coverage for lines (0%) does not meet ... threshold (85%)`. The diagnostic file was then deleted.

- Found by: [P3-T4] self-review, checklist item "Comprehensive Coverage" / DD12 ("Every production file, tested or not, is in the denominator"), against AC-7.
- Cause: Jest finds files for `collectCoverageFrom` through its file map, which covers only `roots`. With `roots` limited to `tests/desktop`, a production file under `desktop/` that no test imports was never reported, so CI would pass an untested file.
- Fix: `jest.config.cjs` `roots` gains `<rootDir>/desktop`, with a comment that states the reason. `testMatch` still selects only `*.test.ts` and `*.test.tsx` files, so no production file is run as a test.
- Plan relation: the plan text of [P1-T5] names `roots` `<rootDir>/tests/desktop`. The added root is required for the DD12 rule that the same task implements; it is recorded here as a deviation from the literal value. Per [P3-T4], the final QA loop restarts at [P3-T1].
- Diagnostic output after the fix (host root shortened):

```text
  clock.ts          |     100 |      100 |     100 |     100 |
  probe-untested.ts |       0 |      100 |       0 |       0 | 1-2
Jest: Coverage for lines (0%) does not meet "<root>\desktop\shared\probe-untested.ts" threshold (85%)
Tests:       8 passed, 8 total
```
