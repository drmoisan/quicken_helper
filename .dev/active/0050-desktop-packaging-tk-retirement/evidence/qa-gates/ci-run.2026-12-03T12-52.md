# CI Run Evidence (Issue #50)

Timestamp: 2026-12-03T12-52
Command: gh workflow run CI --ref feature/desktop-packaging-tk-retirement-50; gh run view 47109545499 --json jobs
EXIT_CODE: 0
Output Summary: Workflow `CI` run 47109545499 (event workflow_dispatch) on head 375d0dda539658f94b447d44772a836260273316 completed with conclusion success; every job succeeded, including `Desktop packaging smoke`, `Workflow lint`, `CI full run`, and `CI Required Gate`.

- Run URL: https://github.com/drmoisan/quicken_helper/actions/runs/47109545499
- Head SHA: 375d0dda539658f94b447d44772a836260273316
- Started: 2026-12-03T12:50:17Z; completed: 2026-12-03T12:52:13Z

## Jobs

| Job | Conclusion |
|---|---|
| Desktop packaging smoke | success |
| quality-checks7 / Python 3.13 static | success |
| desktop / TypeScript toolchain | success |
| Workflow lint | success |
| quality-checks7 / Code Quality & Tests (3.13) | success |
| CI full run | success |
| CI Required Gate | success |

## Desktop packaging smoke steps

| Step | Conclusion |
|---|---|
| Install Python dependencies | success |
| Install Node dependencies | success |
| Build the desktop package | success |
| Handshake with the frozen sidecar | success |
| Require the packaged sidecar executable | success |

The pull-request run on the final head is verified separately at S9 before the merge.
