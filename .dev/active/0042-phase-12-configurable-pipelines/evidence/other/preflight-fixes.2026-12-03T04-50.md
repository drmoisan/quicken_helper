# Preflight Fixes (Round Two)

Timestamp: 2026-12-03T04-50
Plan: .dev/active/0042-phase-12-configurable-pipelines/plan.2026-12-02T23-07.md (version 1.2)
Command: git -c core.excludesFile=SCRATCH/issue-42-ignore-probe.txt check-ignore -v .hypothesis/constants (probe of the planned /.hypothesis/ pattern on a path that does not exist yet; .gitignore not edited)
EXIT_CODE: 0
Output Summary: the probe matched `/.hypothesis/` for `.hypothesis/constants` with exit 0, so the planned check-ignore check can be run before the directory exists. The three round-one defects are resolved. Three trivial defects were fixed in task text. No substantive defect remains.

## Fixes

1. [P2-T5] and [P3-T3] (phase-gate union wording): when the test-file contingency of `## Execution Terms` applies, the listed unit-stage union now also names `tests/controllers/test_conversion_pipeline_run.py`. This matches the selection rule, under which the `conversion_pipeline` token already selects that file.
2. [P4-T4] (count wording): "the six new or modified test files" now reads "the new or modified test files (six, or seven with the test-file contingency)".
3. `## Size Justification` (incorrect statement): the plan has 192 physical lines, so the claim that it exceeds the 250-line guideline was false. The sentence now says the plan stays within that guideline.

No task was added, removed, or reordered.
