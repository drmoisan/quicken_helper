---
name: tk-replacement-and-file-size
description: Tk GUI is retired by epic gui-modernization child 6 (issue #50); the owner-approved file-size baseline entries for merge_tab.py and test_merge_tab.py are removed in that child
metadata:
  type: project
---

The repository owner decided to replace the Tk interface (2026-12-02, issue #22) with React + Electron + a Python sidecar (epic gui-modernization, #44). `config/file-size-baseline.json` holds owner-approved entries for `quicken_helper/gui_viewers/merge_tab.py` and `tests/gui_viewers/test_merge_tab.py` (an earlier note said no baseline existed; that changed). Issue #50 (2026-12-03 spec) deletes `gui_viewers/` and removes both entries, leaving an empty `files` map.

**Why:** the epic forbids editing the Tk files until the retirement child, then deletes them.

**How to apply:** specs before #50 merges must not edit those Tk files except to delete them; do not add new baseline entries. After #50 merges, `gui_viewers` should not exist — treat any reference to it as stale. Related: [[numeric-evidence-repo-scope]].
