# Final QC: Python static steps (P6-T1)

Timestamp: 2026-12-05T23-46
Command: env -u VIRTUAL_ENV poetry run black --check . ; env -u VIRTUAL_ENV poetry run ruff check --no-fix ; env -u VIRTUAL_ENV poetry run pyright
EXIT_CODE: 0
Head: 87c168720380a163435b4ec2fc5fa786798802ff
Output Summary: all three steps exited 0 with zero findings on a clean tree (`git status --porcelain` printed nothing before the run). No step rewrote a file.

## Steps

| Step | Command | Exit code | Finding count | Output |
|---|---|---|---|---|
| Format | `env -u VIRTUAL_ENV poetry run black --check .` | 0 | 0 | `417 files would be left unchanged.` |
| Lint | `env -u VIRTUAL_ENV poetry run ruff check --no-fix` | 0 | 0 | `All checks passed!` |
| Type check | `env -u VIRTUAL_ENV poetry run pyright` | 0 | 0 | `0 errors, 0 warnings, 0 informations` |

## Loop history

- Pass 1 measured head `97429315c687196451bbff2158ed4e6f6d22a407`: the three steps exited 0 with the same output. P6-T6 of that pass then found that the diff of `contracts/sidecar-protocol/v1/common.schema.json` against `BASE` removed `"minLength": 1` from `categorization.model`, outside the two `grocery` objects. The cause was fixed in commit `87c168720380a163435b4ec2fc5fa786798802ff` and the loop restarted from this step.
- Pass 2 (this artifact) measured head `87c168720380a163435b4ec2fc5fa786798802ff`.
