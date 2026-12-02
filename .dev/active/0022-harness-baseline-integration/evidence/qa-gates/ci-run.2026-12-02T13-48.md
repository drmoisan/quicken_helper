Timestamp: 2026-12-02T13-48
Command: gh pr checks 23 --json bucket,name,link; gh run view 46894957101 --json jobs,event,conclusion,headSha
EXIT_CODE: 0
Output Summary:
- Pull request 23, head ea25f841d31a4633cb3d2a1f94752472e77f07b4, workflow CI, event pull_request, conclusion success (run 46894957101)
- quality-checks7 / Code Quality & Tests (3.13): pass
- CI full run: pass
- CI Required Gate: pass
- Step "Test (Pytest with coverage)": success, 417 passed
- Step "Enforce Python coverage thresholds": success; line coverage 64.29% (threshold 64%); branch coverage 44.13% (threshold 44%)
- Earlier runs on this pull request: run 46894274819 at a25b530 failed at Pyright (14 errors in quicken_helper/gui_viewers/scaling.py on a Linux host; resolved by pythonPlatform = "Windows" in pyproject.toml, commit af025ab); run 46894578871 at af025ab failed one test on Linux (tests/gui_viewers/test_convert_tab.py::test_run_missing_input_shows_error; resolved by running the quality job on windows-latest, commit ea25f84; defect recorded in .dev/potential/2026-12-02-convert-tab-empty-input-path-guard.md)
- Acceptance criteria: AC-08, AC-09
