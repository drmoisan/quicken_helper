# CI Run on Pull Request Head

Timestamp: 2026-12-03T02-43
Command: `gh api repos/drmoisan/quicken_helper/actions/runs/47021712811/jobs`; `gh pr view 39 --json body`
EXIT_CODE: 0
Output Summary: workflow `CI`, run 47021712811, pull request #39, head `7525ac394ceb2a26731509282275df4c86916490`. All five jobs completed with conclusion `success`. The pull request body carries the `mapping` property statement and the `auto_match` eviction statement under "Behavior and API Changes" (AC-26).

| Job | Status | Conclusion |
|---|---|---|
| Workflow lint | completed | success |
| quality-checks7 / Python 3.13 static | completed | success |
| quality-checks7 / Code Quality & Tests (3.13) | completed | success |
| CI full run | completed | success |
| CI Required Gate | completed | success |

Test job log lines:

- `941 passed in 11.21s`
- `Line coverage 94.36% (threshold 85% from CLAUDE.md)`
- `Branch coverage 91.49% (threshold 75% from CLAUDE.md)`
