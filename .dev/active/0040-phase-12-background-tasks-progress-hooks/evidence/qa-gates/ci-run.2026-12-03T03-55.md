# CI Run on Pull Request Head

Timestamp: 2026-12-03T03-55
Command: `gh api repos/drmoisan/quicken_helper/actions/runs/47031125482/jobs`; `gh pr view 41 --json body`
EXIT_CODE: 0
Output Summary: workflow `CI`, run 47031125482, pull request #41, head `a5d027fae045f82ea0129d94deacc948c60aa760`. All five jobs completed with conclusion `success`. The pull request body text is recorded in `evidence/other/pr-body.2026-12-03T03-55.md`; it states that the Tk interface is unchanged and still blocks the Tk thread, that `TaskRunner` has no production caller until the sidecar exists, and lists the excluded operations (AC-28).

| Job | Status | Conclusion |
|---|---|---|
| Workflow lint | completed | success |
| quality-checks7 / Python 3.13 static | completed | success |
| quality-checks7 / Code Quality & Tests (3.13) | completed | success |
| CI full run | completed | success |
| CI Required Gate | completed | success |

Test job log lines:

- `1014 passed in 13.11s`
- `Line coverage 94.51% (threshold 85% from CLAUDE.md)`
- `Branch coverage 91.58% (threshold 75% from CLAUDE.md)`
