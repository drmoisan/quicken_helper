# tree-fix-authors

Timestamp: 2026-12-03T15-35
Command: python SCRATCH/issue-60-authors.py; Grep of .dev/ for ^- Author: and ^- Author: repository owner\s*$; git diff --numstat BASE -- <six files>
EXIT_CODE: 0
Output Summary: 6 author lines replaced (1 per file, line 4 of each) with the value 'repository owner'; no value printed.
Grep over .dev/: 44 lines match ^- Author: and 44 match ^- Author: repository owner\s*$ (equal).
git diff --numstat BASE: 1 added, 1 deleted for each of the six files.
Files: .dev/active/0022-harness-baseline-integration/issue.md, .dev/active/0024-ci-upgrade-and-dependabot/issue.md, .dev/active/0028-convert-tab-empty-input-path-guard/issue.md, .dev/potential/promoted/2026-12-02-harness-baseline-integration.md, .dev/potential/promoted/2026-12-02-ci-upgrade-and-dependabot.md, .dev/potential/promoted/2026-12-02-convert-tab-empty-input-path-guard.md
