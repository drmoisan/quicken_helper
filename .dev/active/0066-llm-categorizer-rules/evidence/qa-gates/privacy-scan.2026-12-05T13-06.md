# Privacy Scan (loop pass 4, clean pass) - Issue 66 [P6-T5]

Timestamp: 2026-12-05T13-06
Command: `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode range --base BASE --head HEAD`; `git add -A` (staging only, no commit); `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode staged`; `env -u VIRTUAL_ENV poetry run python -m scripts.privacy.check_private_data --mode tree`
EXIT_CODE: 0
Output Summary: all three modes exit 0 with zero unbaselined findings and zero stale baseline entries. Owner patterns were not supplied locally (`owner patterns: not supplied; generic rules only`); the CI job `Privacy scan` applies the owner patterns from the repository secret (pending integration CI).

| Mode | Scope | Exit code | Summary line |
|---|---|---|---|
| range | the commits from BASE to the branch head | 0 | `PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=0 stale=0` |
| staged | the staged changes after `git add -A` (the final-QA corrections and evidence listed below) | 0 | `PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=0 stale=0` |
| tree | every tracked file | 0 | `PRV001=0 PRV002=0 PRV003=0 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 PRV009=0 PRV010=0 PRV011=0 PRV012=0 baselined=3 stale=0` |

BASE is the output of `git merge-base origin/epic/all-in-one-helper-integration HEAD`. The three baselined findings of tree mode are accepted entries of `config/privacy-baseline.json` in push-down files; this branch adds none.

Staged at the time of the staged scan: every change of the final QA loop (the production and test corrections recorded in `deviation-test-split.2026-12-05T12-54.md` and `final-qc-python-static.2026-12-05T12-59.md`, the checked plan tasks, the agent-memory note) and the evidence written before the scan. Evidence written after this scan (this file, the pass 4 `scope-check` and `coverage-per-file`, `ac-verification`, `self-review`) is covered by the repeated staged scan recorded in the later `privacy-scan.*.md` artifact.
