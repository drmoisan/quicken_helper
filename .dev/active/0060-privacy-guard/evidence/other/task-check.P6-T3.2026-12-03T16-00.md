# task-check.P6-T3

Timestamp: 2026-12-03T16-00
Command: sh SCRATCH/issue-60-pincheck.sh; git diff BASE -- .github/workflows/ci.yml
EXIT_CODE: 0
Output Summary: Files: .github/workflows/ci.yml (ci-required-gate needs). Test selection: no selected tests. ci-required-gate needs holds seven ids, privacy-scan after desktop-package-smoke. git diff BASE removes exactly two lines (the two former needs lines); no line of the Require every needed job to succeed script changes. Pin check passes; actionlint exit 0.

## Output (p6t3-pin, last 9 lines, sanitized)

```text
Every action reference is pinned to a full commit SHA.
actionlint exit=0
secret references (line: key):
354: PRIVACY_DENY_PATTERNS
361: PRIVACY_DENY_PATTERNS
fetch-depth 0 lines: 1
pull_request condition lines: 2
full-run-marker needs:     needs: [workflow-lint, static-checks, quality-checks, typescript-checks, desktop-package-smoke, privacy-scan]
ci-required-gate needs: 
```
