# task-check.P6-T1

Timestamp: 2026-12-03T15-59
Command: sh SCRATCH/issue-60-pincheck.sh (Workflow lint pin-check logic; actionlint .github/workflows/ci.yml; structural greps)
EXIT_CODE: 0
Output Summary: Files: .github/workflows/ci.yml (job privacy-scan added after desktop-package-smoke). Test selection: no selected tests.
Pin check: Every action reference is pinned to a full commit SHA. actionlint on PATH: exit 0. secrets.PRIVACY_DENY_PATTERNS appears only as the value of env key PRIVACY_DENY_PATTERNS (two steps); fetch-depth: 0 present; the range step carries github.event_name == 'pull_request'. No step echoes the secret or an env value.

## Output (p6t1-pin, last 9 lines, sanitized)

```text
Every action reference is pinned to a full commit SHA.
actionlint exit=0
secret references (line: key):
354: PRIVACY_DENY_PATTERNS
361: PRIVACY_DENY_PATTERNS
fetch-depth 0 lines: 1
pull_request condition lines: 2
full-run-marker needs:     needs: [workflow-lint, static-checks, quality-checks, typescript-checks, desktop-package-smoke]
ci-required-gate needs: 
```
