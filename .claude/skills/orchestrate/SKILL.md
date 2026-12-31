---
name: orchestrate
description: Route a repository request through the deterministic orchestration workflow for feature, bug, research, planning, execution, and review handoffs.
argument-hint: "[objective]"
---

# Orchestrate Skill

This skill frames work for the already-active main session, which serves as the orchestrator runtime for end-to-end feature or bug delivery. Orchestration deliberately stays in the main session on user invocation (`/orchestrate <objective>`); the same procedure governs a delegated `Agent(orchestrator)` run from `epic-planner` or `epic-orchestrator`.

## Invocation Argument

When invoked as `/orchestrate`, the orchestration objective is:

$ARGUMENTS

A delegated `Agent(orchestrator)` run receives its objective in the delegation prompt instead.

Perform the scale assessment first: if the objective is epic-scale (names an epic manifest or requires multiple independently mergeable features), stop before any delegation and direct the user to `/epic-plan` (planning) or `/epic-run` (executing a prepared epic), per `## Change Budget Routing` in `.claude/agents/orchestrator.md`.

## Prerequisites

Before proceeding, the orchestrator must:

1. Read `CLAUDE.md` for repository tone policy and architectural context.
2. Read applicable `.claude/rules/` files for the languages in scope.
3. Read the policy files listed in the compliance reading order section of `CLAUDE.md`.
4. Read the `execution-environment` skill (`.claude/skills/execution-environment/SKILL.md`) before delegating any worker. Delegation prompts and plans reference that brief instead of restating tool routes, command-text restrictions, the batch budget, hook context, or CI shape.
5. In a workspace with an active discovery activation, expect the native planning gate (`.claude/hooks/enforce-discovery-planning-gate.ps1`) on every `atomic-planner` or orchestrator delegation: it admits the launch only when the session holds a current `planning`-mode validation receipt satisfying the profile's `completion_gates.planning_prerequisite`. A `DISCOVERY_PLANNING_GATE_BLOCKED:` denial means the discovery criteria are not current; run `validate-all --mode planning` through the installed gateway and re-delegate rather than bypassing. Discovery criteria gate planning and never substitute for the plan's own tests (`.dev/engineering/legacy-discovery-and-parity/enforcement.md`).

## Checkpoint Handling

On every invocation, the main session must:

1. Read `artifacts/orchestration/orchestrator-state.json` to check for existing state.
2. If a valid checkpoint exists with a matching objective, resume from the recorded `next_step`.
3. If no checkpoint exists or the objective is new, begin the orchestration lifecycle from the start.
4. **Checkpoint hygiene (issue #673).** When the checkpoint at `artifacts/orchestration/orchestrator-state.json` records an `issue-num` other than the item this invocation is about, move it to `artifacts/orchestration/handoff/orchestrator-state.issue-<issue-num>.<yyyy-MM-ddTHH-mm>.json` before writing a new checkpoint, rather than overwriting it or leaving it in place. Apply the same move when this session hands an item whose checkpoint it holds to another session or worktree. A checkpoint left at a session root is read by gates that resolve against that root, so a foreign one there is state a gate can answer from.
5. **Required checkpoint keys (issue #798).** Every checkpoint write carries each top-level key listed in `.claude/rules/orchestrator-state.md` under `## Required Top-Level Keys`; plain validation reports each absent key as `Checkpoint missing required key: <key>` under every flag combination. The list includes `last_updated`, an ISO-8601 UTC date-time string (for example `2026-10-08T17:28:00Z`) that is rewritten on every checkpoint write: after every completed step and every state transition, including halts.
6. **Stage timing (issue #1097).**
   - At each transition where the checkpoint `last_updated` is rewritten, read the clock once (never compose a time) and use that reading as `last_updated`, as `ended_at` of the open `stage_timing` entry, and as `started_at` of the entry for the next stage; `attempt` is one more than the number of earlier entries for the same stage.
   - `stage_timing` is a top-level list of `{ stage, attempt, started_at, ended_at }` entries with ISO-8601 UTC strings, and `ended_at` is null while a stage is open. The key is tolerated and unvalidated: no validator reads it.
   - In the last commit before the merge, write the whole list to `FEATURE/evidence/other/stage-timing.<timestamp>.json` as a JSON object with `issue-num` (a string of decimal digits, or an integer of 1 or more; both are read as the same issue) and `stage_timing`, stamped with the UTC write time (`yyyy-MM-ddTHH-mm`); the file sits inside the feature folder, so the commit does not stale a concurrent review, and a re-written file carries a newer stamp, which the report prefers.
   - A portable handoff archives the source checkpoint byte for byte, so the archive keeps `stage_timing`, but the destination projection copies no unknown key and starts without it; the committed evidence file is the record that spans a handoff.
   - Print the report with `scripts/dev-tools/Get-StageTimingReport.ps1`. Figures are wall-clock time and include queueing; they are not agent time. The merge stage is not captured.
   - Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. The stage-timing commit is the last memory commit point before the merge.
7. **Stop-hook target worktree (issue #1145).** The orchestrator SubagentStop hook (`.claude/hooks/validate-orchestrator-output.ps1`, through `.claude/hooks/validate-orchestrator-output-target.ps1`) validates the `orchestrator-state` checkpoint of the worktree the orchestrator worked in, resolved from the delegation prompt in the subagent transcript, in this order:
   - When the prompt's `branch:` label or canonical issue line places the run in one registered worktree, that worktree's `artifacts/orchestration/orchestrator-state.json` is validated, and the routing-contract, runbook, and feature-folder checks use the same root.
   - When the prompt carries an identity that names no registered worktree (`TARGET_WORKTREE_NOT_DERIVABLE`) or more than one (`TARGET_WORKTREE_AMBIGUOUS`), the hook blocks once with `ORCHESTRATOR_CHECKPOINT_UNRESOLVED:` and reads no checkpoint.
   - When no identity is available (no transcript, no identity line, or a resolver failure), the checkpoint of the session worktree is validated and the note `ORCHESTRATOR_CHECKPOINT_FALLBACK:` is appended to a block message, or written to stderr when the stop is allowed.
   - A coordinator that launches an orchestrator for an item worktree therefore puts the `branch:` label and the canonical issue line in the delegation prompt. The epic and parallel checkpoints are resolved as before.

## Prepared-State Portable Handoff Intake

Treat a portable prepared-state checkpoint as a request to resume the recorded
lifecycle, not as a new orchestration intake. Before any destination launch:

1. Validate the envelope through the published, workspace-explicit handoff
   authority. Require exact repository, workspace, branch lineage, issue,
   feature folder, work mode, scheduler, capability, and transition bindings.
   Supply the complete caller-controlled independent expected context on every
   call to `resolve_orchestration_topology`, `resolve_provider_routing`, and
   `transition_prepared_orchestration`: `expected_repository_id`,
   `expected_workspace_root`, `expected_branch`, `expected_source_head_sha`,
   `allowed_head_relationship`, `expected_issue_number`,
   `expected_feature_folder`, `expected_work_mode`, `expected_plan_path`, and
   `expected_plan_sha256`. Derive each value from the destination checkout and
   the caller's own record. A call that omits a value, or that copies one from
   the envelope under validation, is rejected before any service invocation.
2. Prove the plan using only the independently expected repository-relative
   path and raw-byte SHA-256 the caller supplied in `expected_plan_path` and
   `expected_plan_sha256`. Do not rediscover, rename, or substitute a plan, and
   do not read the plan identity from the envelope.
3. Use `transition_prepared_orchestration` as the only authority that may
   materialize a provider-native destination checkpoint. Dry run validates and
   projects state without source archival or canonical-checkpoint replacement.
4. Preserve the envelope's completed phases and reject replay before mutation.
   Promotion, research, feature-document authoring, atomic planning, and
   preflight remain complete when the source recorded them as complete.
5. Keep source-provider model, reasoning, profile, topology, launch, worktree,
   and receipt evidence opaque. Create destination routing evidence only for
   the first new delegation after materialization.

When Claude is the destination, resolve its model through the existing Claude
model-routing procedure and launch with the existing `Agent(...)` and Claude
worktree mechanisms. Do not translate Codex deployment receipts into Claude
launch evidence. When Claude is the source, preserve Claude launch and
worktree evidence in the portable source expression and allow the Codex
destination to resolve its own topology and model. An ordinary handoff whose
recorded transition is `atomic_execution` resumes the exact approved plan at
that transition without invoking a parent scheduler. Any validation,
authority, plan, replay, or materialization failure returns the deterministic
blocked result before launch.

### Model-choice reconciliation on resume

Because model selection is required once delegation occurs (see `## Model Selection`), a resuming orchestrator must repair a missing model choice deterministically before delegating at a delegating `next_step`. When the resumed `next_step` is a delegating step:

a. **Preflight the checkpoint.** Run the orchestrator-state validator with `--require-model-routing` (via `mcp__drm-harness__validate_orchestration_artifacts` or the repository-local validator CLI documented in `.claude/rules/orchestrator-state.md`) against `artifacts/orchestration/orchestrator-state.json` before the first delegation. Record the result in a `model_routing_preflight` block `{ status ("pass"|"fail"), checked_at (ISO-8601 UTC), validator_command, output_summary }`.
b. **Recompute the floor.** For the upcoming phase, recompute the complexity floor with `Get-ComplexityFloor -SignalsPresent <names>` (`.claude/lib/model-routing/ModelRouting.psm1`); do not reimplement the formula.
c. **Record the assessment.** Write a `complexity_assessments[]` entry `{ phase, band, floor, signals_present[], rationale, assessed_at }` with `floor` equal to the recomputed value and `band >= floor`.
d. **Resolve and record the receipt.** Resolve the model with `Resolve-DelegationModel -Agent <agent> -Band <complexity_band> -FablePolicy <fable_policy>` (`.claude/lib/model-routing/ModelRouting.psm1`) and write a `model_routing_receipts[]` entry `{ agent, phase, complexity_band, fable_policy, table_model, clamped_from | null, model }`.
e. **Persist and delegate.** Persist the checkpoint, then delegate with `model` equal to the receipt's `model`.

The orchestrator MUST NOT delegate at a delegating `next_step` while `model_routing_preflight` status is `fail`; it repairs the missing choice (steps b-e) and re-preflights until the status is `pass`.

## Autonomous-Execution Mandate

The orchestrator must achieve all actions agentically with no human interaction; full autonomy is a hard requirement. A silent manual blocker discovered at the end of a workflow is a defect, not an acceptable outcome. Every unautomatable (human-interaction) requirement must be detected early, resolved by exactly one of three permitted responses, and recorded in orchestrator state.

### Detection points

- Unautomatable requirements are enumerated as mandatory-unachievable requirements **before kickoff** wherever they are knowable up front.
- Where research is needed to discover them, they MUST be surfaced **no later than the research stage**.
- Research that touches third-party UIs (for example the Azure portal / Entra admin center, Outlook desktop or mobile, the Microsoft 365 admin center) MUST include an explicit automation-feasibility / human-interaction assessment recorded under an `## Automation Feasibility` section in the research artifact.

### Three permitted responses

When a step cannot be performed without a human, the orchestrator chooses exactly one response per requirement and records it in orchestrator state under `human_interaction.requirements[]`:

1. **`scope_change`** — change the scope to remove the manual dependency (for example, replace a portal click with an `az` CLI step that runs unattended).
2. **`exception`** — permit an exception. This requires emitting a human-exception runbook (see below). The exception is unresolved until its runbook file exists on disk.
3. **`halt`** — halt until further instruction. A `halt` blocks DONE while present. A `halt` is recoverable: a later checkpoint update that resolves the requirement (to `scope_change` or a runbook-backed `exception`, or clears the halt) lifts the block.

### Exception-runbook requirement

On a permitted `exception`, the orchestrator delegates runbook authoring to `Agent(human-exception-runbook)`, which emits a human-readable runbook at `<FEATURE>/runbooks/<name>.runbook.md` and returns the `runbook_path`. The orchestrator records the returned repo-root-relative path in `human_interaction.requirements[].runbook_path`. The runbook contract — canonical path, the five required sections (Cue, Prerequisites, Step-by-step Instructions, Verification, Source and Citation), and the MCP-first / web-second sourcing rule — is defined authoritatively in `.claude/skills/human-exception-runbook/SKILL.md`.

### Enforcement points

The mandate is enforced mechanically, so DONE cannot be written while a human-interaction requirement is unresolved:

- **Validator invariants.** The top-level `human_interaction.requirements[]` invariants — the `response` enum `scope_change` | `exception` | `halt`, and the exception-requires-runbook invariant (`response == "exception"` requires a non-empty `runbook_path`) — are enforced by `scripts/dev_tools/validate_orchestrator_state.py` and by `Test-HumanInteractionShape` in `.claude/hooks/validate-orchestrator-output.ps1`, per the documented contract in `.claude/rules/orchestrator-state.md`. Checkpoints without a `human_interaction` key stay valid, so existing checkpoints are unaffected.
- **Completion gate.** `Test-HumanInteractionShape` in `.claude/hooks/validate-orchestrator-output.ps1` blocks DONE when a requirement has no resolved `response`, a `response` outside the enum, any `response == "halt"`, or an `exception` whose `runbook_path` is missing/empty or whose file does not exist. An absent `human_interaction` key passes.
- **Research gate.** `Test-AutomationFeasibilitySection` in `.claude/hooks/validate-task-researcher-output.ps1` requires the `## Automation Feasibility` section for applicable autonomous-execution research artifacts and blocks otherwise; non-applicable research is unaffected.

## Delegation Model

After reading `artifacts/orchestration/orchestrator-state.json`, the main session delegates work exclusively through configured workers:

- `atomic-planner` — generates phased implementation plans
- `atomic-executor` — executes approved plans task-by-task. Test cadence follows `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill: the full test suite runs only at the `Phase 0 baseline` and in the final QA loop, a task check runs its test selection after each task, and each phase gate runs its unit stage over the union of the test selections of the phase's tasks.
- `feature-review` — produces policy, code, and feature audit artifacts
- `task-researcher` — performs deep research and writes findings to the research path the orchestrator resolves before delegating: `.dev/<feature>/research/` when an active `feature-folder` is in scope in `orchestrator-state.json`, otherwise `.dev/research/` for one-off research. The orchestrator passes the resolved path in the delegation prompt.

The orchestrator does not perform deep implementation itself. It coordinates, tracks state, and enforces completion.

An instruction from the repository owner reaches a delegated agent only as defined in the `owner-directives` skill: record it in the checkpoint's `owner_directives` before relaying it (record before relay), and relay only the recorded entries in a fenced `Owner directives:` block.

### Owner-Directive Write on Return

When a worker returns, the orchestrator writes the worker's owner-directive decisions into the checkpoint before its next delegation:

1. Copy into `owner_directives` every entry selected for the item (from the item ledger or the parent checkpoint and ledger) that the checkpoint lacks, before writing any record for it.
2. Read the worker's decision files under `artifacts/orchestration/owner-directive-decisions/<agent_id>/` and the `OWNER-DIRECTIVE-DECISION:` lines of its final message. A decision file takes precedence over a return line for the same `id`.
3. Append one `owner_directive_records` entry per decision, with `decided_by` set to the worker's agent type and `decided_at` set to the recorded value, or to the orchestrator's own clock reading when the recorded value is `-`. The optional fields `agent_id` and `decision_source` (`decision_file` or `return_line`) may be added.

Single-pass preflight for S4 planning (and for preparation mode). The directive `DIRECTIVE: PREFLIGHT VALIDATION ONLY` goes in the `atomic-executor` delegation prompt only, never in the plan file. Preflight follows `### Single-Pass Preflight` in the `atomic-plan-contract` skill: the preflight executor fixes trivial defects in place and returns only substantive defects as `PREFLIGHT-DEFECT:` lines. The at-most-one-return rule applies:

1. Preflight round one returns `PREFLIGHT: ALL CLEAR` (in-place `PREFLIGHT-FIX:` lines permitted) or `PREFLIGHT: REVISIONS REQUIRED` with every substantive defect listed.
2. On `PREFLIGHT: REVISIONS REQUIRED`, delegate one `atomic-planner` revision of the same plan file carrying the full `PREFLIGHT-DEFECT:` list, then run preflight round two. A plan returns to the planner at most once.
3. If round two still returns a substantive defect, halt with `blocked_reason: "validator_failed"` and record both preflight returns in the checkpoint. Do not open a third round.

### Runtime Tier Before Planning (issue #1244)

Before delegating `atomic-planner`, the orchestrator runs Invoke-TestCadence.ps1 refresh and then Invoke-TestCadence.ps1 resolve with `-Suite` naming each launcher suite the item's tests use, `-Runtime claude`, `-ChildCi` from the checkpoint, `-FastMode` for a fast-mode epic child, and `-Format evidence` (both through a `.sh` file under `SCRATCH`, as the `test-execution-policy` skill states). It writes the output to the feature folder's `evidence/baseline/` file whose name starts with test-cadence-tier. and the clock-read timestamp, commits that file, and passes one line Runtime tiers: followed by the suite=cadence pairs in the planner prompt. The tier is binding for that plan, and the executor does not re-resolve it. A resolve exit 2 or 3 gives CURRENT for the affected suites, and the evidence records the reason.

Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. The runtime-tier evidence commit carries the memory written during research, spec, plan, and preflight fixes in execution mode.

## Preparation Mode

A delegation prompt carrying the literal marker `Preparation mode: true` (issued by `epic-planner` per the `.claude/skills/epic-plan/SKILL.md` kickoff line) scopes the run to planning only:

- **Route.** Select `route_id: preparation`. The route's routing-matrix entry requires receipts for `task-researcher`, `prd-feature`, `atomic-planner`, and `atomic-executor`; the skills `orchestrate`, `feature-promotion-lifecycle`, and `atomic-plan-contract`; and the promotion plus validator MCP tools.
- **Scope.** Run promotion (MCP surface), research, feature documents (`spec.md`, `user-story.md`), atomic planning, and the atomic-executor preflight (precondition validation only, under the single-pass preflight and at-most-one-return rule stated under `## Delegation Model`). Atomic execution, PR authoring, CI monitoring, and feature review are out of scope and are executed later by `epic-orchestrator`.
- **Terminal checkpoint.** Stop with `completed_steps` containing `S3_promotion` and `S4_atomic_planning`, `next_step: "S5_atomic_execution"`, out-of-scope step statuses set to `not-applicable`, and `blocked_reason: "none"`. Do NOT assert completion (`next_step: "complete"`, `S12_complete`, or a `completed` step8/9/10 status): the run has no PR or CI evidence, and the route's `requires_ci_gate: false` exempts it from `ci_gate` at the completion validator instead.
- **Premise-falsified halt.** Use `blocked_reason: "premise_falsified"` when every delegation and validator succeeded but evidence gathered during execution falsified the plan's premise. Still record the evidence path in free-form checkpoint keys; `blocked_reason` carries only the classification. The preparation terminal checkpoint above still sets `blocked_reason: "none"`. The full `blocked_reason` vocabulary and its partition are in `.claude/rules/orchestrator-state.md`.
- **Commit.** Commit the prepared feature folder and plan to the current branch (the worktree branch created off the epic integration branch) before stopping, and report the `plan-path` and preflight status in the final output.
- **Memory commit.** Run the sequence of `## Agent Memory Commit Points` for this commit. The preparation commit carries the memory written during research, spec, plan, and preflight fixes.

## Epic Mode Bounded Return

Under `Epic mode: true`, your final report must be exactly this eight-field shape and nothing else:
`issue_num`, `feature_folder`, `merge_status`, `pr_number`, `merge_commit_sha`, `blocked_reason`,
`branch_name`, `worktree_path`.

Content beyond those fields is discarded unread, so spend no effort on it. The parent
`epic-orchestrator` re-derives authoritative state from git and `gh` regardless, per
`## Bounded Child Return Contract` in `.claude/skills/epic-orchestrate/SKILL.md`.

Merged-feature follow-ups (issue #1141): a docs or evidence follow-up on an epic child that has already merged is made in the integration worktree on the integration branch, under `**Merged-feature follow-up allowance (issue #1141).**` in `.claude/skills/epic-orchestrate/SKILL.md`. Agents never hand-author a readiness checkpoint to pass the gate.
A standalone merged feature takes a document or evidence follow-up through the records route (issue #1296) of `.claude/skills/feature-promotion-lifecycle/SKILL.md` `## Committing Promotion Records`, and takes anything else through a new orchestrated run.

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

## Model Selection

Model selection is a second axis, strictly separate from `route`. `route` (`small | large | remediation | preparation | epic`) is deterministic — file-count driven for `small`/`large`, marker-driven for `preparation` (the `Preparation mode: true` kickoff line) and `epic`; it governs `required_agents`, `required_skills`, and `required_mcp_tools` only. `route` is NOT an input to model selection anywhere. The sole feature-level input to the delegation model tier is a judgment-based `complexity_band` (`C1 | C2 | C3 | C4`). The authoritative values live in the `model_policy` block of `config/orchestration-routing.json`.

The two canonical, tested reference implementations express the formulas the orchestrator applies by judgment:

- `.claude/lib/model-routing/ModelRouting.psm1` (`Get-ComplexityFloor`) — the deterministic complexity-floor formula. Each present `[floor]` signal contributes a candidate band of `C3`; the floor is the maximum triggered candidate band; the floor never exceeds `C3`. C4 is never floor-forced; it is reached only by judgment.
- `.claude/lib/model-routing/ModelRouting.psm1` (`Resolve-DelegationModel`) — the delegation-model selection formula (base `complexity_to_model` table, the `preferred` overlay, and the `disabled` clamp).

The runnable reference the destination runtime applies is the `.claude`-resident PowerShell module above; the repository validator remains the Python authority (`scripts/dev_tools/compute_complexity_floor.py` and `scripts/dev_tools/resolve_delegation_model.py`), pinned to the same `config/orchestration-routing.json` truth table by a static config-parity test.

End-to-end procedure:

1. **Parse the kickoff marker.** Read the session `model_budget.fable_policy` value (`disabled | available | preferred`) from the kickoff marker line. When the marker is absent, the value is `model_budget.fable_policy` in `config/orchestration-routing.json`, the single authority for the default. This is the only session-level model-budget switch.
2. **Assess `complexity_band` and record it.** For each assessed phase, judge the `complexity_band` against the `model_policy.complexity` signal catalog and anchors, then record a `complexity_assessments[]` entry `{ phase, band, floor, signals_present[], rationale, assessed_at }`. The recorded `floor` must equal `compute_complexity_floor(signals_present)`, and the assessed `band` must satisfy `band >= floor`. The floor is a lower bound only; it never raises a judgment or evaluates its merit.
3. **Run the per-delegation selection order.** For each delegation, resolve the model as `resolve_delegation_model(agent, complexity_band, fable_policy)`: the `table_model` is the `preferred` overlay value when (`fable_policy == "preferred"` and the agent is in the overlay set `{atomic-planner, prd-feature, feature-review, task-researcher}` and `band == "C3"`), otherwise the base `complexity_to_model[band]`. Under `fable_policy == "disabled"`, a `fable` `table_model` clamps to `model = "opus"` with `clamped_from = "fable"`. `atomic-executor` and `pr-author` C3 cells stay `opus` under every policy.
4. **Emit a routing receipt.** Record a `model_routing_receipts[]` entry `{ agent, phase, complexity_band, fable_policy, table_model, clamped_from | null, model }`. `table_model` is the pre-clamp lookup; `model` is the post-clamp result.

5. **Delegate with the resolved model.** Pass `model` equal to the receipt's `model` on the `Agent(...)` spawn call for that delegation. The orchestrator MUST NOT omit `model` on the spawn (an omitted `model` falls back to the delegate's frontmatter default — `opus` for most workers — which suppresses a `fable` or `sonnet` resolution), and MUST NOT hard-code `model=opus` in a way that overrides the resolved routing model. This applies to every fresh delegation, mirroring the resume-path rule ("delegate with `model` equal to the receipt's `model`") so both paths bind the spawn model to the routing receipt.

The `complexity_assessments[]` and `model_routing_receipts[]` invariants are enforced by `scripts/dev_tools/validate_orchestrator_state.py` per `.claude/rules/orchestrator-state.md`; both arrays remain additive (a checkpoint that predates model routing stays valid).

### Required-once-delegated invariant (`require_model_routing` mode)

The `validate_orchestrator_state_text(...)` validator accepts a `require_model_routing` mode (CLI flag `--require-model-routing`; MCP parameter `require_model_routing`). Under this mode the arrays stop being merely optional: once the checkpoint records at least one delegation (a well-formed `delegation_receipts[]` entry, or a `next_step` that names a delegating agent), every delegated agent must have a matching `model_routing_receipts[]` entry, each matched receipt's phase must have a `complexity_assessments[]` entry, and every present receipt/assessment must be consistent with the reference formulas. A delegation-free checkpoint imposes no requirement, so old checkpoints stay valid. The gate is implemented in `scripts/dev_tools/_orchestrator_state_model_routing_gate.py`; it reuses the per-entry validators and never reimplements `compute_complexity_floor` or `resolve_delegation_model`. Two enforcement layers consume it: the completion gate (`.claude/hooks/validate-orchestrator-output.ps1` passes `--require-model-routing` and surfaces failures as `MODEL_ROUTING_BLOCKED:`), and the pre-delegation deterrent (`.claude/hooks/enforce-model-routing-receipt.ps1`, presence-only). The MCP TypeScript surface performs the existence check only (delegated-agent set ⊆ routing-receipt-agent set); the Python validator is authoritative for per-receipt correctness.

**`fork` caveat.** A skill whose frontmatter `context` field holds the value `fork` inherits the parent model and ignores a model override. Model selection therefore applies to agent delegations, not to fork-routed skill invocations.

## PR Authoring (pr-author Handoff)

PR creation and PR body edits are delegated work, not orchestrator work. The orchestrator MUST NOT call `gh pr create` or `gh pr edit --body*` directly from the main thread; the `enforce-pr-author-skill.ps1` PreToolUse hook blocks those commands unless the `--body-file` argument resolves to a canonical `artifacts/pr_body_<N>.md` path with a matching, verified `artifacts/pr_body_<N>.receipt.json`.

The mandatory sequence is:

1. The orchestrator first refreshes the PR-context artifact via `mcp__drm-harness__collect_pr_context` (or the equivalent context-collection mechanism), which writes `artifacts/pr_context.summary.txt`. It calls the tool with `workspace_root` set to the item worktree and `target_ref` set to the head branch, so the summary is written beneath the item worktree even when the orchestrator runs in a coordinator session.
2. The orchestrator runs the orchestrator-state validator (`mcp__drm-harness__validate_orchestration_artifacts` or the equivalent repository-local validator CLI documented in `.claude/rules/orchestrator-state.md`) against `artifacts/orchestration/orchestrator-state.json --require-pr-creation-ready` and records the pass/fail result under a new `pr_author_preflight` field in the checkpoint, alongside `pr_author_receipt`: `{status ("pass"|"fail"), checked_at (ISO-8601 UTC), checkpoint_path, validator_command, output_summary}`. The orchestrator must not delegate to `Agent(pr-author)` when this preflight fails. The validator's full-lifecycle completion flag (`ci_gate`/`pr_gate`/routing-contract receipts) remains reserved for the post-PR/CI completion context (Step S9 / PR Creation Gate condition 6), not this pre-PR-creation preflight, because those values cannot exist before the first `gh pr create` of a branch.
3. The orchestrator then delegates PR creation and any PR body edits to `Agent(pr-author)`. The `pr-author` agent runs the `pr-author` skill to author the body, writes the body file `artifacts/pr_body_<N>.md` and the sibling receipt `artifacts/pr_body_<N>.receipt.json` with the shape `{skill, pr_body_path, number, sha256 (lowercase hex of the body bytes), context_summary_path, created_at (ISO-8601 UTC, strictly newer than `artifacts/pr_context.summary.txt` last-write)}`, issues `gh pr create --body-file artifacts/pr_body_<N>.md` (or `gh pr edit --body-file ...`), and reports the resulting PR URL or PR number. The delegation prompt MUST carry, on its own line, `Author-asserted autoclose issues: #<issue-num>`, where `<issue-num>` is the checkpoint `issue-num`, so the PR body emits `- Closes #<issue-num>` and the issue closes on merge. When the parallel kickoff that started this run carries a `Combined issues:` line (a combined parallel item, issue #1013), the same author-asserted line also lists every issue named on that `Combined issues:` line, after `#<issue-num>`, so the one PR closes every member issue. The line is omitted only when the checkpoint records no `issue-num`, or when `epic_mode` is true (an epic child whose integration PR owns the closing keyword). In every other case the `enforce-model-routing-receipt.ps1` Agent PreToolUse hook denies the `Agent(pr-author)` delegation with `MODEL_ROUTING_RECEIPT_BLOCKED: AUTHOR_ASSERTED_AUTOCLOSE_MISSING`.
4. The orchestrator records `pr_author_receipt` in the checkpoint, citing the body-file path and the receipt path that were verified.

When the pr-author agent runs outside the item worktree (its process directory is not the worktree that holds the item's `artifacts/` tree), it passes the absolute canonical path `<item worktree>/artifacts/pr_body_<N>.md` to `--body-file`. The `enforce-pr-author-skill.ps1` hook resolves the item worktree from `--head` and reads the PR context summary, the body, and the receipt beneath it; in that topology it denies a relative `--body-file` with `PR_BODY_PATH_NONCANONICAL`, because `gh` would read the relative path from its own process directory. In this coordinator-session topology the delegation prompt carries the line `branch: <branch>` naming the head branch, and pr-author derives the item worktree root itself from `git worktree list --porcelain` (the prompt carries no absolute path), following the `## Coordinator-Session Topology (issue #1011)` section of the pr-author agent and skill. The delegation runs without worktree isolation, because an isolated agent worktree refuses command text that names another worktree.

`Agent(pr-author)` is the mandatory delegate for PR creation and PR body edits. Direct `gh pr create`/`gh pr edit --body*` from the main thread is prohibited and is blocked by the hook. Before the five receipt checks, the `enforce-pr-author-skill.ps1` PreToolUse hook independently re-validates the orchestrator-state checkpoint against `--require-pr-creation-ready` (via an injectable `$Invoker` subprocess seam) and blocks with `ORCHESTRATOR_STATE_PREFLIGHT_FAILED` when the checkpoint is missing or invalid — this is the local, hook-level enforcement mechanism that closes the bypass path (it runs inside the same hook that already intercepts `gh pr create`/`gh pr edit`, not as a CI check). The PreToolUse hook then verifies the receipt in five ordered checks: canonical body-file path, receipt present, `number` match, `sha256` match against the body bytes, and `created_at` strictly newer than the context summary last-write.

The SHA-256 receipt is a policy-level integrity check, not a cryptographic or security boundary; any actor with `Write(/artifacts/**)` access can replace both the body file and its receipt together with a matching SHA-256. It binds the body bytes to the receipt, prevents accidental bypass, and requires a deliberate, documented act to circumvent.

## Evidence Location Authority

All evidence artifacts produced during orchestration MUST comply with the canonical scheme defined in `.claude/skills/evidence-and-timestamp-conventions/SKILL.md`. Evidence MUST be written to `<FEATURE>/evidence/<kind>/` only.

Permitted `artifacts/`-rooted sub-paths (non-evidence orchestration use only):
- `artifacts/orchestration/` — orchestrator state and checkpoints
- `artifacts/pr_context` — PR context artifacts
- `artifacts/reviews/` — review staging artifacts
- `artifacts/status/` — status update artifacts
- `artifacts/python/` — Python coverage and lcov outputs
- `artifacts/pester/` — Pester coverage outputs
- `artifacts/csharp/` — C# coverage outputs

All other `artifacts/` sub-paths (e.g., `artifacts/baselines/`, `artifacts/qa/`, `artifacts/coverage/`, `artifacts/evidence/`) are FORBIDDEN for evidence output and will be blocked by the `enforce-evidence-locations.ps1` PreToolUse hook.

## GitHub Actions Reusable Workflows

Every new CI gate in this repository ships as a callable reusable workflow named `_<name>.yml` that declares both `on: workflow_call:` and `on: workflow_dispatch:`. Orchestrator workflows (for example `pr-pipeline.yml`) reference these callees via `uses: ./.github/workflows/_<name>.yml` and contain no inline `steps:` of their own. Cross-job filesystem reliance is not implicit; any job that needs to share files with another job must use explicit `actions/upload-artifact` + `actions/download-artifact`. The GitHub Actions reusable-workflow nesting depth cap is 4; this repository uses one level of nesting and does not introduce additional levels without an explicit design review. See `.github/workflows/README.md` for the full per-stage dispatch and branch-protection rename procedure.

## Completion Requirements

The orchestrator must not report completion until:

1. All required artifacts for the selected workflow path are present on disk.
2. All validation gates (toolchain, acceptance criteria, audit artifacts) have passed.
3. The checkpoint file at `artifacts/orchestration/orchestrator-state.json` reflects the completed state.
4. The model-routing gate passes: `.claude/hooks/validate-orchestrator-output.ps1` runs the validator with `--require-model-routing` alongside `--require-complete` and refuses DONE with `MODEL_ROUTING_BLOCKED:` when a recorded delegation lacks a matching `model_routing_receipts[]` / `complexity_assessments[]` entry (see the required-once-delegated invariant under `## Model Selection`).

## Pre-Feature-Review Commit

Before delegating to the `feature-review` subagent, the orchestrator must:

1. Confirm the self-review: the lexicographically greatest `self-review.*.md` under `<FEATURE>/evidence/qa-gates/` exists and records no FAIL row. If it is missing or records a FAIL row, run a proportionate correction (one planner delegation and one combined preflight-and-execute executor delegation, as under `## Remediation Loop (R1–R5)`) that fixes the failing items and rewrites the self-review, then repeat this check before the commit.
2. Stage all modified and new files: `git add -A`.
3. Delegate to `Agent(commit-message)` to generate a conventional commit message from the staged diff. The agent is read-only and returns message text only; it does not commit.
4. Commit using the generated message: `git commit -m "<generated message>"`. The `git add` and `git commit` actions remain on the orchestrator.
5. Only after a successful commit may the orchestrator proceed to the `feature-review` delegation.

The review subagent compares against a base branch; uncommitted changes are invisible to the diff tool and cannot be audited.

Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. Run it before step 2, so the checked path list, not the implicit `git add -A` inclusion, decides which memory paths the commit carries.

## Post-Review Outcome Evaluation

After each `feature-review` delegation returns:

1. Locate `remediation-inputs.<timestamp>.md` in the active feature folder (match the highest ISO-8601 timestamp).
2. If no such file exists, treat as zero blocking findings and advance to the PR creation gate.
3. If the file exists, count lines matching `BLOCKING` or `Severity: Blocking` (case-sensitive). If count >= 1, enter the remediation loop. If count = 0, advance to the PR creation gate. This count rule applies unchanged when the file carries no `Review-Verdict:` line: a count of at least 1 is `REMEDIATION_REQUIRED` and every finding is treated as `autonomous`.
4. If the file carries a `Review-Verdict:` line, recompute the verdict from the `Remediability:` lines of the blocking findings (a blocking finding block without a `Remediability:` line counts as `autonomous`): no blocking finding is `PASS`; any `autonomous` finding is `REMEDIATION_REQUIRED`; otherwise any `external_dependency`, `policy_hold`, or `human_decision_required` finding is `HALT_NON_REMEDIABLE`; otherwise `AWAITING_CI`. The `remediation-inputs` file is authoritative; the optional `review-status:` token in the review result is a cross-check.
5. A mismatch between the declared and recomputed verdicts is a reviewer contract error: record it under `artifact_errors`, re-request the review once, and halt with `blocked_reason: "delegate_contract_incomplete"` if it persists.
6. Append a `remediation_loop.review_outcomes[]` entry (`verdict` plus one `findings[]` object with `remediability` per blocking finding) for every review, including `PASS`. Each `findings[]` object also records `scope` from the finding's `Finding-Scope:` line when that line is present.
7. Act on the verdict: `PASS` advances to the PR creation gate; `REMEDIATION_REQUIRED` enters the remediation loop with the plan scoped to the `autonomous` findings, carrying the non-remediable findings forward unchanged; `HALT_NON_REMEDIABLE` follows the halt branch; `AWAITING_CI` follows the wait branch.

Halt branch (`HALT_NON_REMEDIABLE`): set `blocked_reason` to the highest-precedence halt class present, append one `human_interaction.requirements[]` entry with `response: "halt"` for each halt class present (`external_dependency`, `policy_hold`, `human_decision_required`) describing the human action needed, leave `remediation_loop.completed_attempts` unchanged, write no cycle, create no remediation plan, and stop. The precedence is:

Halt precedence: human_decision_required > policy_hold > external_dependency

Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. Every halt, whatever its `blocked_reason`, commits memory before stopping.

Wait branch (`AWAITING_CI`): set `blocked_reason: "awaiting_ci"` and set `next_step` to the step that re-checks (`S7_feature_review` for a review-time wait, `S9_ci_green` for an S9 poll timeout). Record no `human_interaction.requirements[]` entry for a wait, write no cycle, and create no remediation plan. Poll within the existing bounded S9 interval and timeout; when the bound is exhausted, persist and stop. On resume, set `blocked_reason: "none"` and re-run the named step. For S9, the awaited run is identified by `ci_gate.head_sha` and `ci_gate.pr_pipeline_run_id` with `conclusion: "pending"`; for a review-time wait, the awaited workflow is named in the finding's `Remediability-Evidence:` line.

## Remediation Loop (R1–R5)

A bounded loop consisting of five steps. The attempt count is `remediation_loop.completed_attempts`, and `remediation_pass` equals `remediation_loop.completed_attempts`. The active cycle number is `completed_attempts + 1`, and `remediation.cycle_N` in `next_step` uses that number; `remediation_loop.current_cycle` is a record position in `cycles[]`, not a count. A halt or wait verdict never opens a cycle, and every cycle opened from a review records `opened_by_review`, the zero-based index of that `review_outcomes[]` entry.

Cycle accounting: a remediation attempt is complete when R3 execution finished (`execution_status: "complete"`) and the pre-R4 commit recorded a non-empty change set; only then set `candidate_applied: true` on that cycle and increment `completed_attempts`. A cycle that ends without a candidate (execution not started, execution failed, or an empty staged change set) records `candidate_applied: false` and consumes no number. It is followed by at most one re-plan under the same number when the executor output identifies an autonomous plan defect; otherwise reclassify the blocker (typically `external_dependency`) and halt. Two consecutive no-candidate cycles halt with `step6_status: "blocked_remediation_loop_limit"`. Local, CI-failure, merge-conflict, and parallel-drift cycles share the one count.

Remediation mode. Before R1, or before R3 for a light cycle, the orchestrator writes exactly one line into the cycle's `remediation-inputs.<timestamp>.md`: `Remediation-Mode: light`, `Remediation-Mode: proportionate`, or `Remediation-Mode: design`. The classification rule: a cycle is proportionate when every `autonomous` finding can be fixed without changing a spec acceptance criterion, a public interface, or the item's file inventory beyond the files already in the branch diff plus their tests and mirrors; otherwise the cycle is design. CI-failure findings are normally proportionate. `Remediation-Mode:` stays orchestrator-owned. The orchestrator writes `Remediation-Mode: light` only when the reviewer wrote `Remediation-Path: light` and every mechanically checkable condition holds: the finding count and classes, a `Finding-Scope: contained` line for each finding, a non-empty `## Light Fix Tasks` section and no other checkbox line, `opened_by_review` set, a prior cycle that was not light, and the detection rule below. Otherwise it writes `Remediation-Mode: proportionate` or `Remediation-Mode: design` by the rule above. It may move a cycle to a heavier mode and never to a lighter one, and CI-failure and merge-conflict cycles are never light. Each new cycle records `remediation_path` as `light` or `full`.

- **Proportionate cycle.** R1 is one `atomic-planner` delegation that writes a short remediation plan carrying a `## Pre-Mortem` section and a final self-review task. R2 and R3 run as one `atomic-executor` delegation: the executor runs single-pass preflight with in-place trivial fixes (`### Single-Pass Preflight` in `atomic-plan-contract`) and then executes the plan. Record `preflight: {iterations: 1, final_status: "clear"}` on the cycle before `execution_status`. If preflight finds a substantive defect, the executor stops with `BLOCKED at preflight (before [P0-T1])`, a plan delta, and no checked task; the orchestrator rewrites the mode line to `Remediation-Mode: design` and the cycle continues as a design cycle with one planner revision. The pre-R4 commit, R4, and R5 are unchanged.
- **Design cycle.** R1 to R5 run as listed below, and R2 follows the single-pass preflight and at-most-one-return rule.
- **Light cycle.** The threshold is the reviewer's: at most 3 blocking findings, every one `autonomous` with `Finding-Scope: contained`; no change to a spec acceptance criterion, a public interface, or the file inventory beyond the branch diff plus tests and mirrors; no change to a validator contract, hook decision, or production logic beyond the finding's named location; a review-opened cycle; and a prior cycle that was not light. Detection: as the last step before the execution delegation, record the cycle truthfully (`plan_path` naming the inputs file, `remediation_path: "light"`, `opened_by_review`, `execution_status: "in_progress"`, and no `preflight`) and validate the checkpoint through the repository-local Python CLI `scripts.dev_tools.validate_orchestration_artifacts` with its `orchestrator-state` subcommand, run through Poetry in module form in the item worktree, or through the MCP tool where the repository has no such CLI. Installed MCP applies invariant 8 only after the extension release that carries it is installed; until then the checkpoint is validated through the Python CLI, and a failed MCP checkpoint call records no receipt and is not repaired by editing the cycle. On that validation, an error naming that cycle means the route lacks invariant 8, so remove `execution_status`, set `remediation_path: "full"`, rewrite the mode line to `Remediation-Mode: proportionate` or `Remediation-Mode: design`, and continue at R1, after which `plan_path` names the remediation plan. No fix work has run at that point, so the record stays true. R1 and R2 do not run. R3 is one `atomic-executor` delegation with the inputs file as its plan and no preflight directive. If the executor stops with `BLOCKED at preflight (before [P0-T1])` before the first checked task, rewrite the mode line to `Remediation-Mode: design`, set `remediation_path: "full"`, remove `execution_status`, and enter the design chain at R1; `plan_path` then names the remediation plan, and no attempt number is consumed. The pre-R4 commit, R4, R5, cycle accounting (`candidate_applied` and `completed_attempts`), and the termination guard are unchanged. The cycle after a light cycle is full.

- **R1 — Remediation planning:** Delegate to `atomic-planner` with `remediation-inputs.<timestamp>.md` path as primary context. Receive `remediation-plan.<timestamp>.md` in the active feature folder.
- **R2 — Preflight clearance:** Delegate to `atomic-executor` for precondition validation only (no implementation), with the preflight directive in the delegation prompt. Trivial defects are fixed in place. If the executor returns `PREFLIGHT: REVISIONS REQUIRED`, return to R1 once and re-delegate to `atomic-planner` with the full `PREFLIGHT-DEFECT:` list; if the following preflight still reports a substantive defect, record `final_status: "blocked_preflight_iteration_limit"` on the cycle and halt per `.claude/skills/remediation-handoff-atomic-planner/SKILL.md`. Only after `PREFLIGHT: ALL CLEAR` may the orchestrator advance to R3.
- **R3 — Remediation execution:** Delegate to `atomic-executor` with full execution authorization. Test cadence follows `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill: the full test suite runs only at the `Phase 0 baseline` and in the final QA loop, a task check runs its test selection after each task, and each phase gate runs its unit stage over the union of the test selections of the phase's tasks.
- **Pre-R4 commit:** Stage all changes (`git add -A`), delegate to `Agent(commit-message)` to generate a commit message from the staged diff (the agent returns message text only and does not commit), then commit with the generated message. The `git commit` action remains on the orchestrator. Advance to R4 only after a successful commit.
- **Pre-R4 memory commit:** Run the sequence of `## Agent Memory Commit Points` for this commit. A pre-R4 change set that holds only `.claude/agent-memory/` paths is not a remediation candidate.
- **R4 — Re-audit:** Delegate to `feature-review` with the same inputs as the original review (resolved base branch, feature folder, refreshed PR context artifacts, acceptance-criteria source). No scope narrowing. The canonical issue number line must be included.
- **R5 — Loop-exit decision:** Evaluate the re-audit per Post-Review Outcome Evaluation. If it produces zero blocking findings, exit the loop and advance to the PR creation gate. If its verdict is `HALT_NON_REMEDIABLE` or `AWAITING_CI`, follow the halt or wait branch instead of opening the next cycle. Otherwise, record the cycle's `candidate_applied` value and the resulting `completed_attempts` in the checkpoint and return to R1.

**Termination guard:** Halt after three completed attempts: when `remediation_loop.completed_attempts` equals 3 and the latest verdict is not `PASS`, the orchestrator records `step6_status: "blocked_remediation_loop_limit"` in the checkpoint and halts. No further automation is attempted.

## Issue Number Consistency

The canonical issue number is derived once from the active feature folder name: extract the trailing integer from the folder base name (e.g., `2026-04-26-push-down-claude-customizations-162` yields `162`). Record as `issue-num` in the checkpoint; the hyphenated key is the one listed in `.claude/rules/orchestrator-state.md` under `## Required Top-Level Keys`.

Every delegation prompt to a receipt-gated subagent type — `atomic-planner`, `atomic-executor`, `feature-review`, `task-researcher`, `prd-feature`, and `pr-author` — must include the line:

> `Canonical issue number for this feature is <issue_num>. All artifact content, file paths, and cross-references must use this number.`

Each such prompt also carries a `branch: <name>` label naming the branch checked out in the item's worktree, written as the first `branch:` occurrence in the prompt. Before promotion assigns an issue number, the branch label alone is required. Three gates, `enforce-model-routing-receipt.ps1`, `enforce-prd-feature-before-planner.ps1`, and `enforce-orchestration-preimplementation-gate.ps1`, identify the item from these two lines: they deny a gated delegation they cannot identify rather than checking it against whichever checkpoint occupies the calling session's root, and they never use a feature-folder path to choose the worktree, because a merged feature folder exists in every checkout branched from main.

The same two lines are required on every delegation to an implementation agent (`python-typed-engineer`, `powershell-typed-engineer`, `typescript-engineer`, `csharp-typed-engineer`, and `atomic-executor`) and on every `Agent(orchestrator)` delegation that carries no epic-mode, parallel-mode, or preparation-mode kickoff marker. `enforce-orchestration-preimplementation-gate.ps1` resolves such a delegation's worktree from these lines and denies it with `TARGET_WORKTREE_NOT_DERIVABLE` when neither line is present, or with `TARGET_WORKTREE_AMBIGUOUS` when the lines disagree or match more than one live worktree.

If a subagent artifact references a different issue number, the orchestrator rejects it, requests correction, and records the discrepancy under `artifact_errors` in the checkpoint. Issue numbers named on a `Combined issues:` line of a parallel kickoff (issue #1013) are permitted cross-references to the combined item's member issues, not discrepancies.

## Step S9 — CI Green Gate

`S9_ci_green` runs after `S8_create_pr` and before any DONE transition. It is the structural guarantee that the orchestrator observes what GitHub Actions produces against the live PR head SHA before writing DONE. S9 applies to every feature, not only features that modify CI paths.

S9 procedure:

1. Resolve the live PR head SHA for the feature branch (`gh pr view --json headRefOid` or equivalent).
2. Invoke `gh pr checks --json bucket,name,state,link,workflow` (or an equivalent JSON-emitting command) against that head SHA. The query covers every check on the head SHA for every PR, whether or not branch protection marks the check as required. `gh` is the only sanctioned channel for querying GitHub Actions state.

   No-checks rule: when `gh pr checks` fails with a `no checks reported` error, that error is never treated as green for any PR. On a non-epic PR the gate stays `pending` and step 4 continues the bounded poll. On an epic child, step 3 runs the parser with `-ChecksJson '[]'` and `-RequireWorkflow CI`, which returns `pending`. The parser is never run with `-ChecksJson '[]'` without `-RequireWorkflow CI`, because its default path returns `success` for an empty set.

   Epic-child rule: when the PR base branch is an `epic/<slug>-integration` branch (checkpoint `epic_mode` is `true`), the step 2 query is the same unfiltered query; integration branches carry no required-status-check protection. An empty check list is not accepted as green for such a PR: the gate must observe at least one check whose `workflow` is `CI` against the child head SHA, and every observed `CI` check must succeed before `ci_gate.conclusion` is accepted as `success`. Every check returned by the unfiltered query counts: a failing or cancelled non-`CI` check fails the gate, and a pending one keeps it pending. Step 3 enforces this rule by passing `-RequireWorkflow CI` to the parser, which never returns `success` until at least one passing `CI` check is observed. When `gh pr checks` fails with a `no checks reported` error on the child branch, step 3 runs the parser with `-ChecksJson '[]'`; that error is never treated as green, and the parser returns `pending` for it.

   Dispatch fallback (issue #1130): when no check whose `workflow` is `CI` exists on the child head SHA, for example because the repository's `CI` workflow does not list `epic/**` in its `pull_request` branches, run `gh workflow run CI --ref <child branch>` once for that head, locate the dispatched run with `gh run list --commit <head> --workflow CI --json databaseId,event,headSha,createdAt`, record its `databaseId` as `ci_gate.dispatch_run_id`, and then poll as in step 4. The dispatch is not repeated for the same head; a later head with no `CI` check is dispatched once again. Only a workflow named `CI` is accepted; a differently named workflow does not satisfy the gate.

3. Parse the JSON by running `pwsh -NoProfile -File .claude/lib/ci-gate/Invoke-CiGateParser.ps1 -ChecksJson <checks-json> -HeadSha <head-sha>`, appending `-RequireWorkflow CI` when `epic_mode` is `true`. The parser emits the `ci_gate` object defined below and derives `ci_gate.conclusion` over the queried checks (every check on the PR head SHA, for every PR): `success` when every queried check passed or was skipped, `failure` when any queried check failed or was cancelled, and `pending` when any queried check is still in progress. With `-RequireWorkflow CI`, the parser returns `pending` instead of `success` until at least one check whose `workflow` is `CI` has passed.
4. Poll with a bounded interval and a documented total timeout while `conclusion == "pending"`. When the timeout is exhausted, record the timeout as a finding with `Remediability: awaiting_ci` in `remediation-inputs.<timestamp>.md` and follow the wait branch in Post-Review Outcome Evaluation (`blocked_reason: "awaiting_ci"`, `next_step: "S9_ci_green"`); `step9_status` stays `pending`. A poll timeout does not enter the remediation loop.
5. Write the `ci_gate` object (with `dispatch_run_id` added when the dispatch fallback ran) and `last_verified_ci_sha` to the checkpoint, and set `step9_status` to `passed` only when `ci_gate.conclusion == "success"` AND `ci_gate.head_sha` equals the current PR head SHA.
6. If the checkpoint's `epic_mode` is `true`, execute `gh pr merge --merge <PR>` merging the feature branch into `epic_context.integration_branch` (already the PR's base branch per the epic-mode `--base` override applied at S8). The merge gate verifies the run before it allows this merge (issue #1130): `.claude/hooks/enforce-epic-merge-gate-child-ci.ps1` requires `ci_gate.head_sha` to equal the live PR head and the newest `CI` run on that head to be a completed, successful `pull_request` run or the `workflow_dispatch` run recorded in `ci_gate.dispatch_run_id`; otherwise it denies with `EPIC_CHILD_CI_NOT_VERIFIED`. On success, record `epic_merge: { merge_commit_sha, target_branch, merged_at }` in the checkpoint. On failure due to merge conflict (non-mergeable PR), do not retry blindly: convert the conflict into a synthetic Blocking finding per "Merge-Conflict Remediation" below and re-enter the standard R1–R5 remediation loop; do not proceed to DONE. Merge confirmation (issue #952): a zero exit from `gh pr merge` does not prove a merge when the base branch uses a merge queue, so `epic_merge.merge_commit_sha` is recorded only after the merge is confirmed by polling and ancestry check. Read the pull-request state every 30 seconds, for at most 90 minutes, with the `gh api graphql` query and `.claude/lib/ci-gate/Invoke-MergeConfirmationParser.ps1` exactly as step 3 of `## Per-Item Merge to Main (Merge-on-Green)` in `.claude/skills/parallel-orchestrate/SKILL.md` defines them; on `merged`, run `git fetch origin <integration_branch>` and confirm that `git merge-base --is-ancestor <merge-commit-oid> origin/<integration_branch>` exits 0 before recording `epic_merge`. When the 90 minutes are exhausted, record a finding naming `awaiting_merge_queue` with `Remediability: awaiting_ci` in `remediation-inputs.<timestamp>.md` and follow the wait branch (`blocked_reason: "awaiting_ci"`, `next_step: "S9_ci_green"`). A `not_queued` outcome whose `mergeable` value is `CONFLICTING` follows "Merge-Conflict Remediation"; any other `not_queued` outcome enters `## Remediation Loop — CI-Failure Handling`; a `closed` outcome halts the run with a failure. `gh pr merge` is never re-issued in a loop after `not_queued`.
7. Standalone merge-on-green (issue #997). This step applies only when the checkpoint's `epic_mode` is absent or `false`, no `Parallel mode: true` marker was supplied in the kickoff, the route requires S9 (the `preparation` route never merges), and the PR base branch is `main`. After step 5 records `step9_status: "passed"` and after every CI-dependent acceptance criterion is checked off and S9 has re-run against the final head, execute `gh pr merge --merge <PR> --match-head-commit <ci_gate.head_sha>`. The merge gate (`.claude/hooks/enforce-epic-merge-gate.ps1`) allows this command through its green-CI branch only when the checkpoint records `pr_gate.pr_number` equal to `<PR>` and the live PR head equals `ci_gate.head_sha`. A zero exit does not prove a merge: confirm it with the step 3 procedure of `## Per-Item Merge to Main (Merge-on-Green)` in `.claude/skills/parallel-orchestrate/SKILL.md` (the `gh api graphql` query and `.claude/lib/ci-gate/Invoke-MergeConfirmationParser.ps1` every 30 seconds for at most 90 minutes; on `merged`, `git fetch origin main` and `git merge-base --is-ancestor <merge-commit-oid> origin/main` exiting 0). Record `pr_merge: { merge_commit_sha, target_branch, merged_at }` in the checkpoint only after that confirmation. Exhausted polling, `not_queued`, and `closed` outcomes are handled as in step 6, and `gh pr merge` is never re-issued in a loop after `not_queued`. A parallel item never merges itself: the parallel parent performs every item merge, and the child records `parallel_mode: true` so the gate declines. The merge gate's parallel exclusion is best-effort, because the `Parallel mode: true` marker is not visible to a Bash hook, so this step relies on the kickoff marker as well as on the gate.

CI-dependent acceptance criteria: when the item has acceptance criteria whose verification requires the result of CI on the PR head, the item's own orchestrator run owns their check-off, and a parent or coordinating session never commits them from its own root. After step 5 records `ci_gate.conclusion == "success"`, check off each CI-dependent criterion in the item's own worktree, commit, push to the PR branch, and re-run S9 from step 1 against the new head SHA, so that `ci_gate.head_sha` equals the final PR head before DONE. In epic mode this completes before step 6 merges. A failed re-run enters `## Remediation Loop — CI-Failure Handling` below; the shared `remediation_loop.completed_attempts` count and its halt after three completed attempts are unchanged.

Runtime-tier coverage gate (issue #1244): when the tier evidence of the item records T6 for a suite, after step 5 records `ci_gate.conclusion == "success"`, S9 runs Invoke-TestCadence.ps1 compare -HeadRunId with the PR-head CI run id over that run's coverage artifacts and the CI baseline evidence of the suite, writes the comparison evidence to the feature folder's `evidence/qa-gates/` file whose name starts with ci-coverage-gate. and the clock-read timestamp, and records step9_status as passed only when the compare command exits 0. A compare exit 1 is a synthetic Blocking finding handled by ## Remediation Loop — CI-Failure Handling. A compare exit 3 on a completed run (COMPARE_ARTIFACT_MISSING) is also a synthetic Blocking finding, and its remediation runs the local full run with coverage for that suite as the coverage gate. No checkpoint key is added.

DONE is not written while `step9_status` is anything other than `passed`.

Child CI opt-out (issue #1233): a child records `child_ci: "integration_only"` at its first checkpoint write when its delegation prompt carries the separate line `Child CI: integration_only.`. Under `epic_mode: true` and that key, S9 resolves the live head and base with `gh pr view --json headRefOid,baseRefName`. When the base is not exactly `epic_context.integration_branch`, or is `main`, the opt-out does not apply and steps 1 to 6 run unchanged. Otherwise S9 does not query checks as a gate and never dispatches `CI` for the child head: it writes `<feature-folder>/evidence/qa-gates/local-qc-gate.<timestamp>.md` from the final QA artifacts (a `Timestamp:` line, the line `Head: <reviewed head>`, and an `EXIT_CODE:` line whose first occurrence is `0`), commits and pushes it on the PR branch, records `local_qc_gate` and `step9_status: "passed"` with `ci_gate` absent, and step 6 merges; the merge gate verifies the record and the file at the live head and denies a failure with `EPIC_CHILD_LOCAL_QC_NOT_VERIFIED`. The opt-out requires `review_mode: "concurrent"`; a resumed sequential run stays `per_child`. Under the opt-out, `local_qc_gate` meets the CI conditions of item 5 of `## Concurrent Review and CI (review_mode)`, and item 11 compares the cross-check rows with the local final-QC evidence instead of `gh pr checks`. CI-dependent acceptance criteria are listed as pending integration CI and do not block the child's DONE.

Fast mode (issue #1246): an epic child whose delegation prompt carries the line `Fast mode: true.` after `Child CI: integration_only.` records `fast_mode: true` and `child_ci: "integration_only"` at its first checkpoint write and runs with `review_mode: "concurrent"` although its route opens no pull request; the review runs at the pushed head. S8 opens no pull request: there is no pr-author delegation, the checkpoint records `step8_status: "not-applicable"`, no `pr_gate` is written, and `collect_pr_context` runs against the integration base for the review. S9 writes and commits the `local-qc-gate.<timestamp>.md` evidence file exactly as the child CI opt-out does, pushes the branch with `git push -u origin <branch>`, records `local_qc_gate` and `step9_status: "passed"`, and does not merge: the S9 merge step is a no-op, and the epic orchestrator merges the pushed head into the integration branch. The bounded return reports `merge_status: "worktree_created"`, `pr_number: null`, and `merge_commit_sha: null`, and the parent reads the final pushed head from `refs/remotes/origin/<branch>`.

## Checkpoint Schema — CI Gate Fields

The orchestrator checkpoint (`artifacts/orchestration/orchestrator-state.json`) is extended with:

- a top-level `ci_gate` object containing:
  - `head_sha` — the PR head SHA that the queried checks were observed against.
  - `pr_pipeline_run_id` — the GitHub Actions run id for the PR Pipeline.
  - `pr_pipeline_run_url` — the URL of that run.
  - `conclusion` — one of `success`, `failure`, `pending`.
  - `verified_at` — ISO-8601 timestamp of when S9 recorded the result.
  - `dispatch_run_id` — optional; the `databaseId` of the `CI` run that the S9 dispatch fallback started on an epic child head (issue #1130), a positive JSON integer. The merge gate accepts a `workflow_dispatch` run only when its id equals this value; the validators check required keys only and tolerate it.
- a top-level `last_verified_ci_sha` — the most recent head SHA for which S9 recorded a result.
- a top-level `step9_status` — an enumeration with at minimum the values `pending`, `passed`, `failed_remediation_required`, and `blocked_ci_loop_limit`.
- a top-level `epic_merge` object (populated only in epic mode) containing:
  - `merge_commit_sha` — the merge commit SHA produced by merging the feature branch into `epic_context.integration_branch`.
  - `target_branch` — the integration branch the feature branch was merged into.
  - `merged_at` — ISO-8601 timestamp of when S9 step 6 recorded the merge.
- a top-level `pr_merge` object (populated only by a standalone S9 step 7 merge, issue #997) containing:
  - `merge_commit_sha` — the merge commit SHA confirmed on `main`.
  - `target_branch` — the base branch the pull request merged into (`main`).
  - `merged_at` — ISO-8601 timestamp of when S9 step 7 recorded the confirmed merge.

  Like `epic_merge`, `pr_merge` is not read by any validator; it is an unvalidated record.

Child CI opt-out (issue #1233): an epic child adds the top-level `child_ci` (`per_child` or `integration_only`; absent means `per_child`) and, under `integration_only`, records in place of `ci_gate` a top-level `local_qc_gate` object containing `conclusion` (`success`), `head_sha` (the reviewed head), `evidence_path` (the repository-relative path of the committed local-QC evidence file), and `verified_at` (ISO-8601 UTC time at which S9 recorded the result).

Illustrative shape:

```jsonc
{
  "completed_steps": ["...", "S8_create_pr", "S9_ci_green"],
  "step9_status": "pending|passed|failed_remediation_required|blocked_ci_loop_limit",
  "ci_gate": {
    "head_sha": "<sha>",
    "pr_pipeline_run_id": "<id>",
    "pr_pipeline_run_url": "<url>",
    "conclusion": "success",
    "verified_at": "<iso8601>"
  },
  "last_verified_ci_sha": "<sha>"
}
```

### Backward compatibility

A checkpoint that predates this schema and has no `ci_gate` object (or no `step9_status`) is treated as `step9_status: "pending"`. Missing CI-gate fields are never interpreted as `passed`; the gate fails closed. The orchestrator runs S9 to populate the fields before any DONE transition.

## Remediation Loop — CI-Failure Handling

When S9 records `step9_status: "failed_remediation_required"` (a failed check; a poll timeout follows the wait branch per S9 step 4):

1. The failed-check log from `gh run view <run-id> --log-failed` is written as `remediation-inputs.<timestamp>.md` in the active feature folder.
2. The failure is converted to a synthetic finding with severity `Blocking` that identifies the failing check by name and the failing job by URL.
3. The existing R1-R5 remediation loop processes that finding exactly as it processes a local blocking finding. No new loop is introduced. The inputs file carries `Remediation-Mode: proportionate` unless the fix requires changing a spec acceptance criterion, a public interface, or the file inventory beyond the branch diff plus tests and mirrors, in which case it carries `Remediation-Mode: design`.
4. CI-failure cycles share `remediation_loop.completed_attempts` with local-finding cycles; a CI-failure finding stays `autonomous`, and the active cycle number is `completed_attempts + 1`.
5. The shared guard applies: after three completed attempts without a passing result, the orchestrator records `step9_status: "blocked_ci_loop_limit"`, does not write DONE, and halts. No further automation is attempted.

## Merge-Conflict Remediation

This section applies wherever a merge conflict would become a synthetic Blocking finding: S9 step 6 for a non-mergeable pull request, the fan-in and early-start conflict handling of the epic-orchestrate skill, and the per-item merge-conflict handling of the parallel-orchestrate skill (issue #1156). A regenerate path runs first for a conflict confined to generated files; the existing procedure is its fallback.

1. **Capture.** Before it changes the worktree, the orchestrator captures the conflicted-file list from the failed merge and keeps it with the attempt record.
2. **Config.** The regenerate path is configured by `config/orchestration-regeneration.json` in the feature worktree. The file is repository-local and never bundled. Its rules: version is the JSON integer 1; regeneration is an object or null; command is a non-empty array of non-empty strings; paths is a non-empty array of path patterns, and a paths entry with a backslash, a leading slash, a drive letter and colon, an empty, dot, or dot-dot segment, or a square bracket is rejected; idempotency_check is a non-empty array of non-empty strings; unit_gate is a non-empty array of argv arrays; no other key is allowed inside regeneration; any violation yields config_invalid.
   An absent file, an absent regeneration key, or regeneration: null yields no_config and today's behavior.
   At start, argv[0] resolves to an application through PATH (and PATHEXT on Windows), a resolved .cmd or .bat file runs through ComSpec /d /c, and a batch path holding a double quote or one of & | < > ^ %, or a batch argument holding whitespace, a double quote, or one of & | < > ^ % ( ), is refused before the start.
3. **Invocation.** When the file is absent, the orchestrator does not invoke the entry point, and today's procedure runs unchanged. Otherwise it fetches the incoming branch and runs `pwsh -NoProfile -File .claude/lib/regeneration/Invoke-RegenerationPath.ps1 -Mode Merge -MergeRef <remote-tracking ref> -Trigger <trigger>` from the feature worktree root, with `-Trigger integration_sync` for an incoming integration branch and `-Trigger main_sync` for an incoming `origin/main`. The entry point prints one JSON object; exit 0 is a prepared merge, 3 a fallback, 1 a git or process failure, and 2 a usage error. For a config_invalid result, config_errors are recorded under the checkpoint's artifact_errors.
4. **Classification.** The entry point merges without committing, derives the paths changed on both sides since the single merge base, and classifies them: `all_match`, when every path matches a declared pattern, selects the regenerate path; `no_config`, `config_invalid`, `multiple_merge_bases`, `empty_set`, and `unmatched_path` each select the fallback.
5. **Regenerate path.** On exit 0 the merge is in progress with every result staged. The orchestrator runs the phase-gate unit stage over the test selection of the paths the merge changed when unit_gate is not_run, as the sync check of `## Test Cadence (Mandatory)` in the `atomic-plan-contract` skill states, through the launcher of `## Test Isolation Checks` in the execution-environment brief.
   When the entry point reports unit_gate not_run and that unit stage passes, the orchestrator sets the event's unit_gate to pass before appending it.
   It writes a new evidence file at evidence/qa-gates/regeneration-delta.<timestamp>.md under the feature folder, the path returned by `Get-RegenerationEvidencePath -FeatureFolder <feature folder> -Timestamp <stamp>`, and it never edits an existing evidence file.
   The evidence file keeps evidence_text unchanged, including unit_gate=not_run.
   It commits with `git commit -F <message file>`, pushes the merge commit, appends the event to regeneration_events[] and the review outcome, whose review_kind is `regeneration_delta`, to remediation_loop.review_outcomes[], each with head_sha equal to the pushed head, and re-runs S9 on the new head.
   The entry point returns head_sha null and evidence_path null in event and review_outcome; the orchestrator sets head_sha to the pushed head and evidence_path to the Get-RegenerationEvidencePath value on both objects and writes evidence_text as the evidence file content.
6. **Failure and fallback.** Any decision other than regenerate, and any failure of the unit gates, the evidence write, or the commit, ends the attempt. The entry point restores the worktree before it exits with 3 or 1, and a failure after the entry point exits runs git merge --abort.
   The orchestrator then appends a regeneration_events[] entry with outcome fell_back: after exit 3 or 1 it appends the returned event, and after a later failure it appends the returned event with outcome fell_back, head_sha null, and evidence_path null.
   Then today's procedure runs unchanged from its first step: a fresh merge, the synthetic Blocking finding, and the R1-R5 loop.
7. **Attempt accounting.** The regenerate path consumes no remediation attempt, writes no remediation_loop.cycles[] entry, and leaves completed_attempts unchanged on success or fallback. A fallback cycle consumes an attempt exactly as today, so the three-attempt guard and invariant R7 are unchanged.

Additive index pass (issue #1248). When a fresh `git merge --no-commit` of the incoming branch leaves conflicts, and before the conflicted-file list becomes a synthetic Blocking finding, the orchestrator calls `mcp__drm-harness__resolve_additive_index_conflicts` with `workspace_root` set to the feature worktree. The tool unions purely additive index conflicts (default `**/MEMORY.md`), stages each resolved path, and creates no commit. When its result lists no `refused` path and `git diff --name-only --diff-filter=U` is empty, the orchestrator commits the merge with `git commit -F <message file>`, pushes, and re-runs S9; this consumes no remediation attempt. Otherwise, and when the tool is unavailable (an installed extension older than the release that carries it), today's procedure runs unchanged for the conflicted paths that remain.

## Concurrent Review and CI (review_mode)

This section applies to a run whose checkpoint records `review_mode: "concurrent"` (issue #1097). The feature review and CI then run at the same time on an open pull request, and the merge waits for both. A run without that value is sequential and follows every other section of this skill unchanged.

1. **New-run default.** The first checkpoint write of a new run records `review_mode: "concurrent"` when the route opens a pull request and the target worktree holds the guard file `.claude/hooks/enforce-epic-merge-gate-review.ps1`. Without that file the run stays sequential, because a skill newer than its hooks would otherwise stop at readiness.
2. **Resume.** A run that resumes a checkpoint without the key stays sequential, and the key is never added on resume. A sequential run follows every other section unchanged.
3. **Sequence.** The local parallel test run passes; commit, with the steps of `## Pre-Feature-Review Commit` running here, before the pull request; open the pull request; a run with a ledger entry commits the entry's pull-request number next, before reading `head_sha`; run the `feature-review` delegation and CI together; join; merge.
4. **Recording.** Every `remediation_loop.review_outcomes[]` entry carries `head_sha`: the full lowercase head of the pushed branch, read before the review delegation.
5. **Join.** The merge proceeds only when all of these hold: the last `review_outcomes[]` entry has verdict `PASS` at a current head; `ci_gate.conclusion` is `success` at the live head; and a `CI full run` check with conclusion `success` exists at the reviewed head, or at an ancestor of it whose diff to the reviewed head lists only `feature-folder` paths. A reviewed head is current when it equals the live head, or when it is an ancestor of the live head and the diff between them lists only `feature-folder` paths; this is the rule of the merge guard. The `CI full run` check is required because a docs-only head reports success without the heavy suites.
6. **Moved conditions.** Conditions 1 and 2 of `## PR Creation Gate` apply at the join, not before the pull request. S9 steps 6 and 7, and DONE, run only after the join. A parallel child still never merges itself.
7. **Re-entry.** Any code push after a `PASS`, including a CI fix or a merge of `origin/main`, is a stale head and requires a new review and a new S9 pass. Commits inside `feature-folder`, such as review artifacts and stage-timing evidence, do not. Ledger back-fills lie outside `feature-folder`, so they land before the review starts. After a completed regenerate path, its regeneration_delta outcome is the new review for the new head.
8. **Portable handoff.** The destination projection is a closed key set and drops `review_mode`, so a concurrent run is not handed off between pull-request creation and the join.
9. **Validators and deny codes.** Readiness stops rejecting `step7_status: pending` only under the key, and `require_complete` then requires the last `PASS` entry with `head_sha`. The TypeScript rule reaches the MCP validator only after an extension release. Until then installed MCP accepts a checkpoint that the PowerShell stop hook and the Python CLI reject, so check a concurrent checkpoint with the repository-local Python validator CLI, in its `orchestrator-state` mode with `--require-complete`. The merge guard denies with `REVIEW_GATE_NOT_PASSED`, `REVIEW_GATE_HEAD_STALE`, or `REVIEW_GATE_HEAD_UNRESOLVED`, each after the token `EPIC_MERGE_GATE_BLOCKED`. The merge is issued as its own Bash call, and any other form is denied with `REVIEW_GATE_HEAD_UNRESOLVED`.
10. **Step order.** `completed_steps` stays in canonical order, because `.claude/hooks/enforce-checkpoint-monotonic.ps1` denies a checkpoint Write that lists `S8_create_pr` before `S7_feature_review`. When the review completes, insert `S7_feature_review` before the existing `S8_create_pr` entry; do not append it. A later review adds no second entry. `step8_status` is `in_progress` at pull-request creation, because readiness rejects `pending`, and it stays `in_progress` until the join, because `.claude/hooks/enforce-completion-consistency.ps1` reads `completed` there as a completion claim and denies a checkpoint Write whose `ci_gate.conclusion` is not `success`. A `completed` value would therefore deny the `ci_gate` write of every re-entry.
11. **CI cross-check.** The policy audit carries `## CI Cross-check`, with one row per CI check whose result the review relies on. At the join, compare each row with `ci_gate` and with `gh pr checks` at the live head. A row is a mismatch when its check is not reported, when its outcome differs (a `cancelled` check counts as `fail`), or when its head differs from the `head_sha` of the last `review_outcomes[]` entry. Each mismatch becomes a synthetic Blocking finding with `Remediability: autonomous` in a new `remediation-inputs.<timestamp>.md`, and one `review_outcomes[]` entry `{verdict: "REMEDIATION_REQUIRED", head_sha, findings: [{remediability: "autonomous"}, ...]}` is appended, so the merge guard denies with `REVIEW_GATE_NOT_PASSED`. That cycle is never light and carries `Remediation-Mode: proportionate`. An absent or empty section is a reviewer contract error under step 5 of `## Post-Review Outcome Evaluation`. A sequential run records the table, and S9 alone gates it. The control is policy-level (decision D10). The cross-check applies to feature-review outcomes only; a regeneration_delta outcome is not cross-checked.

## PR Creation Gate

The orchestrator must not create a PR, push a branch for PR purposes, or report work complete until all six conditions are simultaneously true:

1. `blocking_findings_resolved: true` — the most recent `feature-review` produced zero blocking findings.
2. The AC verification artifact (`p14-acceptance-criteria-checkoff.md` or equivalent) confirms all acceptance criteria pass.
   A CI-dependent acceptance criterion, one whose verification requires the result of CI on the PR head, cannot pass before CI exists: condition 2 is satisfied when every other criterion passes and each CI-dependent criterion is listed as pending-CI in the AC verification artifact. Pending-CI criteria are checked off under S9 before DONE. This clarifies condition 2 and adds no condition.
3. The mandatory toolchain passed in its most recent run on the branch (no linting/type-check/test failures).
4. The checkpoint `next_step` is `S8_create_pr` (precondition to entering S9).
5. PR body produced via the pr-author handoff: `artifacts/pr_body_<N>.md` exists with a matching `artifacts/pr_body_<N>.receipt.json`, created with `--body-file`.
6. `ci_gate.conclusion == "success"` AND `ci_gate.head_sha == current head SHA of the PR branch`. DONE is not written while either sub-condition is false.
   Child CI opt-out (issue #1233): under `child_ci` `integration_only`, the condition is met by `local_qc_gate` with `conclusion` `success` and `head_sha` equal to the reviewed head of the last `review_outcomes[]` entry, which the merge gate proves current, in place of `ci_gate`.
7. `epic_mode` is `false`, OR (`epic_mode` is `true` AND the integration-branch merge (`gh pr merge --merge`) has completed and `epic_merge.merge_commit_sha` is recorded in the checkpoint). `epic_merge.merge_commit_sha` is recorded only after the merge is confirmed by polling and ancestry check (S9 step 6). In a standalone run whose route requires S9 (issue #997), DONE additionally requires `pr_merge.merge_commit_sha`, recorded only after the S9 step 7 merge is confirmed; the `preparation` route never merges.

Fast mode (issue #1246): a fast-mode epic child opens no pull request, so conditions 5 and 7 do not apply: no pr-author receipt is written, and the child does not merge. The child records `review_mode: "concurrent"`, `step8_status: "not-applicable"`, and `local_qc_gate`, pushes with `git push -u origin <branch>`, and returns `merge_status: "worktree_created"`, `pr_number: null`, and `merge_commit_sha: null`; the epic orchestrator reads the pushed head from `refs/remotes/origin/<branch>`.

This gate is non-negotiable. Each condition is independently verified before PR creation proceeds. Conditions 1-4 are unchanged from the prior contract; conditions 5-7 (receipt handoff, CI-green gate, and epic-mode merge-on-green gate, with the standalone merge of S9 step 7 for a standalone run) are additive.

### Adding One Non-Code Root File

A change that adds one non-code file at the repository root, for example `LICENSE`, uses the existing small route; no gate or hook changes for it, and the preimplementation gate admits the staging only after the checkpoint is ready. The steps are:

1. Promote an issue for the change through the MCP promotion tools.
2. Run the small route of this skill until the checkpoint is ready (`issue-num`, `feature-folder`, `route_id`, and `lifecycle_ready: true`).
3. Write the file.
4. Stage and commit the file.
5. Open the pull request through `pr-author`.

A change that adds or edits only records (intake records under `.dev/potential/`, new promoted folders, follow-ups in a finished folder, or agent memory) needs no checkpoint: use the records route in `## Committing Promotion Records` of `.claude/skills/feature-promotion-lifecycle/SKILL.md` (issue #1296).

## Review Verdict Status (review/verdict)

After a review returns PASS for the current pull-request head, the orchestrator posts the commit status context `review/verdict`, state `success`, on that head through `gh api repos/{owner}/{repo}/statuses/{sha}`, with a description that names the review artifact (decision D16, issue #1097). The orchestrator does not compose the call; it runs the entry point, which checks the rules below and issues the one POST only when they hold:

```text
pwsh -NoProfile -File .claude/lib/review-verdict/Invoke-ReviewVerdictStatus.ps1 -Mode Review -PrNumber <PR> -ReviewArtifact <feature-folder>/policy-audit.<timestamp>.md
```

`Invoke-ReviewVerdictStatus.ps1` exits 0 when it posted, 3 when the head is not eligible (no POST, and a `REVIEW_VERDICT_NOT_ELIGIBLE:` code on stderr), 1 on a read, git, or gh failure, and 2 on a usage error.

1. **When to post.** Post after every PASS once the pull request exists and the review records are committed and pushed: after `## Post-Review Outcome Evaluation` advances a PASS, after R5 exits on PASS, and at the join of `## Concurrent Review and CI (review_mode)`. Every `remediation_loop.review_outcomes[]` entry records `head_sha`, the head the review ran against, in every review mode, because the entry point reads the `head_sha` of the last entry.
2. **New push.** The status belongs to one commit, so a new push leaves the new head without the status, and review must pass again before the status is posted on that head. A merge of `origin/main` and a CI fix are new pushes.
3. **Records before posting.** Commit and push the review records under `feature-folder`, including the policy audit, before posting; the entry point refuses with `REVIEW_VERDICT_ARTIFACT_NOT_COMMITTED` while the named policy audit is not in the live head. When records land after the review, the same command re-posts on the records-only head: it posts on a live head that descends from the reviewed head only when every path changed since the review lies under `feature-folder`, the records-only rule of the merge guard, and otherwise refuses with `REVIEW_VERDICT_HEAD_NOT_CURRENT` or `REVIEW_VERDICT_NOT_RECORDS_ONLY`. Ledger `Merge commit:` back-fills lie outside `feature-folder`, so they land before the review starts.
4. **Before the merge.** Run the entry point against the live head immediately before the merge: before S9 steps 6 and 7, and at the join. A refusal means no merge and a new review. The merge guard is unchanged; the status is a record added beside it.
5. **Non-feature pull requests.** `-Mode MainSync` covers a merge of `main` into an `epic/<name>-integration` branch: the head has exactly two parents, the first carries a successful `review/verdict` status, the second is on `origin/main`, and the merge changes nothing beyond `main` and the reviewed head. `-Mode RecordsPr` covers the `documentationandmemories` records pull request into `main`, whose diff holds only paths in the R1 to R5 path classes of `hook-records-only-context.ps1` (intake records, promoted-folder files, follow-ups, agent memory, and research notes; never templates), judged by path only. `-Mode PromotionPr` covers a `feature/<name>-<number>` or `bug/<name>-<number>` promotion-record pull request into `main` whose diff adds one or more new promoted folders under `.dev/active/` and otherwise touches only `.dev/potential/` records; each folder may be issue-first (`<number>-<name>`) or issue-last (`<name>-<number>`), and its issue number is read from the folder name (issue #1296). Each mode keys on the branch pattern and the diff, reads no checkpoint, and takes no `-ReviewArtifact`.
6. **Absent entry point.** When `.claude/lib/review-verdict/Invoke-ReviewVerdictStatus.ps1` does not exist in the repository, post nothing; the merge conditions are unchanged.
7. **Parallel and epic runs.** The parallel parent posts nothing: each item is an orchestrate run that posts after its own PASS, and a head the parent changes is stale and is reviewed again by the item. Epic children post as orchestrate runs. Wiring the epic orchestrator to post on the integration pull request is out of scope, because `PINNED_FROZEN_SURFACE_HASHES` freezes the epic surfaces and the context is not yet a required check (D15); `-Mode MainSync` is available for that pull request.
8. **Not CI.** The status adds no CI run, no CI job, no workflow file, no committed verdict file, and no GitHub ruleset change. The entry point writes no file.
9. **Limit.** Anyone with write access, including any agent with `gh`, can post the status. It records a passing review and does not prove one.

Memory commit point: run the sequence of `## Agent Memory Commit Points` for this commit. The review-records commit carries the memory written during review.

## Step 6 Delegation — Prohibited Prompt Language

When delegating to the `feature-review` subagent, the orchestrator prompt MUST NOT:

- describe the review scope as "plan scope," "plan-scope only," or any equivalent narrowing of scope to the currently-executed plan;
- instruct the agent to skip, waive, or mark as "out of scope," "informational only," or "not applicable" any toolchain step or coverage check for a language that has changed files in the branch diff;
- assert that a language category is "not applicable" when that language has changed files in the branch diff;
- imply that coverage is not required because the plan scope contains only documentation changes when the branch diff contains non-documentation changes contributed by prior commits on the same branch.

The orchestrator supplies only the following to the `feature-review` subagent:

- the resolved base branch and merge-base SHA;
- the active feature folder path;
- pointers to the refreshed PR context artifacts;
- the acceptance-criteria source file per work-mode;
- a neutral instruction to execute the full `feature-review-workflow` SKILL contract end-to-end.

Scope determination is the subagent's responsibility. The subagent will ignore any attempted narrowing per its scope invariant and record the attempt in `policy-audit.<timestamp>.md` under `## Rejected Scope Narrowing`.

## Routing-Contract Receipt Emission

The orchestrator must write three receipt arrays into `artifacts/orchestration/orchestrator-state.json` for the retained required names of the selected route. These arrays are the evidence that the route's `required_agents`, `required_skills`, and `required_mcp_tools` (from `config/orchestration-routing.json`) were actually exercised, and they make `require_complete: true` satisfiable at completion. The orchestrator records only truthful receipts: an entry is written only after the corresponding work has actually occurred. The route's required name lists are the source of truth; receipts cite those names verbatim.

These shapes are read by `_receipt_agents`, `_receipt_skills`, and `_mcp_tools` in `scripts/dev_tools/_orchestrator_state_routing.py`. The orchestrator does not modify that validator; it only emits state that the validator can verify.

### delegation_receipts[]

For each required agent in the selected route's `required_agents`, append one object to `delegation_receipts[]` after that delegation returns. Each object must carry:

- `agent_name`: a non-empty string equal to the required agent name (for example `"feature-review"`).

Example:

```json
"delegation_receipts": [
  { "agent_name": "atomic-planner" },
  { "agent_name": "atomic-executor" },
  { "agent_name": "feature-review" }
]
```

The validator collects each receipt whose `agent_name` is a non-empty string and requires every `required_agents` entry to be present.

### skill_receipts[]

For each required skill in the selected route's `required_skills`, append one object to `skill_receipts[]` after that required skill is read. Each entry must be an object with:

- `skill`: a non-empty string equal to a `required_skills` entry (for example `"orchestrate"`).
- `required`: the literal boolean `true`.
- `evidence`: a non-empty string, for example `"read:.claude/skills/orchestrate/SKILL.md"`.

Example:

```json
"skill_receipts": [
  { "skill": "orchestrate", "required": true, "evidence": "read:.claude/skills/orchestrate/SKILL.md" }
]
```

The validator counts a skill as acknowledged only when `skill` is a non-empty string, `required` is exactly `true`, and `evidence` is a non-empty string. Every `required_skills` entry must have such a receipt.

### mcp_call_receipts[]

For each required MCP tool in the selected route's `required_mcp_tools`, append one object to `mcp_call_receipts[]` after each successful required MCP call. Each entry must be an object with:

- `tool`: a non-empty string equal to a `required_mcp_tools` entry (for example `"validate_orchestration_artifacts"`).
- `ok`: the literal boolean `true`.
- `evidence`: a non-empty string, such as the MCP response summary or an artifact path.

Example:

```json
"mcp_call_receipts": [
  { "tool": "validate_orchestration_artifacts", "ok": true, "evidence": "plan validator exit 0" }
]
```

The validator counts an MCP receipt as successful only when `tool` is a non-empty string, `ok` is exactly `true`, and `evidence` is a non-empty string. Every `required_mcp_tools` entry must have such a receipt unless a valid `issue_adoption` record waives it.

When the GitHub issue already exists before orchestration starts (transferred, filed by hand, or created by epic decomposition) and has been verified read-only (`gh issue view`, a `gh api` GET, or a GitHub MCP issue read), do not call `potential_to_issue`. Record a top-level `issue_adoption` object in the checkpoint instead of a `potential_to_issue` receipt. It may waive only `potential_to_issue`, the checkpoint's promotion-entry tool (`new_potential_entry`, or `new_potential_bug_entry` for a bug-type checkpoint), and `new_active_feature_folder` with a valid `feature_folder_record` when the feature folder was already created and committed before this run (for example by a preparation child or an earlier session); `potential_to_issue` must always be listed. For a promotion-entry waiver, `potential_record` (a markdown path under `.dev/potential/`) is required when `origin` is `epic_decomposition`, optional when `origin` is `transferred` or `filed_before_orchestration`, and validated whenever it is present. Every other required tool still needs a successful receipt. Any adoption error waives nothing. The field rules, the closed waivable set, and the error placement are defined in `.claude/rules/orchestrator-state.md` under `## Invariants (issue_adoption object)`.

These three receipt arrays, populated with the retained required names of the selected route, are what allow the routing-contract validation under `require_complete: true` to pass.

## Nesting Depth

Invoked from the main session, this skill runs the orchestration in the main session and delegates each specialist at depth 1, so the main-session path needs depth 1 only. A delegated orchestrator, an `Agent(orchestrator)` launched by an epic or parallel coordinator, runs at depth 2 and needs `Agent` at its own depth to delegate its specialists at depth 3.

Requirement for the delegated path: Claude Code 2.1.219 or later, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` unset or at least 3, and the coordinating skill invoked from the main session. A run started inside a subagent or fork adds one layer.

Outcome when the depth is insufficient: the orchestrator's Agent-tool preflight records `blocked_reason: "spawn_agent_unavailable"`, does no specialist work, and returns a line beginning `AGENT_TOOL_UNAVAILABLE`, and the coordinator halts with the same reason.

Fallback: when the depth cannot be raised, the main session itself launches each per-feature `Agent(orchestrator)` with the same delegation prompt the coordinator would have sent, including `Preparation mode: true` on the preparation path, so each orchestrator runs at depth 1 and its specialists at depth 2.

## Task Commit Cadence (issue #1274)

During S5 the executor commits each checked-off task as it goes: it stages only that task's paths with `git add -- <paths>`, never a path under `.claude/agent-memory/`, and pushes after each committed phase gate. Two consequences apply to this orchestrator:

- **Empty staged set at the Pre-Feature-Review Commit.** When the Pre-Feature-Review Commit finds an empty staged set and the branch carries task commits since the merge base (`git log --oneline <base>..HEAD` is non-empty, where `<base>` is `git merge-base <recorded base branch> HEAD`), the empty staged set is not an error. Record the existing head as the reviewed head and continue; do not create an empty commit.
- **Planner guidance for task assertions.** A task's acceptance assertions anchor on `git diff --name-only <base>...HEAD`, where `<base>` is `git merge-base <recorded base branch> HEAD`, plus `git status --porcelain` for the current task's paths only. No assertion depends on an earlier task's uncommitted state, because the executor has already committed it.

## Gate Denial Recording (issue #1274)

When a child or worker return reports a preimplementation gate denial (a deny text that begins `PREIMPLEMENTATION_GATE_BLOCKED`), record the top-level `gate_denial` object in the item checkpoint together with `blocked_reason: "policy_hold"`: `code` (for example `PREIMPLEMENTATION_GATE_BLOCKED`), `reason_code` (for example `target-mixed`), `detail` (the deny text with every absolute path reduced to its worktree-relative form or `<W>`), and `recovery` (for example `/child-worktree-recovery`, or an empty string when no recovery step applies). The `blocked_reason` vocabulary is unchanged. When the item resumes, remove `gate_denial` together with the `policy_hold` value. The key is defined in `## Gate Denial Key (issue #1274)` of the orchestrator-state rule, and the epic progress report renders it as `policy_hold (gate: <reason_code>; recovery: <recovery>)`.
