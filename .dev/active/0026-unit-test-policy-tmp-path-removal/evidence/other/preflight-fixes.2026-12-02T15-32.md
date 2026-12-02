# Preflight Fixes (Round One)

Timestamp: 2026-12-02T15-32
Plan: .dev/active/0026-unit-test-policy-tmp-path-removal/plan.2026-12-02T10-05.md
Validator: mcp__drm-copilot__validate_orchestration_artifacts (artifact_type plan) returned ok before and after the fixes. The repository has no `scripts/dev_tools/validate_orchestration_artifacts.py`, so the Python CLI route is unavailable; the plan holds 20 canonical tasks and fewer than 250 lines, within the G13 guideline.

## Fixes Applied (trivial; task text and preamble only; no task added, removed, or reordered)

1. `### Check Elements` C3 | literal clarification | C3 lists names defined in two different files while [P1-T2] and [P1-T3] each check it "for this file". Added that each name is compared in the in-scope file that defines it at BASE (`_capture_csv` in `tests/legacy/test_qif_writer.py`; the other four in `tests/legacy/test_qif_writer_extra.py`). The assertion (source equals BASE) is unchanged.
2. `### Helpers` `issue-26-coverage.py` | literal-formatting | `[tool.coverage.run]` sets `relative_files = true`, and coverage JSON keys on Windows can carry `\` separators while `--files` arguments use `/`. Added that keys and arguments are compared after replacing `\` with `/`. The compared figures are unchanged.
3. [P4-T3] | missing creation note | `SCRATCH/issue-26-scope-check.sh` and `SCRATCH/issue-26-check-manifest.py` are not listed under `### Helpers`. Added that [P4-T3] creates both. No assertion change.
4. [P4-T3] acceptance | unsatisfiable literal with unambiguous intent | "both `git grep` forms exit 1 for AC-1" cannot hold for the AC-2 search, which matches the unchanged `memfs` fixture (`real_open(`, `def fake_open(`) and the stub `open` methods by design. Reworded to "the AC-1 `git grep` exits 1 (no match) and every hit of the AC-2 `git grep` in a reworked or added test is classified", which is the spec AC-1 and AC-2 meaning.
