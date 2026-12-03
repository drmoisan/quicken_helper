---
name: numeric-evidence-repo-scope
description: prd-feature stop hook flags any spec checkbox line with a determiner plus number plus plural noun ("all four cases") and then requires repo-wide numeric evidence in the research record
metadata:
  type: feedback
---

`.claude/hooks/validate-prd-feature-output.ps1` treats a checkbox line under `## Acceptance Criteria` in spec.md as numeric when it matches a determiner (`all`, `exactly`, `the`, `these`, `those`), then a number word or digit, then a plural noun (for example "all four cases" or "the two modified files"), unless the line cites a `.claude/rules/` path. For such a spec it validates the research record's `## Numeric Derivation Evidence`. `Exhaustive Search Scope` must match `(entire|whole|all|complete) ... (repository|repo|worktree|source tree|tree)`; a scope such as `quicken_helper/**/*.py` fails with "does not declare an exhaustive repository search scope". This happened on issue #38 (2026-12-03), and an incidental "all four cases" in a verification clause was enough to trigger it.

**Why:** the hook cannot tell an incidental phrase from a population claim, and research records are not edited by this agent.

**How to apply:** when the research scope is not repository-wide, run a Grep of the spec's acceptance criteria for `\b(all|exactly|the|these|those)\s+(\d+|two|three|four|...)\b` before finishing. Use rule-based wording ("every production file added or modified on the branch", "each operation with the value present and absent") in place of counts.
