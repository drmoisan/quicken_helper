---
name: poetry-argv-and-module-size
description: poetry run drops everything after the first newline in an argument; plan size targets of 500 lines per Python module are unreachable with this repo's docstring rule
metadata:
  type: project
---

- `poetry run python script.py --summary "line1<newline>line2"` delivers only `line1` to Python on this Windows host. Evidence writers that take multi-line arguments must run the project interpreter directly (`.venv/Scripts/python.exe`). Found in issue #60 after a dozen artifacts had truncated `Output Summary:` blocks and had to be rewritten.
- With the mandatory Google-style docstrings and intent comments (`self-explanatory-code-commenting.md`), a Python module of about 30 small functions and its constants runs to roughly 700 lines after Black. Issue #60 planned PRV001 to PRV012 plus four scan functions in one `rules.py` under 500 lines; it reached 713 and execution stopped at that task.

- Issue #60 owner scan: push-down lines baselined for PRV001 also match owner patterns (PRV011), which the spec forbids baselining, so the owner tree scan cannot pass until the push-down source is fixed. At preflight, check whether a baselined line can also trigger a non-baselinable rule.

**Why:** these cost a stop or a rewrite during issue #60 (2026-12-03).
**How to apply:** use the venv interpreter for evidence helpers from the start; at preflight, estimate module size (about 20 lines per documented function) and flag a 500-line target that cannot hold the planned function list. Related: [[packaging-and-hook-pitfalls]].
