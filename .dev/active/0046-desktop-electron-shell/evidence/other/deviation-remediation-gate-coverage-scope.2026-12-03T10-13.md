# Deviation: Remediation Gate Coverage Scope Extended to tests/desktop

Timestamp: 2026-12-03T10-13
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop --coverage --coverageReporters=json-summary --coverageReporters=text
EXIT_CODE: 0
Output Summary: The unit stage of the remediation gate ran over every test file under `tests/desktop/` instead of the cycle's union alone (`tests/desktop/contracts/renderer-build-base.contract.test.ts`).
- Reason: `jest.config.cjs` holds a glob `coverageThreshold` entry over `./desktop/**/*.{ts,tsx}` and 22 per-file entries, and `collectCoverageFrom` reports unimported files at 0%. A coverage-mode run over the one-file union would import no production file and fail every threshold, although the cycle changed no file in the coverage population.
- Effect: the gate measures per-file coverage of the whole `desktop/` population; no file is excluded and no threshold is lowered. Integration and golden lanes remain excluded by the launcher.
- Source: `[P1-T5]` of `remediation-plan.2026-12-03T09-57.md`, which directs this extension.
- Severity: non-blocking (process deviation recorded by plan).
