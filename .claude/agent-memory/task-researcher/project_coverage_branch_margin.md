---
name: coverage-branch-margin
description: quicken_helper coverage floors are 85% line / 75% branch since issue #32 (2026-12-02); the binding gate is per modified file, and core_util.py had the smallest margin
metadata:
  type: project
---

Issue #32 (merged 2026-12-02) raised the CLAUDE.md floors from 64%/44% to 85% line / 75% branch. Its final run measured 4021/4376 lines (91.89%) and 1187/1354 branches (87.67%), so the repo-wide totals have ample headroom. The binding constraint is now the per-file check that feature review applies to every modified production file. At that run, quicken_helper/utilities/core_util.py was the touched-file closest to the floor (132/151 lines, 3 lines of margin); unmodified files below the floors were gui_viewers/scaling.py, utils.py, convert_tab.py, and app.py (branch 1/2).

**Why:** a fix that edits a file near the floor fails review unless its tests land in the same task.

**How to apply:** for every production file a plan will modify, read its `DA:`/`BRDA:` records in `artifacts/python/lcov.info` (backslash paths, `SF:quicken_helper\...`) and project the per-file figures; confirm the lcov totals match the latest final-QA table before relying on them, because totals change with every merge.
