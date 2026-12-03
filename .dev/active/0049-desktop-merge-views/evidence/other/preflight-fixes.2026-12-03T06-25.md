# Preflight Fixes

Timestamp: 2026-12-03T06-25
Plan: .dev/active/0049-desktop-merge-views/plan.2026-12-03T01-04.md

## Fix 1

- Location: [P3-T5]
- Defect class: citation correction (template source)
- Change: the template source now cites the assets that the MCP tool `resolve_policy_audit_template_asset` resolves for the selectors `template`, `code-review-template`, and `feature-audit-template`, as `.claude/skills/feature-review-workflow/SKILL.md` `### Review artifact templates` and `.claude/skills/policy-audit-template-usage/SKILL.md` `## Template Source` state. The orchestrator still stages them under `SCRATCH/templates/`, because the executor has no access to that tool. `.claude/skills/review-feature/SKILL.md` defines no checklist content, so it is not cited as a template source.

## Fix 2

- Location: `## Execution Order and Upstream Contracts` and `## Stop Conditions`
- Defect class: precondition placement (no task added, removed, or reordered)
- Change: the presence of the three staged templates under `SCRATCH/templates/` is now a pre-[P0-T1] `BLOCKED` condition, and the matching mid-execution stop condition at [P3-T5] is removed. The executor therefore does not stop in the final phase over an input that can be checked before execution starts.

## Fix 3

- Location: [P3-T4] acceptance
- Defect class: scope-check path set (preparation record)
- Change: the scope acceptance now excludes the preparation move of `.dev/potential/2026-12-03-desktop-merge-views.md` to `.dev/potential/promoted/2026-12-03-desktop-merge-views.md`. The move is part of the feature's preparation and is not a feature change. If the preparation commit lands after `BASE`, the diff from `BASE` includes that move, and the condition as written could not be met.
