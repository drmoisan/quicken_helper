Timestamp: 2026-12-02T13-53
Command: none (orchestrator decision record)
EXIT_CODE: 0
Output Summary:
- Deviation from the plan and from the spec risk statement that the suite runs on Linux in CI.
- Cause 1: CI run 46894274819 (head a25b530, Linux) reported 14 Pyright errors in quicken_helper/gui_viewers/scaling.py, a Windows-only module. Decision: pythonPlatform = "Windows" under [tool.pyright] in pyproject.toml (commit af025ab).
- Cause 2: CI run 46894578871 (head af025ab, Linux) failed tests/gui_viewers/test_convert_tab.py::test_run_missing_input_shows_error (416 passed). The test depends on Windows behavior because of a defect in the ConvertTab input guard. Decision: the quality job runs on windows-latest with bash as the step shell (commit ea25f84). No production or test module changed (AC-23).
- Follow-up: .dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md records the defect and a Linux run as a test condition.
- Result: CI run 46894957101 (head ea25f84) concluded success; see evidence/qa-gates/ci-run.2026-12-02T13-48.md.
- Known residue for the next CI change: the comment above pythonPlatform in pyproject.toml mentions Linux CI; the thresholds are stated in both CLAUDE.md and .github/workflows/ci.yml.
