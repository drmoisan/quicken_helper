---
name: preflight-coverage-compare
description: Per-file "percent must not drop" compare rules fail when a plan deletes fully covered code; repo has no Python plan-validator CLI
metadata:
  type: project
---

A per-file coverage compare that fails when a modified file's line or branch percentage drops below the Phase 0 value is unsatisfiable when the plan deletes fully covered code (issue 34: removing `emit_qif_transactions` lowers `match_excel.py` from 62/64 to 56/58 branches; removing the covered `mex is None` guard lowers `category_popout.py` from 15/16 to 13/14). A rule that fails an unmodified file on any count difference also fails on coverage increases.

**Why:** percentages are ratios; deleting covered statements raises the weight of the remaining misses.
**How to apply:** at preflight, check each deletion task against the plan's compare rule using `artifacts/python/coverage.json` missing lines; flag as substantive unless the rule is per-line or the drop is a named expected deviation.

This repository has no `scripts/dev_tools/validate_orchestration_artifacts.py`; plan validation uses the MCP tool only.
