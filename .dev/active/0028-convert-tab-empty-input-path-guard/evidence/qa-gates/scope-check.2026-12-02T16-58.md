# Scope check (AC-7, local part)

Timestamp: 2026-12-02T16-58
Command: sh SCRATCH/issue-28-scope-check.sh
EXIT_CODE: 0
Output Summary: The union of the diff name list and the porcelain status over quicken_helper, tests, and .push-down-manifest.json is exactly quicken_helper/gui_viewers/convert_tab.py and tests/gui_viewers/test_convert_tab.py. .push-down-manifest.json is absent. Deviation (non-blocking): the repository has no origin/main ref (the default branch is master), so the script's fallback derived the merge base from origin/master and HEAD.

Diff name list:
- quicken_helper/gui_viewers/convert_tab.py
- tests/gui_viewers/test_convert_tab.py

Porcelain status:
- M quicken_helper/gui_viewers/convert_tab.py
- M tests/gui_viewers/test_convert_tab.py
