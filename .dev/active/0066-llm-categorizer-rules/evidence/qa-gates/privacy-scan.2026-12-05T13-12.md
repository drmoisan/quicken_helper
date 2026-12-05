# Privacy Scan (repeat after the final artifacts) - Issue 66 [P6-T5]

Timestamp: 2026-12-05T13-12
Command: `git add -A` (staging only, no commit); `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode staged`; `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree`
EXIT_CODE: 0
Output Summary: both modes exit 0. Staged: `PRV001=0` to `PRV012=0`, `baselined=0 stale=0`. Tree: `PRV001=0` to `PRV012=0`, `baselined=3 stale=0`. Owner patterns were not supplied locally (`owner patterns: not supplied; generic rules only`); the CI job `Privacy scan` applies them.

| Mode | Exit code | Findings | Baselined | Stale |
|---|---|---|---|---|
| staged | 0 | 0 | 0 | 0 |
| tree | 0 | 0 | 3 | 0 |

Staged at the time of the scan: every uncommitted change of the run, including `ac-verification.2026-12-05T13-06.md`, `self-review.2026-12-05T13-09.md`, and the pass 4 `coverage-per-file`, `scope-check`, and `privacy-scan` artifacts. The range-mode result for `BASE..HEAD` is in `privacy-scan.2026-12-05T13-06.md`; HEAD did not change. This file is written after the scan; it holds no data other than the text above.
