# CI Run on Pull Request Head

Timestamp: 2026-12-03T05-46
Command: `gh api repos/drmoisan/quicken_helper/actions/runs/47044802103/jobs`; `gh pr view 43 --json body`
EXIT_CODE: 0
Output Summary: workflow `CI`, run 47044802103, pull request #43, head `7094e272fe4b5d7b09a0ff3a2a0af11aac8a93f9`. All five jobs completed with conclusion `success`. The pull request body text is recorded in `evidence/other/pr-body.2026-12-03T05-46.md`; it carries the statements required by AC-30.

| Job | Status | Conclusion |
|---|---|---|
| Workflow lint | completed | success |
| quality-checks7 / Python 3.13 static | completed | success |
| quality-checks7 / Code Quality & Tests (3.13) | completed | success |
| CI full run | completed | success |
| CI Required Gate | completed | success |

Test job log lines:

- `1177 passed in 22.94s`
- `Line coverage 95.36% (threshold 85% from CLAUDE.md)`
- `Branch coverage 92.85% (threshold 75% from CLAUDE.md)`
