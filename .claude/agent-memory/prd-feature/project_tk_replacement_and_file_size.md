---
name: tk-replacement-and-file-size
description: Owner decided to replace the Tk GUI; test_merge_tab.py/merge_tab.py (>800 lines) stay unmodified and no file-size baseline is authored
metadata:
  type: project
---

The repository owner has decided to replace the Tk interface (recorded 2026-12-02, issue #22). `tests/gui_viewers/test_merge_tab.py` and `quicken_helper/gui_viewers/merge_tab.py` exceed 800 lines and are deliberately left unmodified; `config/file-size-baseline.json` is not authored because added entries are a blocking review finding.

**Why:** a baseline entry cannot be remediated except by removal, and the GUI is slated for replacement, so `tmp_path` cleanup of `test_merge_tab.py` is deferred.

**How to apply:** in specs, scope unit-test policy work to non-GUI tests; any spec that touches either file must require it to end at 800 lines or fewer. Avoid acceptance criteria that author file-size baseline entries.
