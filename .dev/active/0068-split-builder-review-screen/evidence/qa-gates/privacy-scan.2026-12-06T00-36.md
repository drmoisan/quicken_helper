# Privacy scan (confirmation pass)

Timestamp: 2026-12-06T00-35
Command: env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree
EXIT_CODE: 0
Head: 35b390bfbc205d660d0106602bd7f26aea14335e
Output Summary: Tree-mode scan over the tracked blobs of the index at the head above. Result line: `PRV001=0` to `PRV012=0`, `baselined=3`, `stale=0`. Owner patterns: not supplied locally, so generic rules only; the `Privacy scan` CI job runs with owner patterns on the integration pull request into `main`. The evidence files of this confirmation pass record no host path, host name, or scratch path; helper scripts are recorded as `SCRATCH`.
