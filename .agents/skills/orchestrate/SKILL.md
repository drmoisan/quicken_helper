---
name: orchestrate
description: Route a repository request through the deterministic orchestration workflow for feature, bug, research, planning, execution, and review handoffs.
---

# Orchestrate Skill

This skill frames root-session intake and deterministic deployment for end-to-end feature or bug delivery.

## Entry-Point Contract

The root session owns the read-only intake, production-file budget estimate, route selection,
and deployment decision. Work inside the applicable language budget remains a single-feature
small route, but implementation is delegated to the complexity-specific typed-engineer profile.
Over-budget, cross-cutting, mixed-language, or unsupported standalone work is deployed to the
complexity-specific `orchestrator-<profile>` agent, which owns checkpoint updates, lifecycle
sequencing, specialist delegation, and completion gating. Epic planning and execution use only
the forced `epic-planner` and `epic-orchestrator` personas through their root skills.

Agent profile selection is operational, not advisory. Do not execute a large standalone route in
the root thread and do not implement a small route in the coordinating thread.

## Prerequisites

Before proceeding, the orchestrator must:

1. Read `AGENTS.md` for repository tone policy and architectural context.
2. Read applicable `.agents/skills/` files for the languages in scope.
3. Read the policy files listed in the compliance reading order section of `AGENTS.md`.
4. Read the `execution-environment` skill (`.agents/skills/execution-environment/SKILL.md`) before delegating any worker. Delegation prompts and plans reference that brief instead of restating tool routes, command-text restrictions, the batch budget, hook context, or CI shape.

## Checkpoint Handling

On every invocation, the main session must:

1. Read `artifacts/orchestration/orchestrator-state.json` to check for existing state.
2. If a valid checkpoint exists with a matching objective, resume from the recorded `next_step`.
3. If no checkpoint exists or the objective is new, begin the orchestration lifecycle from the start.
4. Read `config/orchestration-routing.json` before route selection and copy the
   selected route's required agents, skills, and MCP tools into checkpoint
   state.
5. **Stage timing (issue #1097).**
   - At each transition where the checkpoint `last_updated` is rewritten, read the clock once (never compose a time) and use that reading as `last_updated`, as `ended_at` of the open `stage_timing` entry, and as `started_at` of the entry for the next stage; `attempt` is one more than the number of earlier entries for the same stage.
   - `stage_timing` is a top-level list of `{ stage, attempt, started_at, ended_at }` entries with ISO-8601 UTC strings, and `ended_at` is null while a stage is open. The key is tolerated and unvalidated: no validator reads it.
   - In the last commit before the merge, write the whole list to `FEATURE/evidence/other/stage-timing.<timestamp>.json` as a JSON object with `issue-num` (a string of decimal digits, or an integer of 1 or more; both are read as the same issue) and `stage_timing`, stamped with the UTC write time (`yyyy-MM-ddTHH-mm`); the file sits inside the feature folder, so the commit does not stale a concurrent review, and a re-written file carries a newer stamp, which the report prefers.
   - A portable handoff archives the source checkpoint byte for byte, so the archive keeps `stage_timing`, but the destination projection copies no unknown key and starts without it; the committed evidence file is the record that spans a handoff.
   - Print the report with `scripts/dev-tools/Get-StageTimingReport.ps1`. Figures are wall-clock time and include queueing; they are not agent time. The merge stage is not captured.
   - Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. The stage-timing commit is the last memory commit point before the merge.

## Prepared-State Portable Handoff Intake

Treat a portable prepared-state checkpoint as a resume request, not as a new
orchestration intake. Before delegation:

1. Validate the portable envelope through the published, workspace-explicit
   orchestration authority. Require the repository, workspace, branch lineage,
   issue, feature folder, work mode, scheduler context, capabilities, and exact
   next transition to match the current checkout. Supply the complete
   caller-controlled independent expected context on every call to
   `resolve_orchestration_topology`, `resolve_provider_routing`, and
   `transition_prepared_orchestration`: `expected_repository_id`,
   `expected_workspace_root`, `expected_branch`, `expected_source_head_sha`,
   `allowed_head_relationship`, `expected_issue_number`,
   `expected_feature_folder`, `expected_work_mode`, `expected_plan_path`, and
   `expected_plan_sha256`. Derive each value from the destination checkout and
   the caller's own record. A call that omits a value, or that copies one from
   the envelope under validation, is rejected before any service invocation.
2. Prove the plan from the independently expected repository-relative path and
   raw-byte SHA-256 the caller supplied in `expected_plan_path` and
   `expected_plan_sha256`. Do not search for another plan, rewrite the path,
   follow a symlink outside the repository, substitute a newer plan, or read
   the plan identity from the envelope.
3. Use `transition_prepared_orchestration` as the only authority permitted to
   materialize the provider-native destination checkpoint. A dry run may
   validate and project the destination state but must not archive or replace
   checkpoint bytes.
4. Preserve the ordered completed phases and reject any request to replay one
   of them. Do not rerun promotion, research, feature-document authoring,
   atomic planning, or preflight when the envelope records them as complete.
5. Preserve source-provider model, profile, topology, launch, and receipt data
   as opaque historical evidence. Resolve Codex topology, model routing, and
   launch evidence only for the first new destination delegation after
   materialization; never synthesize Codex receipts for source-provider work.

For an ordinary handoff whose recorded next transition is `atomic_execution`,
resume the exact approved plan through the ordinary Codex atomic-executor path
at `atomic_execution`. Do not invoke a parent scheduler or rediscover lifecycle
work. Any contract, authority, plan, replay, or materialization failure returns
the deterministic blocked result before destination delegation.

## Epic Entry Boundary

This standalone workflow must not invoke `epic-planner` or `epic-orchestrator`. If intake names
an epic manifest, requests epic planning, or requires multi-feature epic execution, stop before
delegation and report exactly `EPIC_ENTRY_REQUIRES_ROOT`. Direct the user to root-session
`epic-plan`, `epic-run`, or `epic-orchestrate` as appropriate. Both epic personas delegate to
ordinary orchestrators; permitting an orchestrator-originated epic invocation would create an
invalid recursive delegation chain. The Codex root-provenance hooks enforce the stronger
root-only policy and use `EPIC_INVOCATION_ORIGIN_BLOCKED` for unauthorized starts.

## Axis 1 Deployment Topology

Apply the deterministic production-file axis before model selection:

- Inside the applicable language budget: use the small route and delegate implementation to
  `python-typed-engineer-<profile>`, `powershell-typed-engineer-<profile>`,
  or `csharp-typed-engineer-<profile>`. The typed-engineer delegation and result must have a
  receipt. TypeScript has no canonical direct-mode budget, so standalone TypeScript work fails
  closed to the large orchestrator topology.
- Outside the applicable budget, cross-cutting, mixed-language, or unsupported: deploy
  `orchestrator-<profile>` and let that agent run the large path.
- Epic planning: deploy the forced `epic-planner` Astra/Ultra persona.
- Prepared or manual epic execution: deploy the forced `epic-orchestrator` Astra/Ultra persona.

Only the production-file limit selects inside versus outside the language topology budget. The
test-file estimate remains in the receipt and governs typed-engineer batching; it does not change
the selected topology. The `<profile>` is produced by the independent C1-C4 resolver after the
topology is known. File count does not choose a model, and complexity does not change the
small/large result.
Persist the deterministic topology resolver output in `codex_topology_receipts[]` before running
the model resolver or spawning the selected logical agent.

## Preparation Mode

A parent prompt containing the literal marker `Preparation mode: true` selects only
`route_id: preparation`. This route is the planning phase of `epic-plan`, not a reduced execution
route.

- Copy the exact required agents, skills, and MCP tools from the central `preparation` route.
- Perform promotion through the MCP surface, research, `spec.md`, `user-story.md`, atomic
  planning, and atomic-executor preflight only.
- Run single-pass preflight against the same plan path (`### Single-Pass Preflight` in
  `atomic-plan-contract`): trivial defects are fixed in place, the plan returns to the planner at
  most once with the full `PREFLIGHT-DEFECT:` list, and a second substantive result halts with
  `blocked_reason: "validator_failed"`. The preflight directive goes in the delegation prompt,
  never in the plan file.
- Commit the prepared feature folder and approved plan to the worktree branch.
- Memory commit: run the sequence of `## Agent Memory Commit Points` for this commit. The preparation commit carries the memory written during research, spec, plan, and preflight fixes.
- Stop with `completed_steps` containing `S3_promotion` and `S4_atomic_planning`,
  `next_step: "S5_atomic_execution"`, all execution-through-CI step statuses exactly
  `not-applicable`, and `blocked_reason: "none"`.
- Do not edit production code, execute the plan, author or edit a PR, run feature review, monitor
  CI, set `next_step: "complete"`, record `S12_complete`, or claim feature completion.
- Premise-falsified halt: use `blocked_reason: "premise_falsified"` when every delegation and
  validator succeeded but evidence gathered during execution falsified the plan's premise. Still
  record the evidence path in free-form checkpoint keys; `blocked_reason` carries only the
  classification. The preparation terminal checkpoint above still sets `blocked_reason: "none"`.
  The full `blocked_reason` vocabulary and its partition are in `.claude/rules/orchestrator-state.md`.

Only the literal JSON Boolean `false` in the route configuration disables the CI requirement.
Missing, malformed, string-valued, or unknown route data fails closed. The preparation mutation
hook is a deterrent; the MCP completion validator is authoritative.

## Agent Memory Commit Points

Agent memory notes under `.claude/agent-memory/` are committed by the orchestrator at each commit point in the table below (issue #1273). Workers do not commit memory; the orchestrator issues every `git add` and every commit.

Commit point sequence:

1. Run `pwsh -NoProfile -File .claude/lib/agent-memory/Invoke-AgentMemoryCommitCheck.ps1 -WorktreeRoot <worktree>` for the worktree being committed.
2. Ignored mode: when the check returns `mode: ignored` with empty `paths`, record "ignored, nothing to commit" and continue.
3. Tracked mode: the check lists the changed and untracked paths under `.claude/agent-memory/`, validates `config/agent-memory.json` and its pattern file when present, and scans the listed files before anything is staged. It never stages.
4. On exit 0, issue `git add -- <paths>` with exactly the listed paths and include them in the stage commit.
5. On a privacy finding (exit 3, `AGENT_MEMORY_PRIVACY_FINDING:`), an invalid configuration (exit 2, `AGENT_MEMORY_PRIVACY_CONFIG_INVALID:`), or a failed check (exit 1, `AGENT_MEMORY_CHECK_FAILED:`), stage nothing for that commit point and halt under the existing halt procedure.

| Stage | Preparation mode | Execution mode |
|---|---|---|
| Research, spec, plan, and preflight fixes | Memory paths added to the post-preflight preparation commit | Memory paths added to the runtime-tier evidence commit before planning |
| Task execution | Not applicable | The pre-review commit, with the checked path list in place of implicit `git add -A` inclusion |
| Review records | Not applicable | The review-records commit |
| Remediation | Not applicable | The pre-R4 commit |
| Before merge | Not applicable | The stage-timing commit |
| Halt (any `blocked_reason`) | Commit before stopping | Commit before stopping |

Remediation candidate rule: a pre-R4 change set that holds only `.claude/agent-memory/` paths is not a remediation candidate. The cycle records `candidate_applied: false` and consumes no attempt number.

Trunk rule: a standalone main session on the trunk never commits memory to `main`. It commits memory through the `documentationandmemories` consolidation branch, in the consolidation worktree of the `cleanup-merged-worktrees` skill.

The stop hook `validate-agent-memory-committed.ps1` blocks a coordinator's completion while agent memory is uncommitted in its worktree.

## Codex Model Deployment

The deterministic size route selects topology. The independent C1-C4 assessment selects the
checked-in Codex deployment agent. Before every delegation:

1. Resolve and persist the topology receipt from languages, file counts, context, and route
   markers before selecting the logical agent.
2. Record the phase assessment, deterministic floor, signals, rationale, execution context, and
   monotonic orchestration complexity ceiling.
3. Resolve and persist the provider-aware model-routing receipt with logical and deployment agents,
   model, reasoning effort, and C3 overlay fields.
4. Spawn the exact deployment agent recorded in the receipts.
5. Require the `SubagentStart` model attestation to match the receipt before accepting mutation
   or completion.

C3 defaults to Sol/High when it is the standalone orchestration ceiling. It elevates to
Astra/High only for epic preparation/execution children or when a C4 sibling sets the ceiling to
C4. If the required model/profile is unavailable, record `model_unavailable` and stop without a
silent fallback.

## Read-Only Intake and Route Selection Gate

Before any lifecycle MCP call, the main session must complete a read-only scope
assessment. This gate is the read-only scope assessment for orchestration
intake. It includes policy reads, checkpoint reads, route config reads,
objective and scope assessment, language/file assessment, route selection, and
route metadata persistence.

The route-selection gate must be complete before calling any of:

- `new_potential_entry`
- `new_potential_bug_entry`
- `potential_to_issue`
- `new_active_feature_folder`

Until this gate is complete, the main session may read repository files and
checkpoint state, but must not create lifecycle entries, promote issues, create
active feature folders, edit implementation files, run formatters or tests,
stage files, commit files, or delegate implementation.

## Route-Derived Work Mode

The main session must derive `${work-mode}` from the selected route before
lifecycle automation starts:

- small route -> `minor-audit`
- large feature route -> `full-feature`
- large bug route -> `full-bug`

The selected `route_id`, exact route metadata, and derived `${work-mode}` must
be persisted in `artifacts/orchestration/orchestrator-state.json` before any
lifecycle MCP call or implementation action. Route metadata must include the
selected route's `required_agents`, `required_skills`, and
`required_mcp_tools` copied from `config/orchestration-routing.json`.

## Lifecycle Branch Sequencing

After route metadata is persisted and before potential entry creation, the main
session must create or verify a slug-only pre-issue branch:

- `${pre-issue-branch}`: `${promotion-type}/${short-name}`

The pre-issue branch must be derived only from `${promotion-type}` and
`${short-name}` because no numeric issue number exists yet. The main session
must create or verify this branch before calling `new_potential_entry` or
`new_potential_bug_entry`.

After potential entry creation, `potential_to_issue` must return a numeric
`${issue-num}` before the main session renames the branch to the final issue
branch:

- `${final-branch}`: `${promotion-type}/${short-name}-${issue-num}`

The branch rename to `${final-branch}` must complete before calling
`new_active_feature_folder`.

## Pre-Implementation Gate

The pre-implementation gate must pass before any edits, formatters, tests,
staging, commits, or implementation delegation. This gate covers edits, formatters, tests, staging, commits, and implementation delegation. The main session must verify and persist all of the following before implementation can begin:

- checkpoint route metadata is present and matches the selected route;
- selected `${work-mode}` is present and matches the selected route;
- lifecycle readiness is complete for the selected path;
- branch state records `${pre-issue-branch}`, `${final-branch}`, and branch
  rename status where lifecycle setup is required;
- required MCP receipts exist for completed lifecycle operations.

If any required item is missing, implementation is blocked until the checkpoint
and lifecycle state are corrected.

Merged-feature follow-ups (issue #1141): a docs or evidence follow-up on an epic
child that has already merged is made in the integration worktree on the
integration branch, through the merged-feature follow-up allowance described in
the epic-orchestrate skill. Agents never hand-author a readiness checkpoint to
pass the gate. A standalone merged feature takes a document or evidence follow-up
through the records route (issue #1296) of the feature-promotion-lifecycle skill
(`## Committing Promotion Records`), and takes anything else through a new
orchestrated run.

Runner mentions and bookkeeping staging (issue #1160): the gate classifies a
test-runner, formatter, linter, or staging word only when it is invoked, so a
word that is only an operand of a search, process, lookup, or output command
(for example `ps aux | grep pytest` or `git log --grep pytest`) is not
classified. Without a ready checkpoint, the gate allows a `git add` or
`git commit` whose paths all lie under the issue #539 bookkeeping trees or the
declared `bookkeeping_roots`, when at least one path lies under a declared
root. The default declared root is `.claude/agent-memory/`; a repository opts
out by committing `config/preimplementation-gate.json` with
`{"schema_version": 1, "bookkeeping_roots": []}`, and an invalid file adds
`BOOKKEEPING_CONFIG_INVALID` to the deny text. Commit agent memory with
`git commit -m <msg> -- <paths>`, or with a pathless commit when the staged
index holds only bookkeeping paths.

Release-commit allowance (issue #1201): without a ready checkpoint, the gate
also allows a release version bump that the repository declares in
`.claude/release-commit-allowance.json` (schema version 1: `allowances`
entries with `id`, `branch_patterns`, and `allowed_paths`). On a branch that
matches a pattern, `git add <allowed paths>` and `git commit -m '<message>'`
(or `-F <file>`) are allowed when one allowance lists every added and staged
path. Any other form is denied with one `RELEASE_ALLOWANCE_*` code appended
to the deny text, and an absent file leaves the deny text unchanged. The file
is destination-owned: push-down never writes it and this repository commits
none. Quote a commit message in single quotes or pass it with `-F <file>`,
because `$`, a backtick, or a backslash is not modelled.

## Plan-Path Resolution Gate

After active feature folder creation and before any planning delegation, the
main session must resolve `${plan-path}` from the active feature folder:

1. Enumerate existing `${feature-folder}/plan*.md` files in deterministic
   filename order.
2. If one or more files exist, persist `${plan-path}` as the first existing
   file and require every planner and executor handoff to use that exact path.
3. If no `plan*.md` file exists, create exactly one canonical target path using
   the repository's feature-folder plan naming convention, persist that path,
   and reuse it for all revisions.
4. Do not default to `${feature-folder}/plan.md` when a timestamped scaffolded
   plan already exists.
5. If checkpoint state names a different plan path than the resolved existing
   plan file, correct the checkpoint before planner delegation. Do not create a
   second plan artifact to satisfy an incorrect checkpoint value.

## Pre-Implementation Violation Handling

If an implementation action is attempted before a required orchestration gate
passes, the main session must stop implementation and persist a blocked
checkpoint state. The required checkpoint outcome is blocked checkpoint state.
The checkpoint or companion artifact must record:

- violated gate name;
- attempted action;
- known mutated files, if any;
- corrective next step;
- current route metadata, lifecycle, branch, and MCP receipt state.

After a pre-implementation gate violation, the main session must not continue
implementation. It may only record the violation, restore or reconcile state
when policy permits, and resume from the corrective orchestration step.

## Hard Enforcement Boundary

The hard completion boundary for Codex orchestration is the deterministic
orchestrator-state validator exposed through the `drm-harness` MCP server, not
a Codex lifecycle hook. Before any DONE transition, PR creation gate, or final
completion report, the orchestrator must validate the canonical checkpoint with
`validate_orchestration_artifacts` on the `drm-harness` MCP server using
`artifact_type: "orchestrator-state"`,
`artifact_path: "artifacts/orchestration/orchestrator-state.json"`, and
`require_complete: true`.

There is no fallback. If the MCP server or validation tool is unavailable, or
if validation fails, the orchestrator must update blocked state and stop rather
than reporting completion.

No CI workflow performs this validation. The `artifacts/` directory is gitignored,
so the orchestrator-state checkpoint is never present in a CI checkout; a prior
CI gate (`validate-orchestrator-state.yml`) that attempted this check was a
structural no-op for that reason and has been removed. The MCP-server-based
validation described above is this ecosystem's enforcement mechanism for the
orchestrator-state checkpoint.

Completion validation requires the checkpoint to prove mandatory handoffs and
skill use. The checkpoint must include:

- `route_id`: the selected route key from `config/orchestration-routing.json`
- `required_agents`: exactly the selected route's `required_agents`
- `required_skills`: exactly the selected route's `required_skills`
- `required_mcp_tools`: exactly the selected route's `required_mcp_tools`
- `delegation_receipts`: one receipt for each required agent
- `skill_receipts`: one required receipt for each required skill, with evidence
- `mcp_call_receipts`: one successful receipt for each required MCP tool unless a valid `issue_adoption` record waives it
- `local_execution_overrides`: an empty list at completion
- `delegation_bypasses`: an empty list at completion
- `lifecycle_operations`: any lifecycle operation must record `surface: "mcp"`
- `ci_gate`: the CI result object defined in `## CI Green Gate`, with keys `conclusion`, `head_sha`, and `verified_at`
- `pr_gate`: the pull-request object defined in `## CI Green Gate`, with keys `pr_number`, `pr_url`, `head_branch`, and `head_sha`

If any required handoff, skill receipt, MCP receipt, or empty bypass list is
missing, `validate_orchestration_artifacts --require-complete` fails and the
orchestrator must not report DONE.

## Autonomous-Execution Mandate

The orchestrator must achieve all actions agentically with no unrecorded manual
dependency. Every unautomatable requirement must be detected early, resolved by
exactly one of the permitted responses below, and recorded in checkpoint state
under `human_interaction.requirements[]`.

Permitted responses:

- `scope_change`: change scope to remove the manual dependency.
- `exception`: permit an exception only when a runbook exists and its path is
  recorded in `runbook_path`.
- `halt`: halt until further instruction. A `halt` blocks DONE while present.

The checkpoint validator enforces the `human_interaction` invariants. An
unresolved response, invalid response value, `halt`, or exception without an
existing runbook path blocks completion.

## Delegation Model

After reading `artifacts/orchestration/orchestrator-state.json`, the main session delegates work exclusively through configured workers:

- `atomic-planner` — generates phased implementation plans
- `atomic-executor` — executes approved plans task-by-task. Test cadence follows `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill: the full test suite runs only at the `Phase 0 baseline` and in the final QA loop, a task check runs its test selection after each task, and each phase gate runs its unit stage over the union of the test selections of the phase's tasks.
- `feature-reviewer` — produces policy, code, and feature audit artifacts by
  applying the `feature-review` workflow skill
- `task-researcher` — performs deep research and writes findings to the applicable feature-associated `.dev/<feature>/research/` or one-off `.dev/research/` root
- `prd-feature` — produces issue, specification, and user-story artifacts when required by the selected workflow
- `staged-review` — reviews staged changes when a pre-commit review is required
- `epic-review` — reviews epic-level artifacts when the work item is an epic
- `status-updater` — produces status update artifacts when the workflow requires status synchronization
- `python-typed-engineer` — performs delegated Python implementation work
- `powershell-typed-engineer` — performs delegated PowerShell implementation work
- `csharp-typed-engineer` — performs delegated C# implementation work
- `typescript-engineer` — performs delegated TypeScript implementation work
- `commit-steward` — writes commit messages from commit-context artifacts

The orchestrator does not perform deep implementation itself. It coordinates, tracks state, and enforces completion.

An instruction from the repository owner reaches a delegated agent only as defined in the `owner-directives` skill: record it in the checkpoint's `owner_directives` before relaying it (record before relay), and relay only the recorded entries in a fenced `Owner directives:` block.

For a small route, resolve the language-specific generated typed-engineer deployment profile,
delegate all implementation and changed-scope QA to that agent, and persist its routing and
delegation receipts. Direct coordinating-thread implementation is prohibited. For a large route,
the root session must deploy the generated `orchestrator-<profile>` before this delegation model
is applied.

Every worker listed above must exist as a native Codex agent under `.codex/agents/`.
For required delegated steps, missing agent configuration, failed spawn, missing
receipt, or missing required artifact output is a hard block. The orchestrator
must persist blocked state and stop rather than performing that step locally.

Every required skill listed in the selected route must be acknowledged in
`skill_receipts[]` with:

- `skill`
- `required: true`
- `acknowledged_at_phase`
- `evidence`

The evidence value must point to objective evidence: a checkpoint field, MCP
receipt, artifact path, validator output, or test result. A bare narrative
statement is not sufficient.

## Evidence Location Authority

All evidence artifacts produced during orchestration MUST comply with the canonical scheme defined in `.agents/skills/evidence-and-timestamp-conventions/SKILL.md`. Evidence MUST be written to `<FEATURE>/evidence/<kind>/` only.

Permitted `artifacts/`-rooted sub-paths (non-evidence orchestration use only):
- `artifacts/orchestration/` — orchestrator state and checkpoints
- `artifacts/pr_context` — PR context artifacts
- `artifacts/reviews/` — review staging artifacts
- `artifacts/status/` — status update artifacts
- `artifacts/python/` — Python coverage and lcov outputs
- `artifacts/pester/` — Pester coverage outputs
- `artifacts/csharp/` — C# coverage outputs

Research outputs from `task-researcher` are written to `.dev/<feature>/research/` for feature-associated work or `.dev/research/` for one-off work.

All other `artifacts/` sub-paths (e.g., `artifacts/baselines/`, `artifacts/qa/`, `artifacts/coverage/`, `artifacts/evidence/`) are FORBIDDEN for evidence output and will be blocked by the `enforce-evidence-locations.ps1` PreToolUse hook.

## Completion Requirements

The orchestrator must not report completion until:

1. All required artifacts for the selected workflow path are present on disk.
2. All validation gates (toolchain, acceptance criteria, audit artifacts) have passed.
3. The checkpoint file at `artifacts/orchestration/orchestrator-state.json` reflects the completed state.
4. The orchestrator-state validator passes with `--require-complete`.

## Pre-Review Commit

Before delegating to the `feature-reviewer` agent, the orchestrator must:

1. Stage all modified and new files: `git add -A`.
2. Run MCP tool `collect_commit_context` and capture the returned on-disk artifact path.
3. Delegate to `commit_steward` using that commit-context artifact as the authoritative staged-change input.
4. Commit using the generated message: `git commit -m "<generated message>"`.
5. Only after a successful commit may the orchestrator proceed to the
   `feature-reviewer` delegation.

The review subagent compares against a base branch; uncommitted changes are invisible to the diff tool and cannot be audited.

Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. Run it before step 1, so the checked path list, not the implicit `git add -A` inclusion, decides which memory paths the commit carries.

## Post-Review Outcome Evaluation

After each `feature-reviewer` delegation returns:

1. Read the exact terminal status lines from the review result.
2. If the result does not include `REVIEW_STATUS: PASS`, `REVIEW_STATUS: REMEDIATION_REQUIRED`, `REVIEW_STATUS: HALT_NON_REMEDIABLE`, or `REVIEW_STATUS: AWAITING_CI`, stop and record blocked state.
3. When the remediation inputs carry a `Review-Verdict:` line, recompute the verdict from the finding classes (a blocking finding block without a remediability line counts as `autonomous`). A mismatch between the declared and recomputed verdicts is a reviewer contract error: record it under `artifact_errors`, re-request the review once, and halt with `blocked_reason: "delegate_contract_incomplete"` if it persists.
4. Append a `remediation_loop.review_outcomes[]` entry (`verdict` plus one `findings[]` object with `remediability` per blocking finding) for every review, including `PASS`. Each `findings[]` object also records `scope` from the finding's `Finding-Scope:` line when that line is present.
5. If the result is `REVIEW_STATUS: PASS`, advance to the PR creation gate.
6. If the result is `REVIEW_STATUS: REMEDIATION_REQUIRED`, require both `REMEDIATION_INPUTS: <path>` and `REMEDIATION_PLAN: <path>` and then enter the remediation loop with the plan scoped to the `autonomous` findings; non-remediable findings carry forward unchanged.
7. If the result is `REVIEW_STATUS: HALT_NON_REMEDIABLE`, require `REMEDIATION_PLAN: NONE` and halt: set `blocked_reason` to the highest-precedence halt class present, append one `human_interaction.requirements[]` entry with `response: "halt"` for each halt class present (`external_dependency`, `policy_hold`, `human_decision_required`) describing the human action needed, leave `remediation_loop.completed_attempts` unchanged, write no cycle, create no remediation plan, and stop. The precedence is:

   Halt precedence: human_decision_required > policy_hold > external_dependency

   Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. Every halt, whatever its `blocked_reason`, commits memory before stopping.

8. If the result is `REVIEW_STATUS: AWAITING_CI`, require `REMEDIATION_PLAN: NONE` and wait: set `blocked_reason: "awaiting_ci"`, set `next_step` to the step that re-checks (`S7_feature_review` for a review-time wait, `S9_ci_green` for a CI poll timeout), record no `human_interaction.requirements[]` entry for the wait, write no cycle, and create no remediation plan. Poll within the existing bounded CI interval and timeout; when the bound is exhausted, persist and stop. On resume, set `blocked_reason: "none"` and re-run the named step. For a review-time wait, the awaited workflow is named in the finding's `Remediability-Evidence:` line.
9. A CI Green Gate poll timeout is recorded as a finding with `Remediability: awaiting_ci` and follows the wait path; a failed check stays `autonomous` and enters the remediation loop.

## Remediation Loop (R1–R5)

A bounded loop consisting of five steps. The attempt count is `remediation_loop.completed_attempts`, and `remediation_pass` equals `remediation_loop.completed_attempts`. The active cycle number is `completed_attempts + 1`; `remediation_loop.current_cycle` is a record position in `cycles[]`, not a count. A halt or wait verdict never opens a cycle, and every cycle opened from a review records `opened_by_review`, the zero-based index of that `review_outcomes[]` entry.

Cycle accounting: a remediation attempt is complete when R3 execution finished (`execution_status: "complete"`) and the pre-R4 commit recorded a non-empty change set; only then set `candidate_applied: true` on that cycle and increment `completed_attempts`. A cycle that ends without a candidate (execution not started, execution failed, or an empty staged change set) records `candidate_applied: false` and consumes no number. It is followed by at most one re-plan under the same number when the executor output identifies an autonomous plan defect; otherwise reclassify the blocker (typically `external_dependency`) and halt. Two consecutive no-candidate cycles halt with `step6_status: "blocked_remediation_loop_limit"`.

Remediation mode. Each cycle's `remediation-inputs.<timestamp>.md` carries exactly one line `Remediation-Mode: light`, `Remediation-Mode: proportionate`, or `Remediation-Mode: design`. A cycle is proportionate when every `autonomous` finding can be fixed without changing a spec acceptance criterion, a public interface, or the item's file inventory beyond the files already in the branch diff plus their tests and mirrors; otherwise it is design. CI-failure findings are normally proportionate. `Remediation-Mode:` stays orchestrator-owned. The orchestrator writes `Remediation-Mode: light` only when the reviewer wrote `Remediation-Path: light` and every mechanically checkable condition holds: the finding count and classes, a `Finding-Scope: contained` line for each finding, a non-empty `## Light Fix Tasks` section and no other checkbox line, `opened_by_review` set, a prior cycle that was not light, and the detection rule below. Otherwise it writes `Remediation-Mode: proportionate` or `Remediation-Mode: design` by the rule above. It may move a cycle to a heavier mode and never to a lighter one, and CI-failure and merge-conflict cycles are never light. Each new cycle records `remediation_path` as `light` or `full`.

- **Proportionate cycle.** One `atomic-planner` delegation produces a short plan with a `## Pre-Mortem` section and a final self-review task; R2 and R3 then run as one `atomic-executor` delegation that performs single-pass preflight with in-place trivial fixes and executes the plan. Record `preflight: {iterations: 1, final_status: "clear"}` before `execution_status`. A substantive defect stops the run with `BLOCKED at preflight (before [P0-T1])` and no checked task; rewrite the mode line to `Remediation-Mode: design` and continue as a design cycle with one planner revision.
- **Design cycle.** R1 to R5 run as listed below, with R2 under the single-pass preflight and at-most-one-return rule.
- **Light cycle.** The light path is unavailable until an extension release that carries invariant 8 is installed, because `## Hard Enforcement Boundary` requires the installed MCP validator with no fallback, and an installed release without invariant 8 rejects a cycle that records execution without a cleared preflight. Move every such cycle heavier until then. Detection: as the last step before the light execution delegation, record the cycle truthfully (`plan_path` naming the inputs file, `remediation_path: "light"`, `opened_by_review`, `execution_status: "in_progress"`, and no `preflight`) and validate the checkpoint with `validate_orchestration_artifacts`; an error naming that cycle means the route lacks invariant 8, so remove `execution_status`, set `remediation_path: "full"`, rewrite the mode line to `Remediation-Mode: proportionate` or `Remediation-Mode: design`, and continue at R1, after which `plan_path` names the remediation plan. No fix work has run at that point, so the record stays true. With a release that carries invariant 8, the threshold is the reviewer's: at most 3 blocking findings, every one `autonomous` with `Finding-Scope: contained`; no change to a spec acceptance criterion, a public interface, or the file inventory beyond the branch diff plus tests and mirrors; no change to a validator contract, hook decision, or production logic beyond the finding's named location; a review-opened cycle; and a prior cycle that was not light. R1 and R2 do not run. R3 is one `atomic-executor` delegation with the inputs file as its plan and no preflight directive. If the executor stops with `BLOCKED at preflight (before [P0-T1])` before the first checked task, rewrite the mode line to `Remediation-Mode: design`, set `remediation_path: "full"`, remove `execution_status`, and enter the design chain at R1; `plan_path` then names the remediation plan, and no attempt number is consumed. The pre-R4 commit, R4, R5, cycle accounting (`candidate_applied` and `completed_attempts`), and the termination guard are unchanged. The cycle after a light cycle is full. The review's remediation plan target stays, so the saving is the preflight.

- **R1 — Remediation plan of record:** Use the exact `REMEDIATION_PLAN: <path>` returned by the review as the starting plan of record for the loop.
- **R2 — Preflight clearance:** Delegate to `atomic-executor` for precondition validation only (no implementation), with the preflight directive in the delegation prompt. Trivial defects are fixed in place. If the executor returns `PREFLIGHT: REVISIONS REQUIRED`, return to R1 once by re-delegating to `atomic-planner` against the same remediation-plan path with the full `PREFLIGHT-DEFECT:` list; if the following preflight still reports a substantive defect, record `final_status: "blocked_preflight_iteration_limit"` on the cycle and halt. Only after `PREFLIGHT: ALL CLEAR` may the orchestrator advance to R3.
- **R3 — Remediation execution:** Delegate to `atomic-executor` with full execution authorization. Test cadence follows `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill: the full test suite runs only at the `Phase 0 baseline` and in the final QA loop, a task check runs its test selection after each task, and each phase gate runs its unit stage over the union of the test selections of the phase's tasks.
- **Pre-R4 memory commit:** Run the sequence of `## Agent Memory Commit Points` for this commit. A pre-R4 change set that holds only `.claude/agent-memory/` paths is not a remediation candidate.
- **Pre-R4 commit:** Stage all changes (`git add -A`), run MCP tool `collect_commit_context`, delegate to `commit_steward` using the resulting artifact, and commit with the generated message. Advance to R4 only after a successful commit.
- **R4 — Re-audit:** Refresh PR context via MCP tool `collect_pr_context`, then delegate to `feature-reviewer` with the same inputs as the original review (resolved base branch, feature folder, refreshed PR context artifacts, acceptance-criteria source). No scope narrowing. The canonical issue number line must be included.
- **R5 — Loop-exit decision:** Evaluate the re-audit per Post-Review Outcome Evaluation. If it returns `REVIEW_STATUS: PASS`, exit the loop and advance to the PR creation gate. If it returns `REVIEW_STATUS: HALT_NON_REMEDIABLE` or `REVIEW_STATUS: AWAITING_CI`, follow the halt or wait branch instead of opening the next cycle. Otherwise, record the cycle's `candidate_applied` value and the resulting `completed_attempts` in the checkpoint and return to R1.

**Termination guard:** Halt after three completed attempts: when `remediation_loop.completed_attempts` equals 3 and the latest verdict is not `PASS`, the orchestrator records `step6_status: "blocked_remediation_loop_limit"` in the checkpoint and halts. No further automation is attempted.

## Issue Number Consistency

The canonical issue number is derived once from the active feature folder name: extract the trailing integer from the folder base name (e.g., `2026-04-26-push-down-claude-customizations-162` yields `162`). Record as `issue_num` in the checkpoint.

Every delegation prompt to `atomic-planner`, `atomic-executor`, and
`feature-reviewer` must include the line:

> `Canonical issue number for this feature is <issue_num>. All artifact content, file paths, and cross-references must use this number.`

If a subagent artifact references a different issue number, the orchestrator rejects it, requests correction, and records the discrepancy under `artifact_errors` in the checkpoint.

## CI Green Gate

Before PR/DONE completion, the orchestrator must observe the live PR head SHA
and every GitHub check on that head SHA through `gh`. The checkpoint must record
the checked head SHA and CI result. DONE is blocked unless every check on the
current PR head SHA passed or was skipped.

Gate procedure:

1. Resolve the live PR head SHA and the PR base branch with `gh pr view --json headRefOid,baseRefName`.
2. Invoke `gh pr checks --json bucket,name,state,link,workflow` against that head SHA. The query covers every check on the head SHA for every PR, whether or not branch protection marks the check as required.
3. Parse the JSON by running `pwsh -NoProfile -File .claude/lib/ci-gate/Invoke-CiGateParser.ps1 -ChecksJson <checks-json> -HeadSha <head-sha>`, appending `-RequireWorkflow CI` when the PR base branch is an `epic/<slug>-integration` branch. The parser derives `ci_gate.conclusion` over every queried check: `success` when every check passed or was skipped, `failure` when any check failed or was cancelled, and `pending` when any check is still in progress.
4. Epic-child rule: when the PR base branch is an `epic/<slug>-integration` branch, an empty check list is not accepted as green. Every check returned by the unfiltered query counts: a failing or cancelled non-`CI` check fails the gate, and a pending one keeps it pending. With `-RequireWorkflow CI`, the parser never returns `success` until at least one passing `CI` check is observed.
5. No-checks rule: when `gh pr checks` fails with a `no checks reported` error, that error is never treated as green for any PR. On an epic child, the parser runs with `-ChecksJson '[]'` and `-RequireWorkflow CI`, which returns `pending`; on any other PR the gate stays `pending` within the bounded poll.
   Dispatch fallback (issue #1130): when no check whose `workflow` is `CI` exists on an epic child head SHA, run `gh workflow run CI --ref <child branch>` once for that head, locate the run with `gh run list --commit <head> --workflow CI --json databaseId,event,headSha,createdAt`, record its `databaseId` as `ci_gate.dispatch_run_id`, and poll. Only a workflow named `CI` is accepted. The merge gate (`.codex/hooks/enforce-epic-merge-gate-child-ci.ps1`) verifies the run before an epic-child merge: `ci_gate.head_sha` must equal the live PR head, and the newest `CI` run on it must be a completed, successful `pull_request` run or the recorded `workflow_dispatch` run; otherwise it denies with `EPIC_CHILD_CI_NOT_VERIFIED`.
6. Parser-absent rule: when `.claude/lib/ci-gate/Invoke-CiGateParser.ps1` does not exist in the repository, the orchestrator does not derive `success` by hand; it must stop and persist blocked state before PR/DONE completion.

The checkpoint records the CI result in a top-level `ci_gate` object with the required keys `conclusion`, `head_sha`, and `verified_at`. `conclusion` is one of `success`, `failure`, or `pending`; `head_sha` is the PR head SHA the queried checks were observed against; `verified_at` is the ISO-8601 time at which this gate (S9) recorded the result. An optional `dispatch_run_id` (a positive JSON integer) records the `CI` run that the dispatch fallback started; the validators tolerate it. DONE requires `ci_gate.conclusion` equal to `success` and `ci_gate.head_sha` equal to the current PR head SHA. The key set is defined by `CI_GATE_KEYS` in `scripts/dev_tools/validate_orchestrator_state.py`, and the TypeScript MCP validator used by the Codex runtime requires the same keys.

Child CI opt-out (issue #1233): an epic child adds the top-level `child_ci` (`per_child` or `integration_only`; absent means `per_child`) and, under `integration_only`, records in place of `ci_gate` a top-level `local_qc_gate` object with the keys `conclusion` (`success`), `head_sha` (the reviewed head), `evidence_path` (the repository-relative path of the committed local-QC evidence file), and `verified_at` (the ISO-8601 UTC time at which this gate recorded the result).

The checkpoint records the pull request in a top-level `pr_gate` object with the keys `pr_number`, `pr_url`, `head_branch`, and `head_sha`. The key set is defined by `PR_GATE_KEYS` in `scripts/dev_tools/_orchestrator_state_routing.py`.

CI-dependent acceptance criteria are criteria whose verification requires the result of CI on the PR head. The item's own orchestrator run owns their check-off. After `ci_gate.conclusion` is `success`, check off each CI-dependent criterion in the item's own worktree, commit, push to the PR branch, and re-run this gate against the new head SHA, so that `ci_gate.head_sha` equals the final PR head before DONE. A failed re-run enters the Remediation Loop (R1–R5) as a blocking finding; the shared `remediation_loop.completed_attempts` count and its halt after three completed attempts are unchanged. A parent or coordinating session never commits these check-offs from its own root.

Child CI opt-out (issue #1233): a child records `child_ci: "integration_only"` at its first checkpoint write when its delegation prompt carries the separate line `Child CI: integration_only.`. Under `epic_mode: true` and that key, the gate resolves the live head and base with `gh pr view --json headRefOid,baseRefName`. When the base is not exactly `epic_context.integration_branch`, or is `main`, the opt-out does not apply and the gate procedure runs unchanged. Otherwise the gate does not query checks as a gate and never dispatches `CI` for the child head: it writes `<feature-folder>/evidence/qa-gates/local-qc-gate.<timestamp>.md` from the final QA artifacts (a `Timestamp:` line, the line `Head: <reviewed head>`, and an `EXIT_CODE:` line whose first occurrence is `0`), commits and pushes it on the PR branch, records `local_qc_gate` and `step9_status: "passed"` with `ci_gate` absent, and the child merges; `.codex/hooks/enforce-epic-merge-gate-child-ci.ps1` verifies the record and the file at the live head and denies a failure with `EPIC_CHILD_LOCAL_QC_NOT_VERIFIED`. The opt-out requires `review_mode: "concurrent"`; a resumed sequential run stays `per_child`. Under the opt-out, `local_qc_gate` meets the CI conditions of item 5 of `## Concurrent Review and CI (review_mode)`, and item 11 compares the cross-check rows with the local final-QC evidence instead of `gh pr checks`. CI-dependent acceptance criteria are listed as pending integration CI and do not block the child's DONE.

Fast mode (issue #1246): an epic child whose delegation prompt carries the line `Fast mode: true.` after `Child CI: integration_only.` records `fast_mode: true` and `child_ci: "integration_only"` at its first checkpoint write and runs with `review_mode: "concurrent"` although its route opens no pull request; the review runs at the pushed head. S8 opens no pull request: there is no pr-author delegation, the checkpoint records `step8_status: "not-applicable"`, no `pr_gate` is written, and `collect_pr_context` runs against the integration base for the review. S9 writes and commits the `local-qc-gate.<timestamp>.md` evidence file exactly as the child CI opt-out does, pushes the branch with `git push -u origin <branch>`, records `local_qc_gate` and `step9_status: "passed"`, and does not merge: the S9 merge step is a no-op, and the epic orchestrator merges the pushed head into the integration branch. The bounded return reports `merge_status: "worktree_created"`, `pr_number: null`, and `merge_commit_sha: null`, and the parent reads the final pushed head from `refs/remotes/origin/<branch>`.

## Concurrent Review and CI (review_mode)

This section applies to a run whose checkpoint records `review_mode: "concurrent"` (issue #1097). The feature review and CI then run at the same time on an open pull request, and the merge waits for both. A run without that value is sequential and follows every other section of this skill unchanged.

1. **New-run default.** The first checkpoint write of a new run records `review_mode: "concurrent"` when the route opens a pull request and the target worktree holds the guard file `.codex/hooks/enforce-epic-merge-gate-review.ps1`. Without that file the run stays sequential, because a skill newer than its hooks would otherwise stop at readiness.
2. **Resume.** A run that resumes a checkpoint without the key stays sequential, and the key is never added on resume. A sequential run follows every other section unchanged.
3. **Sequence.** The local parallel test run passes; commit, with the steps of `## Pre-Review Commit` running here, before the pull request; open the pull request; a run with a ledger entry commits the entry's pull-request number next, before reading `head_sha`; run the `feature-reviewer` delegation and CI together; join; merge.
4. **Recording.** Every `remediation_loop.review_outcomes[]` entry carries `head_sha`: the full lowercase head of the pushed branch, read before the review delegation.
5. **Join.** The merge proceeds only when all of these hold: the last `review_outcomes[]` entry has verdict `PASS` at a current head; `ci_gate.conclusion` is `success` at the live head; and a `CI full run` check with conclusion `success` exists at the reviewed head, or at an ancestor of it whose diff to the reviewed head lists only `feature-folder` paths. A reviewed head is current when it equals the live head, or when it is an ancestor of the live head and the diff between them lists only `feature-folder` paths; this is the rule of the merge guard. The `CI full run` check is required because a docs-only head reports success without the heavy suites.
6. **Moved conditions.** Conditions 1 and 2 of `## PR Creation Gate` apply at the join, not before the pull request. The merge and DONE of `## CI Green Gate` run only after the join. A parallel child still never merges itself.
7. **Re-entry.** Any code push after a `PASS`, including a CI fix or a merge of `origin/main`, is a stale head and requires a new review and a new `## CI Green Gate` pass. Commits inside `feature-folder`, such as review artifacts and stage-timing evidence, do not. Ledger back-fills lie outside `feature-folder`, so they land before the review starts.
8. **Portable handoff.** The destination projection is a closed key set and drops `review_mode`, so a concurrent run is not handed off between pull-request creation and the join.
9. **Validators and deny codes.** Readiness stops rejecting `step7_status: pending` only under the key, and `require_complete` then requires the last `PASS` entry with `head_sha`. The TypeScript rule reaches the MCP validator only after an extension release. Until then installed MCP accepts a checkpoint that the PowerShell stop hook and the Python CLI reject, so check a concurrent checkpoint with the repository-local Python validator CLI, in its `orchestrator-state` mode with `--require-complete`. The merge guard denies with `REVIEW_GATE_NOT_PASSED`, `REVIEW_GATE_HEAD_STALE`, or `REVIEW_GATE_HEAD_UNRESOLVED`, each after the token `EPIC_MERGE_GATE_BLOCKED`. The merge is issued as its own Bash call, and any other form is denied with `REVIEW_GATE_HEAD_UNRESOLVED`.
10. **Step order.** `completed_steps` stays in canonical order, because `.codex/hooks/enforce-checkpoint-monotonic.ps1` denies a checkpoint Write that lists `S8_create_pr` before `S7_feature_review`. When the review completes, insert `S7_feature_review` before the existing `S8_create_pr` entry; do not append it. A later review adds no second entry. `step8_status` is `in_progress` at pull-request creation, because readiness rejects `pending`, and it stays `in_progress` until the join, because `.codex/hooks/enforce-completion-consistency.ps1` reads `completed` there as a completion claim and denies a checkpoint Write whose `ci_gate.conclusion` is not `success`. A `completed` value would therefore deny the `ci_gate` write of every re-entry.
11. **CI cross-check.** The policy audit carries `## CI Cross-check`, with one row per CI check whose result the review relies on. At the join, compare each row with `ci_gate` and with `gh pr checks` at the live head. A row is a mismatch when its check is not reported, when its outcome differs (a `cancelled` check counts as `fail`), or when its head differs from the `head_sha` of the last `review_outcomes[]` entry. Each mismatch becomes a synthetic Blocking finding with `Remediability: autonomous` in a new `remediation-inputs.<timestamp>.md`, and one `review_outcomes[]` entry `{verdict: "REMEDIATION_REQUIRED", head_sha, findings: [{remediability: "autonomous"}, ...]}` is appended, so the merge guard denies with `REVIEW_GATE_NOT_PASSED`. That cycle is never light and carries `Remediation-Mode: proportionate`. An absent or empty section is a reviewer contract error under step 3 of `## Post-Review Outcome Evaluation`. A sequential run records the table, and S9 alone gates it. The control is policy-level (decision D10).

## PR Creation Gate

The orchestrator must not create a PR, push a branch for PR purposes, or report work complete until all four conditions are simultaneously true:

1. `blocking_findings_resolved: true` — the most recent `feature-reviewer`
   result produced zero blocking findings.
   Equivalent deterministic gate: the latest review returned `REVIEW_STATUS: PASS`.
2. The AC verification artifact (`p14-acceptance-criteria-checkoff.md` or equivalent) confirms all acceptance criteria pass.
3. The mandatory toolchain passed in its most recent run on the branch (no linting/type-check/test failures).
4. The checkpoint `next_step` is `S8_create_pr`.
5. Every check on the current PR head SHA passed or was skipped (`ci_gate.conclusion` is `success`).
   Child CI opt-out (issue #1233): under `child_ci` `integration_only`, the condition is met by `local_qc_gate` with `conclusion` `success` and `head_sha` equal to the reviewed head of the last `review_outcomes[]` entry, which the merge gate proves current, in place of `ci_gate`.

Fast mode (issue #1246): a fast-mode epic child opens no pull request and does not merge; condition 5 is met by `local_qc_gate` as under the child CI opt-out. The child records `review_mode: "concurrent"`, `step8_status: "not-applicable"`, and `local_qc_gate`, pushes with `git push -u origin <branch>`, and returns `merge_status: "worktree_created"`, `pr_number: null`, and `merge_commit_sha: null`; the epic orchestrator reads the pushed head from `refs/remotes/origin/<branch>`.

This gate is non-negotiable. Each condition is independently verified before PR creation proceeds.

## Review Verdict Status (review/verdict)

After a review returns PASS for the current pull-request head, the orchestrator posts the commit status context `review/verdict`, state `success`, on that head through `gh api repos/{owner}/{repo}/statuses/{sha}`, with a description that names the review artifact (decision D16, issue #1097). The orchestrator does not compose the call; it runs the entry point, which checks the rules below and issues the one POST only when they hold:

```text
pwsh -NoProfile -File .claude/lib/review-verdict/Invoke-ReviewVerdictStatus.ps1 -Mode Review -PrNumber <PR> -ReviewArtifact <feature-folder>/policy-audit.<timestamp>.md
```

`Invoke-ReviewVerdictStatus.ps1` exits 0 when it posted, 3 when the head is not eligible (no POST, and a `REVIEW_VERDICT_NOT_ELIGIBLE:` code on stderr), 1 on a read, git, or gh failure, and 2 on a usage error.

1. **When to post.** Post after every `REVIEW_STATUS: PASS` once the pull request exists and the review records are committed and pushed: after `## Post-Review Outcome Evaluation` advances a PASS, at the R5 exit on PASS, and at the join of `## Concurrent Review and CI (review_mode)`. Every `remediation_loop.review_outcomes[]` entry records `head_sha`, the head the review ran against, in every review mode, because the entry point reads the `head_sha` of the last entry.
2. **New push.** The status belongs to one commit, so a new push leaves the new head without the status, and review must pass again before the status is posted on that head. A merge of `origin/main` and a CI fix are new pushes.
3. **Records before posting.** Commit and push the review records under `feature-folder`, including the policy audit, before posting; the entry point refuses with `REVIEW_VERDICT_ARTIFACT_NOT_COMMITTED` while the named policy audit is not in the live head. When records land after the review, the same command re-posts on the records-only head: it posts on a live head that descends from the reviewed head only when every path changed since the review lies under `feature-folder`, the records-only rule of the merge guard, and otherwise refuses with `REVIEW_VERDICT_HEAD_NOT_CURRENT` or `REVIEW_VERDICT_NOT_RECORDS_ONLY`. Ledger `Merge commit:` back-fills lie outside `feature-folder`, so they land before the review starts.
4. **Before the merge.** Run the entry point against the live head immediately before the merge: before the merge and DONE of `## CI Green Gate`, and at the join. A refusal means no merge and a new review. The merge guard is unchanged; the status is a record added beside it.
5. **Non-feature pull requests.** `-Mode MainSync` covers a merge of `main` into an `epic/<name>-integration` branch: the head has exactly two parents, the first carries a successful `review/verdict` status, the second is on `origin/main`, and the merge changes nothing beyond `main` and the reviewed head. `-Mode RecordsPr` covers the `documentationandmemories` records pull request into `main`, whose diff holds only paths in the R1 to R5 path classes of `hook-records-only-context.ps1` (intake records, promoted-folder files, follow-ups, agent memory, and research notes; never templates), judged by path only. `-Mode PromotionPr` covers a `feature/<name>-<number>` or `bug/<name>-<number>` promotion-record pull request into `main` whose diff adds one or more new promoted folders under `.dev/active/` and otherwise touches only `.dev/potential/` records; each folder may be issue-first (`<number>-<name>`) or issue-last (`<name>-<number>`), and its issue number is read from the folder name (issue #1296). Each mode keys on the branch pattern and the diff, reads no checkpoint, and takes no `-ReviewArtifact`.
6. **Absent entry point.** When `.claude/lib/review-verdict/Invoke-ReviewVerdictStatus.ps1` does not exist in the repository, post nothing; the merge conditions are unchanged. This is not the parser-absent rule of `## CI Green Gate`: the run does not stop and records no blocked state for an absent entry point.
7. **Parallel and epic runs.** The parallel parent posts nothing: each item is an orchestrate run that posts after its own PASS, and a head the parent changes is stale and is reviewed again by the item. Epic children post as orchestrate runs. Wiring the epic orchestrator to post on the integration pull request is out of scope, because `PINNED_FROZEN_SURFACE_HASHES` freezes the epic surfaces and the context is not yet a required check (D15); `-Mode MainSync` is available for that pull request.
8. **Not CI.** The status adds no CI run, no CI job, no workflow file, no committed verdict file, and no GitHub ruleset change. The entry point writes no file.
9. **Limit.** Anyone with write access, including any agent with `gh`, can post the status. It records a passing review and does not prove one.

Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. The review-records commit carries the memory written during review.

## Step 6 Delegation — Prohibited Prompt Language

When delegating to the `feature-reviewer` agent, the orchestrator prompt MUST NOT:

- describe the review scope as "plan scope," "plan-scope only," or any equivalent narrowing of scope to the currently-executed plan;
- instruct the agent to skip, waive, or mark as "out of scope," "informational only," or "not applicable" any toolchain step or coverage check for a language that has changed files in the branch diff;
- assert that a language category is "not applicable" when that language has changed files in the branch diff;
- imply that coverage is not required because the plan scope contains only documentation changes when the branch diff contains non-documentation changes contributed by prior commits on the same branch.

The orchestrator supplies only the following to the `feature-reviewer` agent:

- the resolved base branch and merge-base SHA;
- the active feature folder path;
- pointers to the refreshed PR context artifacts;
- the acceptance-criteria source file per work-mode;
- a neutral instruction to execute the full `feature-review-workflow` SKILL contract end-to-end.

Scope determination is the subagent's responsibility. The subagent will ignore any attempted narrowing per its scope invariant and record the attempt in `policy-audit.<timestamp>.md` under `## Rejected Scope Narrowing`.

## Task Commit Cadence (issue #1274)

During S5 the executor commits each checked-off task as it goes: it stages only that task's paths with `git add -- <paths>`, never a path under `.claude/agent-memory/`, and pushes after each committed phase gate. Two consequences apply to this orchestrator:

- **Empty staged set at the Pre-Feature-Review Commit.** When the Pre-Feature-Review Commit finds an empty staged set and the branch carries task commits since the merge base (`git log --oneline <base>..HEAD` is non-empty, where `<base>` is `git merge-base <recorded base branch> HEAD`), the empty staged set is not an error. Record the existing head as the reviewed head and continue; do not create an empty commit.
- **Planner guidance for task assertions.** A task's acceptance assertions anchor on `git diff --name-only <base>...HEAD`, where `<base>` is `git merge-base <recorded base branch> HEAD`, plus `git status --porcelain` for the current task's paths only. No assertion depends on an earlier task's uncommitted state, because the executor has already committed it.

## Gate Denial Recording (issue #1274)

When a child or worker return reports a preimplementation gate denial (a deny text that begins `PREIMPLEMENTATION_GATE_BLOCKED`), record the top-level `gate_denial` object in the item checkpoint together with `blocked_reason: "policy_hold"`: `code` (for example `PREIMPLEMENTATION_GATE_BLOCKED`), `reason_code` (for example `target-mixed`), `detail` (the deny text with every absolute path reduced to its worktree-relative form or `<W>`), and `recovery` (for example `/child-worktree-recovery`, or an empty string when no recovery step applies). The `blocked_reason` vocabulary is unchanged. When the item resumes, remove `gate_denial` together with the `policy_hold` value. The key is defined in `## Gate Denial Key (issue #1274)` of the orchestrator-state rule, and the epic progress report renders it as `policy_hold (gate: <reason_code>; recovery: <recovery>)`.
