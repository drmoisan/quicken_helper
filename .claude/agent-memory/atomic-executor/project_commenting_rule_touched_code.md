---
name: commenting-rule-touched-code
description: Self-review flags missing docstrings/intent comments in pre-existing helpers and loops of functions the branch edits; fix during the edit task, not after final QA
metadata:
  type: project
---

When a task edits a line inside an existing function, the self-review walk ([P4-T6]-style task) treats that function's nested helpers and loops as touched code under `.claude/rules/self-explanatory-code-commenting.md` (docstrings on every helper, intent comment above every loop). Legacy code here often lacks them (for example `apply_to_excel` nested helpers, `nonmatch_reason` loop).

**Why:** In issue #38 the gap was found only at self-review, which forced a restart of the final QA loop from the static stage and a second set of final-QC artifacts.

**How to apply:** In the implementation task, add the missing docstrings and intent comments to every function the diff touches before running its task check, so the final QA loop runs once. Related: [[bash-gate-and-fixture-naming]].
