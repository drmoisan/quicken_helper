# Task check [P1-T4]

Timestamp: 2026-12-04T22-45
Command: grep -c 'settings file is invalid' FEATURE/spec.md; grep -c 'source(self)' FEATURE/spec.md; git diff -U0 HEAD -- FEATURE/spec.md | grep -c '^[-+]- \['
EXIT_CODE: 0
Output Summary:
- Changed file: `.dev/active/0063-storage-settings-foundation/spec.md` (the `store.py` bullet of `### quicken_helper/settings/`, `### Settings` under `## Behavior`, the `invalidate()` bullet of `### quicken_helper/storage/selection.py`, and the `unavailable` row of the `## Data & State` storage-state table).
- Selection: no selected tests (`spec.md` has no test reader).
- `settings file is invalid`: 2 matching lines (3 occurrences); `source(self)`: 1 match; changed acceptance-criterion checkbox lines: 0.
