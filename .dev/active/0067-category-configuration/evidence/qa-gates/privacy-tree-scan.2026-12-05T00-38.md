# Privacy scan - tree mode (generic rules)

Timestamp: 2026-12-05T00-37
Command: sh SCRATCH/issue-67-stage.sh; env -u VIRTUAL_ENV -u PRIVACY_DENY_PATTERNS poetry run python -m scripts.privacy.check_private_data --mode tree --owner-patterns-file issue-67-absent-owner-patterns
EXIT_CODE: 0
Head: fccf23206aa709406c13d5e25e3cf5716830739e
Output Summary:
- Summary line: PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0; owner patterns: not supplied; generic rules only.
- Zero unbaselined findings, stale=0, exit 0. The 3 baselined findings are the existing entries of config/privacy-baseline.json; no entry was added.
- Staging: SCRATCH/issue-67-stage.sh exited 0 and `git diff --cached --name-only` listed no path, because every feature path was already committed (the caller directed a commit and push after each task; the plan's no-commit assumption does not hold). Every changed path is in the committed tree that tree mode scans, and scope-check.2026-12-05T00-35.md shows that every changed path is a `### Staging` path.
- No finding in a feature path, so no placeholder replacement and no re-run were needed.
- AC-48 local part passes; the `Privacy scan` check is pending integration CI.
