---
name: epic-run
description: Execute a previously prepared epic by resolving its committed kickoff artifact and delegating it to the Codex epic-orchestrator agent.
---

# Epic Run Skill

Use this skill only from the root session. The root session must resolve the committed kickoff
artifact and delegate its invocation prompt to the project custom agent `epic-orchestrator`.
The root-invocation hook records the authorization receipt consumed when that agent starts.

Use the epic slug or path supplied in the invoking user request.

## Procedure

1. Resolve a bare slug to `.dev/epics/<epic-slug>/`; resolve a supplied path to its
   containing epic home.
2. Require `.dev/epics/<epic-slug>/epic-kickoff.md`.
   - If it is absent, stop before delegation. Direct the user to run `epic-plan` first or, for a
     manually authored epic, invoke `epic-orchestrate <manifest-path>`.
3. Validate the kickoff's `## Invocation Prompt`, manifest reference, integration branch,
   per-feature plan paths, preflight evidence, and current Git state. Derive optional missing
   hashes from Git; fail closed on actual drift.
   Invoke `validate_orchestration_artifacts` for `epic-planner-state` with
   `require_ready_for_execution: true`, `require_codex_topology: true`,
   `require_codex_model_routing: true`, and the explicit workspace root. Do not delegate until
   that canonical repository-aware gate succeeds.
4. Delegate the invocation prompt to `epic-orchestrator` and apply `epic-orchestrate`.
5. Reuse the existing integration branch. Every child resumes at atomic execution from its
   committed plan path. Do not repeat promotion, research, feature documents, planning, or
   preflight.
6. If `artifacts/orchestration/epic-orchestrator-state.json` already tracks this epic, resume from
   its durable `next_step` instead of restarting.
7. Worktree children must be launched through `.codex/scripts/launch-epic-child-wave.ps1`; do
   not replace the launcher with native `spawn_agent`.
8. Copy the validated planner checkpoint's `max_parallel_features` into the epic-orchestrator
   checkpoint before constructing the first execution launch specification.

Wave scheduling, fan-in, worktree cleanup, `epic-status.md`, final PR creation, CI validation,
and completion are governed entirely by `epic-orchestrate`. A child merge into the integration
branch requires a green `CI` run on the child head SHA; see `Epic-child CI verification (issue
#1130)` under `## Fan-In and Conflict Handling` in that skill.

An early dependent start (manifest field `early_start_on`) is governed by
`## Early Dependent Starts (early_start)` of the `epic-orchestrate` skill; a manifest without that
field runs exactly as described above. A cross-epic dependency (manifest key `cross_epic_depends_on`)
is governed by `## Cross-Epic Dependencies (cross_epic_depends_on)` of the same skill, and a run
halted with `blocked_reason: "external_dependency"` resumes by running this skill again on the
same epic slug.

Child CI opt-out (issue #1233): under `child_ci: integration_only` the per-child green-`CI`
requirement is replaced by verified local final-QC evidence and a current concurrent review, as
the `Child CI opt-out (issue #1233)` paragraphs of `## Fan-In and Conflict Handling` in the
`epic-orchestrate` skill state, and the final integration PR into `main` still requires a green
`CI` run.

Fast mode (issue #1246): the invoking request supplies exactly `<epic-slug>` and an optional
`--fast`, in either order; any other token that begins with `--` is a usage stop before
delegation. The effective fast-mode value is on when the manifest records `fast_mode: true` or the
request carries `--fast`; `--fast` on a manifest that records `fast_mode: false` turns it on, and
the epic checkpoint then records `fast_mode_source: "argument"` (otherwise `"manifest"` or
`"default"`). There is no `--no-fast`. On a resume, an effective value that differs from the value
the epic checkpoint records after any child has launched stops with a synthetic Blocking finding,
so the toggle never changes mid-run. Under fast mode each child delegation carries the kickoff
line `Fast mode: true.` directly after `Child CI: integration_only.`, and the `Fast mode (issue
#1246)` units of the `epic-orchestrate` skill govern the direct child merge.
