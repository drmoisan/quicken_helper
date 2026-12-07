---
name: records-closeout-pitfalls
description: Records-only closeout runs (status pages, AC check-off) - rewritten commit ids, CI path scope of the Postgres job, clock-read stamps, gh and regex-in-heredoc traps
metadata:
  type: project
---

Records-only closeout runs (issue 73 pattern) hit these facts.

- Status-page commit ids recorded before the 2026-12-04 and 2026-12-06 history rewrites are not ancestors of `origin/main`. Pair an old id with its rewritten id by equal `git rev-parse <id>^{tree}`, and for a fast-mode "direct merge of X" use the second parent (`<merge>^2`) of the rewritten merge. **Why:** `git log --merges origin/main` lists only rewritten ids. **How to apply:** verify each id with `git cat-file -e` and `git merge-base --is-ancestor <id> origin/main` in a `sh` script under SCRATCH.
- The `postgres-integration` job in `.github/workflows/ci.yml` runs `pytest -m integration tests/storage` only, and the main job runs `-m "not integration and not golden"`. An integration-marked Postgres test elsewhere (for example `tests/categorization/test_repository.py`) never runs in CI, so a criterion that needs it stays unchecked. **How to apply:** read the job path before checking a "runs in CI" criterion.
- Evidence filename stamps are clock reads (`date -u +%Y-%m-%dT%H-%M`), never a guess; a guessed future stamp must be renamed with its `Timestamp:` field.
- `gh run view --json jobs` hung past the 120 s Bash timeout and moved the call to the background; use `timeout 90 gh ...` and `gh pr checks <n>` for the check list. Do not list the session tasks directory (hundreds of files).
- A regex written in a heredoc Python helper loses backslashes through the tool layer; build character classes with `chr(92)`. A `[^...\s]` class written as `BS + BS + "s"` excludes the letter s, which truncates names.
- Privacy content scans over feature folders: print counts and placeholder tokens only, never the matched segment of a real host path.
