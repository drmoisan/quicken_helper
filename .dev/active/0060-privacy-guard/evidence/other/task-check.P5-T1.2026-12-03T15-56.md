# task-check.P5-T1

Timestamp: 2026-12-03T15-56
Command: python SCRATCH/issue-60-linehash.py (index blobs read through GitRepositoryReader; lines split with rules.split_lines; hashes with rules.line_sha256); load_baseline of config/privacy-baseline.json with the manifest keys
EXIT_CODE: 0
Output Summary: Files: config/privacy-baseline.json (created). Test selection: no selected tests (data file; loaded by the one-off script).
Result: three PRV001 entries at .claude/settings.json line 80 and .claude/skills/cleanup-merged-worktrees/SKILL.md lines 524 and 534; each line yields PRV001 when scanned; load_baseline returns 3 entries; each entry has exactly the five keys path, line, rule, line_sha256, action, so no matched value is stored.

## Output (p5t1-linehash, last 4 lines, sanitized)

```text
.claude/settings.json 80 fd122774fbb76c2998e275f57da0ac1a1412e60d4b5a0f74568c21b1bdd90e80 rules-on-line: PRV001
.claude/skills/cleanup-merged-worktrees/SKILL.md 524 d8bbff4180f205f0d315e5a7d8523ec84d6463c91046d21dbb2ee654c6c19991 rules-on-line: PRV001
.claude/skills/cleanup-merged-worktrees/SKILL.md 534 336c5a5016b293682908499572a0cd2c808d27ccc0d6c30443a948039471206f rules-on-line: PRV001
load_baseline entries: 3 keys per entry: [5]
```
