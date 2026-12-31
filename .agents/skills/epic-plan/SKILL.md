---
name: epic-plan
description: Scope and prepare a multi-feature epic end-to-end before execution through the Codex epic-planner agent.
---

# Epic Plan Skill

Use this skill only from the root session. The root session must delegate the supplied objective
to the project custom agent `epic-planner`; it must not execute this procedure locally or route it
through `orchestrator`. The root-invocation hook records the authorization receipt consumed when
`epic-planner` starts.

Use the objective or existing manifest path supplied in the invoking user request.

Planning ends after every child feature has completed promotion, research, feature documents,
atomic planning, and preflight clearance. Atomic execution, PR authoring, feature execution
review, and CI monitoring are not part of this skill.

## Prerequisites

Before proceeding, `epic-planner` must read `AGENTS.md`, the applicable language policies under
`.agents/skills/`, `config/orchestration-routing.json`, and any existing
`artifacts/orchestration/epic-planner-state.json` checkpoint.

## Epic-Worthiness Gate

The objective warrants an epic only when both conditions hold:

1. It decomposes into at least two independently mergeable child features, each with its own
   issue, active feature folder, and eventual PR.
2. At least one child exceeds, or the combined work clearly exceeds, one practical large-path
   feature budget.

When either condition fails, record `epic_worthiness.verdict: "non_epic"`, state the feature-count
and change-budget rationale, and offer a single root-session `orchestrator` delegation. Do not
create epic scaffolding unless the user explicitly overrides the verdict.

## Decomposition and Wave Design

For an epic-worthy objective:

1. Define `.dev/epics/<epic-slug>/` and author `epic.md` using the manifest schema in
   `epic-orchestrate`.
2. Record goal, scope, non-goals, shared design, acceptance criteria, decomposition rationale,
   production-file estimates, and integration risks.
3. Add `depends_on` edges only for real upstream contracts.
4. Compute execution waves with the longest-path formula by running
   `pwsh -NoProfile -File .codex/lib/epic-wave/Invoke-EpicWave.ps1 -ManifestPath <manifest>`; unresolved references and cycles block
   preparation (the Python module `epic_wave_computation` is this repository's parity reference).
5. Assess each child as C1-C4 using the central policy. Record the assessed band, rationale,
   deployment agent, model, reasoning effort, and the monotonic orchestration complexity ceiling.
6. Set `max_parallel_features` to an integer from 1 through 8. Use the routing-policy default of
   4 unless repository or user constraints require a lower value.

Child issue numbers may be placeholders only while the draft manifest is being decomposed.
Before creating child worktrees, promote every child through the worktree-aware MCP lifecycle,
backfill the final positive `issue_num` and active `feature_folder`, commit and push that resolved
manifest, and persist the promotion receipts. Launch specifications and their immutable receipts
must never use placeholders.

- Child CI opt-out (issue #1233): write `child_ci: integration_only` in the manifest frontmatter
  only when the owner chose to opt the epic out of per-child CI; otherwise omit the key, which
  means `per_child`. Under the opt-out, avoid child acceptance criteria that depend on CI, or
  mark each such criterion pending integration CI.
- Fast mode (issue #1246): `--fast` is recognised only as the first or the last
  whitespace-delimited token of the invocation (on Codex, of the invoking request text), so prose
  inside an objective is never read as a flag. With `--fast`, write `fast_mode: true` and
  `child_ci: integration_only` in the manifest frontmatter so the committed kickoff replays them;
  without it, omit `fast_mode`. Fast-mode children open no pull request and merge directly into
  the integration branch, so mark each child acceptance criterion that depends on CI pending
  integration CI.

## Epic-Level Issue Promotion

Issue #663. Before the first preparation-mode child delegation, `epic-planner` promotes one epic-level GitHub issue for the epic itself. It authors a potential entry under `.dev/potential/` describing the epic and promotes it through `mcp__drm-harness__potential_to_issue` with `promotion_type: epic`; `gh issue create` is not used. It records the resulting number as `epic_issue_num` in the epic planning checkpoint (`artifacts/orchestration/epic-planner-state.json`) and in the kickoff prompt artifact, and `epic-orchestrator` copies it into the epic checkpoint `artifacts/orchestration/epic-orchestrator-state.json` at its first checkpoint write. The integration-to-`main` pull request uses `epic_issue_num` as its canonical issue number.

## Complexity Assessment

Assess each child feature's complexity band (`C1`-`C4`) using the `model_policy` scale and
signals in `config/orchestration-routing.json`, and record the band with a short rationale in
the planning checkpoint's `features[]` entries and in the epic narrative. The bands serve two
purposes: they feed the epic-worthiness rationale, and they give each child orchestrator's own
model-selection step a reviewed starting assessment.

## Integration Branch

Create or reuse `epic/<epic-slug>-integration` from `origin/main`, push it, and commit the epic
home before preparation. All prepared child outputs must fan into this branch.

## Integration Commit Form

The epic planner's own commits of the epic manifest, the fanned-in child feature folders and approved plans, and the kickoff copy are orchestration bookkeeping. `.codex/hooks/enforce-orchestration-preimplementation-gate.ps1` exempts them without a ready feature checkpoint only when the invocation is pathspec-bearing and every path operand lies inside `.dev/epics/`, `.dev/parallel/`, `.dev/active/`, `.dev/potential/`, or `artifacts/orchestration/`. The declared bookkeeping roots are also admitted (issue #1273): an operand strictly below a root named in `bookkeeping_roots` of the optional `config/preimplementation-gate.json` (default `.claude/agent-memory/`) is exempt as well. A pathless commit, a whole-tree operand, or any operand outside those trees and the declared bookkeeping roots is denied.

Admitted commit forms, each followed by `--` and the exempt path operands:

- A single-quoted message containing `$`, for example `git commit -m 'docs: costs $5' -- <exempt paths>`.
- A single-quoted message containing a backtick, for example ``git commit -m 'docs: fix `Foo`' -- <exempt paths>``.
- The trailer option on `git commit` only, in the separate-value form `--trailer 'Co-Authored-By: Name <email>'` or the `--trailer=<value>` form, any number of times.
- The one-paragraph multi-message form: the subject in the first `-m` and every trailer in one single-quoted second `-m` value, separated by a literal newline. Each `-m` value becomes its own paragraph and git parses only the last paragraph as the trailer block, so trailers split across separate `-m` values do not form one trailer block.

Quoting rules: `$` and backtick are admitted only inside single quotes. `<`, `>`, and `#` are admitted only inside quotes. A typographic quote character (U+2018 to U+201E) is denied anywhere. Because the executing shell is undetermined (issue #735), a shape whose meaning differs between a POSIX shell and PowerShell is denied: a backslash anywhere in the command line is denied, and `{`, `}`, `,`, `(`, `)`, and `@` are denied outside quotes. Every staging operand must be a plain forward-slash repository-relative path that uses only the characters `A-Z a-z 0-9 . _ / -`.

Not admitted: heredoc-fed messages, and message files supplied through `-F <file>` or `--file=<file>` (issue #732, decision D5).

## Concurrent Preparation

Place all child preparations in one preparation batch, regardless of execution-wave
dependencies. Each child runs in an isolated worktree branched from the current
`origin/epic/<epic-slug>-integration` tip. Dependency context is supplied for planning, but it
does not serialize preparation. The batch launcher enforces `max_parallel_features`; excess
children remain queued in the same batch rather than being divided by execution wave.

Before each child starts, persist its epic-child topology receipt, complexity assessment,
delegation receipt, and Codex model-routing receipt. The model receipt must carry the same
`delegation_id` as the delegation receipt.

Do not use native `spawn_agent` for a worktree child because that API does not bind the child to
the prepared worktree. Write one immutable launch specification under
`artifacts/orchestration/epic-child-launches/<batch-id>/` and invoke
`.codex/scripts/launch-epic-child-wave.ps1`. Use `checkpoint_kind: "epic-planner"`,
`wave_number: 0`, the planner checkpoint path, integration branch, bounded maximum, and one
launch record per child. Every record supplies the unique launch/delegation ids, prepared
worktree and branch, generated `orchestrator-cN` profile, exact model/reasoning/permissions, and
prompt. C3 epic children use the elevated Astra/High profile. Monitor the returned durable status
path; a nonzero child exit or missing completion status blocks fan-in.

The launch specification schema is:

```json
{
  "schema_version": 1,
  "wave_id": "<safe-preparation-batch-id>",
  "checkpoint_kind": "epic-planner",
  "checkpoint_path": "artifacts/orchestration/epic-planner-state.json",
  "integration_branch": "epic/<epic-slug>-integration",
  "wave_number": 0,
  "max_parallel_features": 4,
  "launches": [
    {
      "launch_id": "<unique-id>",
      "delegation_id": "<unique-id>",
      "feature_folder": "<final-active-feature-folder>",
      "issue_num": 123,
      "deployment_agent": "orchestrator-c3-elevated",
      "model": "gpt-6-astra",
      "model_reasoning_effort": "high",
      "permissions": "orchestrator-workspace",
      "execution_context": "epic_preparation_child",
      "worktree_path": "<canonical-absolute-path>",
      "branch_name": "<child-preparation-branch>",
      "prompt": "<preparation prompt>"
    }
  ]
}
```

Write it under `artifacts/orchestration/epic-child-launches/<batch-id>/`, then run:

```powershell
pwsh -NoProfile -File .codex/scripts/launch-epic-child-wave.ps1 -LaunchSpecPath <spec-path> -MaxParallel <max_parallel_features>
```

Parse the returned JSON and persist its shared `status_path`. Every worktree must be a clean Git
worktree of this repository on the checkpoint branch. Its committed `.codex/`, `.agents/`,
`AGENTS.md`, routing configuration, and selected profile must match the trusted integration
source; the launcher rejects drift before starting Codex.

Every child prompt must contain this literal line:

> `Preparation mode: true. route_id: preparation. epic_feature_folder: <epic-slug>. integration_branch: epic/<epic-slug>-integration. Reuse and verify the completed promotion receipt, then perform research, feature documents (issue.md, spec.md, user-story.md), atomic planning, and preflight clearance only. Atomic execution, PR authoring, and CI monitoring are out of scope for this run and are executed later by epic-orchestrator. After the atomic-executor preflight returns PREFLIGHT: ALL CLEAR, commit the feature folder and plan to the current branch, set out-of-scope step statuses to not-applicable, set next_step to S5_atomic_execution, and stop, reporting research_path, plan-path, preflight_evidence_path, and the exact preflight status.`

The line intentionally omits `Epic mode: true`. For dependent children, also cite the upstream
manifest scope, specification, and planned contract.

## Preparation Route Contract

Each child selects the exact `preparation` route from the central routing configuration:

- required agents, in configured order: `task-researcher`, `prd-feature`, `atomic-planner`,
  `atomic-executor`;
- required skills: `orchestrate`, `feature-promotion-lifecycle`, `atomic-plan-contract`;
- required MCP operations: `new_potential_entry`, `potential_to_issue`,
  `new_active_feature_folder`, `validate_orchestration_artifacts`;
- mandatory completed phases: `S3_promotion`, `S4_atomic_planning`;
- terminal `next_step`: `S5_atomic_execution`;
- execution-through-CI statuses: `not-applicable`;
- `blocked_reason`: `none`;
- `requires_ci_gate`: the literal JSON Boolean `false`.

Promotion must use worktree-aware MCP calls and receipts. A child must not claim feature
completion, create a PR, execute the atomic plan, or monitor CI.

A manifest feature may carry the optional one-line key `cross_epic_depends_on`, which names
prerequisite features in other epics (issue #1162; see
`## Cross-Epic Dependencies (cross_epic_depends_on)` of `epic-orchestrate`). Copy the value into
`features[].cross_epic_depends_on` of the planner checkpoint, where it is shape-validated only;
preparation is not held. The preparation prompt of such a feature carries one line per cross-epic
dependency, with `not merged` in place of the merge facts:
`Upstream context for {issue_num}: cross-epic depends on {epic}#{dep_issue_num} (spec: {dep_spec_path}; plan: {dep_plan_path}; not merged).`

## Fan-In

As each preparation finishes:

1. Merge the child preparation branch into the integration branch.
   Additive index pass (issue #1273): when the merge conflicts in `.claude/agent-memory/**/MEMORY.md`
   index files, resolve those files through `mcp__drm-harness__resolve_additive_index_conflicts`
   before the conflict halts fan-in. Note files are never passed to it, and a same-note conflict
   follows the existing conflict procedure. Until the installed extension carries the tool,
   today's procedure runs unchanged.
2. Treat any conflict as a decomposition defect: abort fan-in, record blocked state, and do not
   resolve the conflict ad hoc.
3. Backfill `issue_num` and `feature_folder` in `epic.md`.
4. Record `preparation_status: "prepared"`, `research_path`, `plan_path`,
   `preflight_evidence_path`, and `preflight_status: "PREFLIGHT: ALL CLEAR"` in the planner
   checkpoint. `research_path` must be under `.dev/<feature>/research/` inside the feature folder.
   Each child references its immutable receipt and the shared `wave.<wave_id>.status.json` path.
5. Remove the worktree only after its preparation branch is merged, following
   `## Preparation Worktree Records`.

Push the integration branch after final fan-in.

Agent memory (issue #1273): the epic planner commits its own `.claude/agent-memory/` notes on
`epic/<epic-slug>-integration` with each fan-in commit and at halt or completion, using the
commit point sequence of `## Agent Memory Commit Points` in the `orchestrate` skill
(`Invoke-AgentMemoryCommitCheck.ps1`, then `git add -- <paths>`). Ignored mode records
"ignored, nothing to commit" and continues; a privacy finding or invalid configuration stages
nothing and halts. It never commits memory directly to the trunk (`main`).

There is no mid-planning approval pause. The planner completes promotion, research, feature
documents, atomic planning, and preflight before stopping at the user execution boundary.

## Preparation Worktree Records

The worktree-removal gate allows a plain removal of a preparation worktree only when the
repository-root `artifacts/orchestration/epic-planner-state.json` records it in
`planner_worktrees`, keyed by branch:

1. When a preparation child completes, read the branch its worktree has checked out (from the
   completion notification or `git worktree list --porcelain`) and append a `planner_worktrees`
   entry with `branch`, `purpose: "preparation"`, `preparation_status: "prepared"`, the feature's
   `feature_folder`, and optionally `path` and `recorded_at`. `path` is repository-relative to the
   main checkout; never record an absolute path.
2. After the branch is merged into the integration branch and pushed, set
   `preparation_status: "fanned_in"`.
3. Remove the worktree with a plain `git worktree remove <path>` in its own shell command, without
   `--force`. When the removal succeeds, set `preparation_status: "removed"`.
4. When the removal gate denies, record the `PLANNER_WORKTREE_<CODE>` code from the deny text in the
   checkpoint and leave the worktree in place. Never detach HEAD or use `--force` to free a branch.

The gate allows the removal only when the record is eligible (`prepared` or `fanned_in`), the
worktree is not in use (not the working directory or main checkout, not locked, and not claimed by
its own orchestrator checkpoint or the repository-root epic checkpoint), clean, and its HEAD commit
is on `refs/remotes/origin/<integration_branch>` or `refs/remotes/origin/<branch>`. `preparing` and
`abandoned` are recordable and never eligible.

This is a policy-level control, not a security control: any writer in the session can author a
record, and the git checks bound what a record can authorize. `git worktree remove` deletes
ignored files in the worktree, including the child's gitignored checkpoint; this is accepted.

## Execution-Readiness Gate

Do not emit a kickoff until the manifest is valid, the checkpoint has a forced `epic-planner`
topology receipt, and every child has a promoted issue, active folder, `issue.md`, research,
`spec.md`, `user-story.md`, approved atomic plan, epic-preparation topology receipt,
delegation-bound model-routing receipt, successful launcher receipt/status, `PREFLIGHT: ALL
CLEAR` evidence, and a pushed preparation commit. The durable and ignored kickoff copies must be
byte-identical; the manifest, durable kickoff, plans, and planning commits must pass the
repository-aware readiness validator without worktree drift.

Invoke `validate_orchestration_artifacts` for `epic-planner-state` with
`require_ready_for_execution: true`, `require_codex_topology: true`,
`require_codex_model_routing: true`, and the explicit workspace root. Do not write or delegate the
kickoff until this canonical gate succeeds.

## Kickoff Artifacts

Write the ignored copy to `artifacts/orchestration/epic-kickoff-<epic-slug>.md` and commit the
durable copy at `.dev/epics/<epic-slug>/epic-kickoff.md`:

```markdown
# Epic Kickoff: <epic-slug>

Planned by epic-planner on <iso8601>. All child features are prepared. Planning state:
artifacts/orchestration/epic-planner-state.json (branch: epic/<epic-slug>-integration).

## Invocation Prompt

Run `/epic-run <epic-slug>` to execute this epic, or paste the prompt below.

Use the epic-orchestrator subagent to execute the prepared epic at
.dev/epics/<epic-slug>/epic.md. Reuse epic/<epic-slug>-integration. Every child resumes
at atomic execution from its committed plan-path; do not repeat promotion, research, feature
documents, planning, or preflight.

## Feature Summary

| issue_num | feature_folder | wave | complexity | plan-path |
| --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... |
```

The baseline artifact shape is authoritative. An optional integrity block may record the
planning commit and plan hashes, but `epic-run` must derive absent integrity values from Git.

## Checkpoint and Completion

Persist `artifacts/orchestration/epic-planner-state.json` after every completed step with:
`objective`, epic folder and manifest, integration branch, worthiness verdict and rationale, the
bounded `max_parallel_features`, forced root `topology_receipt`, and kickoff path. Each feature
records issue/folder/dependencies/wave/complexity, `research_path`, `plan_path`, optional
`preflight_evidence_path`, preparation/preflight state, branch/worktree, topology receipt,
delegation receipt, delegation-bound model receipt, launch receipt/status paths, and planning
commit/hash when declared. Also record `completed_steps`, `next_step`, and `last_updated`.

The successful terminal result is `EPIC_EXECUTION_READY`. The final report lists the manifest,
integration branch, both kickoff paths, and one `plan-path:` and preflight-status line per child.
It must state that execution has not started and starts only after a later root invocation of
`epic-run`.
