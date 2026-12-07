# Status page check (P1-T1, P1-T2)

Timestamp: 2026-12-07T13-12
Command: `git log --merges origin/main`; `git cat-file -e <id>^{commit}`; `git merge-base --is-ancestor <id> origin/main`; `git rev-parse <id>^{tree}` (old and rewritten id pairs); `gh pr view <n> --json state,mergedAt,mergeCommit`; `gh issue list --state all`
EXIT_CODE: 0
Output Summary: all-in-one-helper page: 8 child merge commits and the pull request 71 merge commit exist and are ancestors of `origin/main`; 5 pre-rewrite commit ids in event lines replaced; "Not opened" corrected to pull request 71 merged. gui-modernization page: 7 pre-rewrite ids (6 pull request merge commits and the pull request 57 merge) replaced with ancestor ids of equal tree. Both pages agree with the merged state.

History note: the repository history was rewritten twice (author-email rewrite on 2026-12-04; commit-message rewrite of the epic 62 integration branch on 2026-12-06). A pre-rewrite id can exist locally and not be an ancestor of `origin/main`. Old and rewritten ids were paired by identical tree.

## Section 1: `.dev/epics/all-in-one-helper/epic-status.md` (P1-T1)

Merge commits on `origin/main` (from `git log --merges`), all verified: exist, ancestor of `origin/main`.

| Feature | Recorded merge commit | Exists | Ancestor of origin/main | Status stated |
|---|---|---|---|---|
| 63 | 365104b90abe | yes | yes | merged |
| 64 | 1623e43432a3 | yes | yes | merged |
| 67 | 9d3dfead88cb | yes | yes | merged |
| 65 | 21cc1eb4aa3c | yes | yes | merged |
| 66 | bea146f9b65d | yes | yes | merged |
| 69 | 4bfe6eb9caa7 | yes | yes | merged |
| 68 | 7a60f7d0de33 | yes | yes | merged |
| 70 | 6d5f40c49b61 | yes | yes | merged |
| Integration pull request 71 | b363c6d65a80 | yes | yes | merged 2026-12-06T05:17:32Z (`gh pr view 71`: MERGED, base `main`, head 49fba67) |

Order: the table is ordered by wave. First-parent merge order on `origin/main` is 63, 67, 64, 66, 65, 68, 69, 70, which agrees with each `merge_confirmed_at` value; no correction.

Corrections made (this file only):

| Location | Before | After | Reason |
|---|---|---|---|
| Event line, child 70 | merged at 4707f99 (direct merge of 6b2e75b) | merged at 6d5f40c (direct merge of 2d4857a) | 4707f99 and 6b2e75b exist but are not ancestors of `origin/main`; 4707f99 has the same tree as 6d5f40c, and 2d4857a is the second parent of 6d5f40c |
| Event line, child 69 | merged at ed12221 (direct merge of e0f69c6) | merged at 4bfe6eb (direct merge of 41d5586) | same reason; trees equal |
| Event line, child 68 | merged at 337f4eb (direct merge of bdd38b8) | merged at 7a60f7d (direct merge of 47eb5eb) | same reason; trees equal |
| Event line, child 65 | merged at 03a3d8f (direct merge of a67b328) | merged at 21cc1eb (direct merge of 43d7a94) | same reason; trees equal |
| Event line, child 64 | merged at 23b63ff | merged at 1623e43 (direct merge of bec0579) | 23b63ff is a pre-rewrite branch head, not a merge commit, and not an ancestor |
| Section `## Final Integration Pull Request` | Not opened. | Pull request 71 merged (merge commit b363c6d, 2026-12-06T05:17:32Z) after green `CI` run 47612043001 at head 49fba67; eight children merged by fast mode direct merges with no child pull request; history-rewrite note | the first line of the page and `gh pr view 71` state the pull request was merged |

Event lines that cite branch heads or resume points (for example 8e7f623, fb2680b, 1056fe6) are historical records of a branch state, not merge commit ids; they were left unchanged and the added history note says they can predate a rewrite.

Child issues 63 to 70 are CLOSED (`gh issue list --state all`); the epic issue 62 is still OPEN, and the page states no closed state for it.

## Section 2: `.dev/epics/gui-modernization/epic-status.md` (P1-T2)

The file is untracked in this worktree. The merge of pull request 57 on `origin/main` (70a25592d922) is the reference for the integration merge.

| Pull request | Recorded merge commit (before) | Rewritten id on origin/main (after) | Ancestor | Tree equal | `gh pr view` |
|---|---|---|---|---|---|
| 51 (feature 45) | dc209890a214 | 9246221eb379 | yes (after) / no (before) | yes | MERGED into the integration branch |
| 52 (feature 47) | 9168b6d15f64 | 3b56d45f6a22 | yes / no | yes | MERGED |
| 53 (feature 46) | 5dc649be2ba8 | 58e628c29876 | yes / no | yes | MERGED |
| 54 (feature 48) | 593e748bd8f5 | 5b89f0d96b81 | yes / no | yes | MERGED |
| 55 (feature 49) | 2afadf2ba22c | 256e340614113 | yes / no | yes | MERGED |
| 56 (feature 50) | ca1e481f0c27 | 6c5a986941a1 | yes / no | yes | MERGED |
| 57 (integration into main) | a5ae25e3a8d3 | 70a25592d922 | yes / no | yes | MERGED 2026-12-03T13:14:39Z |

Corrections made (this file only): the seven merge commit ids above replaced with the rewritten ids (full 40-character ids in the table and the header line); the header line "CI success on ca1e481" now names 6c5a986 (the rewritten id of the same tree); one line added that states the history rewrite and that each recorded id equals its pre-rewrite id by tree. Statuses already agreed with the merged state: pull requests 51 to 57 MERGED; issues 44 to 50 CLOSED. The table's `merge_status` values (`worktree_removed` and `merged`) and the pull request numbers were not changed.

Final id check: every 40-character id in both pages was confirmed an ancestor of `origin/main` with `git merge-base --is-ancestor` (the eight child merge commits in the first page, the seven ids in the second page by the table above).
