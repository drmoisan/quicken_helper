---
name: preparation-resume-traps
description: Hook traps seen when resuming a preparation-mode epic child in a sibling worktree (merge gate on shell variables, delegation_receipts key set, planner citation paths).
metadata:
  type: project
---

Traps observed on issue #70 (all-in-one-helper epic, 2026-12-03):

- `git -C $W merge --ff-only ...` is denied by the epic merge gate (`EPIC_FAST_MERGE_NOT_VERIFIED: stage T`) because a shell-variable `-C` value cannot be resolved; the same command with a literal absolute path is allowed.
- The stop hook rejects any extra key inside `delegation_receipts` (`unsupported key`); keep bookkeeping such as preflight round history at the top level.
- This repository has no `scripts/dev_tools/` validators and no `.dev/templates/policy_audit/`; resolve model routing from `config/orchestration-routing.json` and let plans stage audit templates under SCRATCH.

- Owner-directive pass-down (#63, 2026-12-04): the PreToolUse hook denies a delegation unless the relay block lists every directive selected for the item (OD-11 and OD-12 both), even when only one is being used; each worker then writes its own decision file and may mark unused directives `refused`. The checkpoint `owner_directive_records` entry written by the orchestrator is the binding record.

**Why:** each cost a stop-hook block or a denied command during the resume.
**How to apply:** use literal paths in git commands, keep `delegation_receipts` to `agents` and `promotion`, and expect the planner hook to reject `CITATION:` paths without a `/`.
