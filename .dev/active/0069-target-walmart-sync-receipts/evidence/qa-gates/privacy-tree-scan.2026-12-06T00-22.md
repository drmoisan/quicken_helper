# Privacy Scan ([P6-T4], re-run after [P6-T6])

Timestamp: 2026-12-06T00-22
Command: env -u PRIVACY_DENY_PATTERNS env -u VIRTUAL_ENV poetry run python scripts/privacy/check_private_data.py --mode tree ; env -u PRIVACY_DENY_PATTERNS env -u VIRTUAL_ENV poetry run python scripts/privacy/check_private_data.py --mode staged (after SCRATCH/issue-69-stage.sh staged the feature paths, including the Phase 6 tests, evidence, spec.md, user-story.md, and the plan)
EXIT_CODE: 0
Output Summary:
- Tree mode: `PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only`.
- Staged mode: every rule 0, `baselined=0 stale=0`.
- Owner patterns are a CI secret and were not supplied locally; the CI `Privacy scan` job applies them (pending integration CI). `config/privacy-baseline.json` unchanged. Supersedes `privacy-tree-scan.2026-12-06T00-08.md` as the current record.
