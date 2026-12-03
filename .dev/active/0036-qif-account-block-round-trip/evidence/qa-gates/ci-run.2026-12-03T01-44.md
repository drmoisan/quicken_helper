# CI Run on Pull Request Head

Timestamp: 2026-12-03T01-44
Command: `gh api repos/drmoisan/quicken_helper/actions/runs/47013836003/jobs`
EXIT_CODE: 0
Output Summary: workflow `CI`, run 47013836003, pull request #37, head `9d6cfc3a92fa8878b700dfdf607995e42bdcbc68`. All five jobs completed with conclusion `success`.

| Job | Status | Conclusion |
|---|---|---|
| Workflow lint | completed | success |
| quality-checks7 / Python 3.13 static | completed | success |
| quality-checks7 / Code Quality & Tests (3.13) | completed | success |
| CI full run | completed | success |
| CI Required Gate | completed | success |

Test job log lines:

- `889 passed in 10.75s`
- `Line coverage 94.26% (threshold 85% from CLAUDE.md)`
- `Branch coverage 91.33% (threshold 75% from CLAUDE.md)`
