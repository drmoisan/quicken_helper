# Privacy scan (confirmation pass, integration sync)

Timestamp: 2026-12-06T00-59
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Head: 4b341e2b78acc6230150ad71a606f770ee682088
Pass type: confirmation
Tier: CURRENT
Restart reason: none
Trigger files: none
Output Summary: Tree-mode scan over the tracked blobs of the index at the merge head above. Result line: `PRV001=0` to `PRV012=0`, `baselined=3`, `stale=0`. Owner patterns: not supplied locally, so generic rules only; the `Privacy scan` CI job runs with owner patterns on the integration pull request into `main`. Range mode was not run in this cycle; the PRV006 trailer findings on earlier commits are owner-accepted (OD-27, OD-29) and recorded as an epic hand-off. The evidence files of this pass record no host path, host name, or scratch path; helper scripts are recorded as `SCRATCH`.
