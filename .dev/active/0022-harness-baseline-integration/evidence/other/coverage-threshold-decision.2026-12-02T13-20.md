# Coverage Threshold Decision

Timestamp: 2026-12-02T13-20
Task: [P1-T1]
Command: decision rule of spec Behavior item 2 applied to `evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md` (the lexicographically greatest `pytest-coverage-baseline.*.md`)
EXIT_CODE: 0
Output Summary:
- Baseline artifact: `.dev/active/0022-harness-baseline-integration/evidence/baseline/pytest-coverage-baseline.2026-12-02T13-20.md`.
- Measured line coverage L = 64.29% (2789/4338); measured branch coverage B = 44.13% (594/1346).
- Branch taken: Branch B (L < 85 and B < 75).
- Line threshold: 64 (interim; L rounded down).
- Branch threshold: 44 (interim; B rounded down).
- Per the orchestrator decision recorded in `evidence/other/deviation-logs-directory.2026-12-02T13-19.md`, the `coverage-threshold-increase` entry already exists (`.dev/potential/2026-12-02-coverage-threshold-increase.md`), so the task does not stop; [P3-T3] fills that entry.
- No production file is excluded from measurement to meet a threshold.
