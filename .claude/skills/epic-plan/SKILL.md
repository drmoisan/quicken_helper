---
name: epic-plan
description: Scope and prepare a multi-feature epic end-to-end before execution for the epic-planner agent - epic-worthiness gate, decomposition, dependency-wave design, complexity assessment, preparation-mode child orchestrator delegations, integration-branch fan-in, and the epic-orchestrator kickoff prompt artifact.
argument-hint: "[--fast] [epic objective or epic-manifest-path]"
context: fork
agent: epic-planner
---

# Epic Plan Skill

A user invocation (`/epic-plan <objective>`) forks the `epic-planner` agent with this procedure
in context. The epic objective (or an existing epic-manifest path) for this run is:

$ARGUMENTS

This skill frames work for the `epic-planner` agent, parallel to how
`.claude/skills/epic-orchestrate/SKILL.md` frames work for `epic-orchestrator`. It documents the
epic-worthiness gate, decomposition and wave design, per-feature complexity assessment, the
preparation-mode child delegation contract, integration-branch fan-in, the kickoff-prompt
artifact, and planning-checkpoint handling so the procedure is not re-derived ad hoc on each
planning run. Planning ends at preflight clearance; no atomic execution, PR authoring, or CI
monitoring occurs under this skill.

## Prerequisites

Before proceeding, `epic-planner` must:

1. Read `CLAUDE.md` for repository tone policy and architectural context.
2. Read applicable `.claude/rules/` files for the languages in scope.
3. Read the policy files listed in the compliance reading order section of `CLAUDE.md`.

## Epic-Worthiness Gate

The first planning step is a deterministic assessment of whether the objective warrants an epic:

- Decompose the objective into candidate child features, each independently mergeable with its
  own issue, feature folder, and PR.
- The objective warrants an epic only when BOTH hold:
  1. The decomposition yields two or more child features, and
  2. At least one candidate feature exceeds — or the combined scope clearly exceeds — a single
     large-path feature's practical change budget.

When the gate fails, `epic-planner` reports to the user that the complexity does not warrant an
epic, states the rationale (feature count and estimated change budget), and offers to delegate
the work directly to a single `Agent(orchestrator)` run as one feature. It records the verdict
under `epic_worthiness` in the planning checkpoint and proceeds with epic scaffolding only when
the gate passes or the user explicitly directs it to.

## Decomposition and Wave Design

For an epic-worthy objective:

1. Define the epic slug and epic home `.dev/epics/<epic-slug>/`.
2. Author `.dev/epics/<epic-slug>/epic.md` using the manifest frontmatter schema
   defined in the `epic-orchestrate` skill (that skill is the single schema authority; do not
   redefine it here). The Markdown body carries the epic narrative: goal, scope, non-goals,
   shared design, and decomposition rationale.
3. Derive `depends_on` edges from real upstream/downstream contracts only; do not add ordering
   edges for stylistic reasons, because every edge reduces execution parallelism.
4. Compute wave assignment with the longest-path layering formula from the `epic-orchestrate`
   skill (`pwsh -NoProfile -File .claude/lib/epic-wave/Invoke-EpicWave.ps1 -ManifestPath <manifest>` is the shipped, tested implementation; it reads a JSON
   object of `feature_folder` to `depends_on` and exits 1 on a cycle, self-loop, or unresolved
   reference; the Python module `epic_wave_computation` is this repository's parity reference)
   and reject cycles or unresolved references before any preparation is delegated.
5. Record the planned waves in the planning checkpoint and in the epic narrative.

At manifest-authoring time child issues do not exist yet, so `issue_num` values are recorded as
placeholders and back-filled from each child's promotion receipt as preparation completes. The
manifest is committed in final, resolved form before the kickoff artifact is written.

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

## Integration Branch Lifecycle

1. Before any preparation delegation, create the integration branch off the tip of `main` if it
   does not already exist: `git fetch origin main`,
   `git checkout -b epic/<epic-slug>-integration origin/main`,
   `git push -u origin epic/<epic-slug>-integration`.
2. Commit the epic home (`epic.md`) to the integration branch before delegating preparation.
3. All prepared child outputs fan in to the integration branch (see Fan-In below), so the
   branch's final state is the complete, execution-ready epic plan.

## Preparation-Mode Child Delegation

Delegate one `Agent(orchestrator)` run per child feature. Because preparation produces documents
and plans rather than code, dependency edges impose no build-order constraint: launch ALL child
preparations concurrently (one message, N `Agent` calls, each `isolation: "worktree"` and
`run_in_background: true`), branching each worktree from `origin/epic/<epic-slug>-integration`.
For a dependent feature, include the upstream features' planned scope (spec/plan references or
manifest excerpts) as context lines so its spec and plan cite the upstream contracts they will
consume.

Each delegation prompt includes the literal preparation-mode kickoff line:

> `Preparation mode: true. route_id: preparation. epic_feature_folder: <epic-slug>. integration_branch: epic/<epic-slug>-integration. Perform promotion, research, feature documents (spec.md, user-story.md), atomic planning, and preflight clearance only. Atomic execution, PR authoring, and CI monitoring are out of scope for this run and are executed later by epic-orchestrator. After the atomic-executor preflight returns PREFLIGHT: ALL CLEAR, commit the feature folder and plan to the current branch, set out-of-scope step statuses to not-applicable, set next_step to S5_atomic_execution, and stop, reporting the plan-path and preflight status. model_budget.fable_policy: <value>.`

`<value>` is the owner-specified `model_budget.fable_policy` value, or else the value of `model_budget.fable_policy` in `config/orchestration-routing.json`, the single authority for the default; the coordinator never omits the marker.

The prompt must also reference the child's target feature folder path once promotion assigns it,
or the promotion inputs (potential entry path, short name) when it does not exist yet. The
preparation-mode kickoff line deliberately omits the epic-mode marker (`Epic mode: true`) so the
`enforce-epic-wave-barrier.ps1` deterrent, which gates execution-phase delegations, does not
apply to preparation.

### Child run contract (route_id: preparation)

A preparation-mode `orchestrator` run:

- Selects `route_id: preparation` (defined in `config/orchestration-routing.json`), whose
  required receipts are `task-researcher`, `prd-feature`, `atomic-planner`, and
  `atomic-executor` (preflight-only), the skills `orchestrate`,
  `feature-promotion-lifecycle`, and `atomic-plan-contract`, and the promotion plus validator
  MCP tools.
- Runs promotion via the MCP surface, research, feature documents, atomic planning, and the
  atomic-executor preflight (precondition validation only), under the orchestrate skill's
  single-pass preflight rule in `## Delegation Model`: trivial defects are fixed in place, a
  plan returns to the planner at most once, and a second substantive result halts with
  `blocked_reason: "validator_failed"`.
- Terminates with `completed_steps` containing `S3_promotion` and `S4_atomic_planning`,
  `next_step: "S5_atomic_execution"`, out-of-scope step statuses `not-applicable`, and
  `blocked_reason: "none"`. The route's `requires_ci_gate: false` means the completion validator
  demands no `ci_gate`/`pr_gate` evidence; the run must NOT assert `next_step: "complete"`.

## Cross-Epic Dependencies in Preparation (cross_epic_depends_on)

A manifest feature may carry the optional one-line key `cross_epic_depends_on`, which names
prerequisite features in other epics (issue #1162; syntax and runtime holds in
`## Cross-Epic Dependencies (cross_epic_depends_on)` of the `epic-orchestrate` skill). Cross-epic
edges move no wave and never enter `depends_on`. `epic-planner` copies the value into
`features[].cross_epic_depends_on` of the planner checkpoint, where it is shape-validated only;
preparation is not held, because no prerequisite merge is needed to write a spec or a plan. The
preparation prompt of such a feature carries one line per cross-epic dependency, with `not merged`
in place of the merge facts:
`Upstream context for {issue_num}: cross-epic depends on {epic}#{dep_issue_num} (spec: {dep_spec_path}; plan: {dep_plan_path}; not merged).`

## Fan-In to the Integration Branch

As each child preparation completes:

1. Fetch the child worktree's branch and merge it into `epic/<epic-slug>-integration`. Prepared
   outputs live in disjoint `.dev/active/<feature>/` trees, so conflicts indicate a
   decomposition defect; on conflict, halt fan-in and record blocked state rather than resolving
   ad hoc.
   Additive index pass (issue #1273): when the merge conflicts in `.claude/agent-memory/**/MEMORY.md`
   index files, resolve those files through `mcp__drm-harness__resolve_additive_index_conflicts`
   before the conflict halts fan-in. Note files are never passed to it, and a same-note conflict
   follows the existing conflict procedure. Until the installed extension carries the tool,
   today's procedure runs unchanged.
2. Back-fill the child's `issue_num` (and resolved `feature_folder`) into the epic manifest.
3. Update the planning checkpoint's `features[]` entry (`preparation_status`, `plan_path`,
   `preflight_status`).
4. Remove the child worktree once its branch is merged, following `## Preparation Worktree Records`.

After the final fan-in, push the integration branch.

Agent memory (issue #1273): the epic planner commits its own `.claude/agent-memory/` notes on
`epic/<epic-slug>-integration` with each fan-in commit and at halt or completion, using the
commit point sequence of `## Agent Memory Commit Points` in the `orchestrate` skill
(`Invoke-AgentMemoryCommitCheck.ps1`, then `git add -- <paths>`). Ignored mode records
"ignored, nothing to commit" and continues; a privacy finding or invalid configuration stages
nothing and halts. It never commits memory directly to the trunk (`main`).

## Preparation Worktree Records

The worktree-removal gates allow a plain removal of a preparation worktree only when
`artifacts/orchestration/epic-planner-state.json` records it in `planner_worktrees`, keyed by
branch:

1. When a preparation child completes, read the branch its worktree has checked out (from the
   completion notification or `git worktree list --porcelain`) and append a `planner_worktrees`
   entry with `branch`, `purpose: "preparation"`, `preparation_status: "prepared"`, the feature's
   `feature_folder`, and optionally `path` and `recorded_at`. `path` is repository-relative to the
   main checkout; never record an absolute path.
2. After the branch is merged into the integration branch and pushed, set
   `preparation_status: "fanned_in"`.
3. Remove the worktree with a plain `git worktree remove <path>` in its own Bash call, without
   `--force`. When the removal succeeds, set `preparation_status: "removed"`.
4. When a removal gate denies, record the `PLANNER_WORKTREE_<CODE>` code from the deny text in the
   checkpoint and leave the worktree in place. Never detach HEAD or use `--force` to free a branch.

The gates allow the removal only when the record is eligible (`prepared` or `fanned_in`), the
worktree is not in use (not the session root or main checkout, not locked, and not claimed by a
live orchestrator or epic checkpoint), clean, and its HEAD commit is on
`refs/remotes/origin/<integration_branch>` or `refs/remotes/origin/<branch>`. `preparing` and
`abandoned` are recordable and never eligible.

This is a policy-level control, not a security control: any writer in the session can author a
record, and the git checks bound what a record can authorize. `git worktree remove` deletes
ignored files in the worktree, including the child's gitignored checkpoint; this is accepted.

## Execution-Readiness Gate

Do not emit a kickoff until the manifest is valid and every child has a promoted issue, active
folder, `issue.md`, research, `spec.md`, `user-story.md`, approved atomic plan, `PREFLIGHT: ALL
CLEAR` evidence, and a pushed preparation commit fanned in to the integration branch.

Invoke `mcp__drm-harness__validate_orchestration_artifacts` for `epic-planner-state` with
`require_ready_for_execution: true` and the explicit workspace root. Do not write the kickoff
until this canonical gate succeeds.

## Kickoff Prompt Artifact

After all features are prepared and committed, write the epic-orchestrator kickoff prompt to
`artifacts/orchestration/epic-kickoff-<epic-slug>.md`, and commit a durable copy to
`.dev/epics/<epic-slug>/epic-kickoff.md` (the `artifacts/` tree is gitignored; the
committed copy travels with the integration branch). The artifact contains:

```markdown
# Epic Kickoff: <epic-slug>

Planned by epic-planner on <iso8601>. All child features are prepared: issues promoted, active
folders created, research complete, spec/user-story written, atomic plans approved, preflight
ALL CLEAR. Planning state: artifacts/orchestration/epic-planner-state.json (branch:
epic/<epic-slug>-integration).

## Invocation Prompt

Run `/epic-run <epic-slug>` to execute this epic, or paste the prompt below.

Use the epic-orchestrator subagent to execute the prepared epic at
.dev/epics/<epic-slug>/epic.md. The integration branch
epic/<epic-slug>-integration already contains every prepared feature folder and approved atomic
plan; child features resume at atomic execution from their committed plan-path rather than
re-planning. Execute per the epic-orchestrate skill: wave-scheduled child orchestrator runs in
isolated worktrees, merge-on-green fan-in to the integration branch, and the final
integration-to-main PR.

## Feature Summary

| issue_num | feature_folder | wave | complexity | plan-path |
| --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... |
```

The `## Invocation Prompt` section is the exact text the user replays (from the main session,
never from an `orchestrator` agent) to launch execution.

### Integration Commit Form (issue #539)

The epic planner's own version-control operations — committing the epic manifest, the fanned-in
child feature folders and approved plans, and the durable kickoff copy — are orchestration
bookkeeping, not implementation. The preimplementation gate
(`.claude/hooks/enforce-orchestration-preimplementation-gate.ps1`) exempts them only when the
invocation is **pathspec-bearing**: every staging or integration invocation must name at least one
explicit path operand, and every operand must resolve inside one of the five exempt
orchestration-bookkeeping trees:

- `.dev/epics/`
- `.dev/parallel/`
- `.dev/active/`
- `.dev/potential/`
- `artifacts/orchestration/`

The declared bookkeeping roots are also admitted (issue #1273): an operand strictly below a root named in `bookkeeping_roots` of the optional `config/preimplementation-gate.json` (default `.claude/agent-memory/`) is exempt as well.

Use one of the two pathspec-bearing spellings:

- the message option followed by a double-dash separator and then the exempt path operands, or
- the exempt path operands named directly before the message option.

A pathless integration invocation — a message option with no path operand — is denied (D4 row 4),
as are whole-tree operands, tree-wide flags, pathspec-from-file options, history-rewriting or
content-widening options, and any operand that resolves outside the five exempt trees and the declared bookkeeping roots. Mixing one
exempt operand with one production operand denies the whole invocation. Name each exempt path
explicitly; the exemption is allow-side only and every parse ambiguity denies.

#### Attribution trailers (issue #713)

With no ready feature checkpoint, the exemption admits two attribution-trailer forms on a pathspec-bearing `git commit`, each followed by the double-dash separator and the exempt path operands:

- The trailer option: `git commit -m 'docs: plan' --trailer 'Co-Authored-By: Name <email>' --trailer 'Claude-Session: <url>' -- <exempt paths>`. The separate-value form and the `--trailer=<value>` form are both admitted, any number of times, on `git commit` only; `git add --trailer` and a trailer option with no value are denied. Git writes every trailer value into one trailer block.
- The one-paragraph multi-message form: the subject in the first `-m` and every trailer in one single-quoted second `-m` value, separated by a literal newline. Each `-m` value becomes its own paragraph and git parses only the last paragraph as the trailer block, so trailers split across separate `-m` values do not form one trailer block.

Quoting rules: `$` and backtick are literal and admitted inside single quotes, and denied outside quotes and inside double quotes, where the shell expands them. `<` and `>` are admitted inside single or double quotes and denied outside quotes. An unquoted `#` is denied anywhere, because it starts a shell comment that the exemption does not model; a `#` inside quotes is admitted. A typographic quote character (U+2018 to U+201E) anywhere in the command line is denied, because a PowerShell host reads it as a quote. Because the executing shell is undetermined (issue #735), a shape whose meaning differs between a POSIX shell and PowerShell is denied: a backslash anywhere in the command line is denied, and `{`, `}`, `,`, `(`, `)`, and `@` are denied outside quotes. Every staging operand must be a plain forward-slash repository-relative path that uses only the characters `A-Z a-z 0-9 . _ / -`.

Not admitted: heredoc-fed messages, including `git commit -m "$(cat <<'EOF' ... EOF)"` and `git commit -F - <<'EOF'`, and message files supplied through `-F <file>` or `--file=<file>`. Use one of the two forms above instead.

## Checkpoint Handling

Persist `artifacts/orchestration/epic-planner-state.json` after every completed step with the
fields listed in `.claude/agents/epic-planner.md` (`## Checkpoint Persistence`). On resume,
re-derive durable ground truth from `git branch`/`git worktree list --porcelain`, the epic
manifest, and the prepared feature folders; treat the checkpoint's `next_step` as the resume
pointer, not as a substitute for on-disk state.

## Completion Report

The final report to the user must include: the epic manifest path, one `plan-path:` line plus
preflight status per feature, the integration branch name, and the kickoff artifact paths. End
with the statement that execution has NOT started and will begin only when the user runs
`/epic-run <epic-slug>` or replays the kickoff prompt.

## Nesting Depth

This chain runs three levels of subagents below the main session: the coordinator at depth 1, each per-feature `orchestrator` at depth 2, and the specialists that orchestrator delegates to at depth 3. Only the depth-2 orchestrator needs the `Agent` tool below the coordinator; specialists do not delegate.

Requirement: Claude Code 2.1.219 or later, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` unset or at least 3, and the skill invoked from the main session. A run started inside a subagent or fork adds one layer, and a lower limit withholds the `Agent` tool from the per-feature orchestrators.

Outcome when the depth is insufficient: an agent that starts without the `Agent` tool records `blocked_reason: "spawn_agent_unavailable"`, does no specialist work, and returns a line beginning `AGENT_TOOL_UNAVAILABLE`; a coordinator that receives that line from a child halts with the same reason instead of doing the child's work. The `enforce-epic-invocation-origin.ps1` hook also denies a chain delegation with `NESTING_DEPTH_INSUFFICIENT:` when the configured limit is below 3.

Fallback: when the depth cannot be raised, the main session itself launches each per-feature `Agent(orchestrator)` with the same delegation prompt the coordinator would have sent, including `Preparation mode: true` on the preparation path, so each orchestrator runs at depth 1 and its specialists at depth 2.
