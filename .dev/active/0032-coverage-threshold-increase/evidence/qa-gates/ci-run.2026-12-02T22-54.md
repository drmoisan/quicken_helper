# CI Run on Pull Request Head

Timestamp: 2026-12-02T22-54
Command: `gh api repos/drmoisan/quicken_helper/actions/runs/46989189868/jobs`
EXIT_CODE: 0
Output Summary: workflow `CI`, run 46989189868, pull request #33, head `eacf2eb234d89e0f057749507d26c2401cb60278`. All five jobs completed with conclusion `success`.

| Job | Status | Conclusion |
|---|---|---|
| Workflow lint | completed | success |
| quality-checks7 / Python 3.13 static | completed | success |
| quality-checks7 / Code Quality & Tests (3.13) | completed | success |
| CI full run | completed | success |
| CI Required Gate | completed | success |

Test job log lines:

- `832 passed in 8.64s`
- `Line coverage 91.89% (threshold 85% from CLAUDE.md)`
- `Branch coverage 87.67% (threshold 75% from CLAUDE.md)`
