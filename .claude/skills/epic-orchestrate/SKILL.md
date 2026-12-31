---
name: epic-orchestrate
description: Route a multi-feature epic through the deterministic wave-scheduling, integration-branch, and fan-in workflow for the epic-orchestrator agent.
argument-hint: "[epic-manifest-path]"
context: fork
agent: epic-orchestrator
---

# Epic Orchestrate Skill

A user invocation (`/epic-orchestrate <epic-manifest-path>`) forks the `epic-orchestrator`
agent with this procedure in context. The epic manifest path (or epic slug) for this run is:

$ARGUMENTS

This skill frames work for the `epic-orchestrator` agent, parallel to how
`.claude/skills/orchestrate/SKILL.md` frames work for `orchestrator`. It documents the epic
checkpoint handling, wave computation, integration-branch lifecycle, wave barrier,
merge-conflict handling, worktree cleanup, and documentation-maintenance procedures so the
procedure is not re-derived ad hoc on each epic run.

## Epic Dependency Manifest

The epic manifest is the YAML frontmatter of the single epic home
`docs/features/epics/<epic-slug>/epic.md`. `epic.md` is the merged source of truth: its
frontmatter carries the fields that must be parsed deterministically, and the Markdown body
below the frontmatter carries the single free-text epic narrative (goal, scope, non-goals,
shared design, decomposition) that is not machine-parsed. `epic.md` is also the source from
which the epic GitHub issue body is generated.

Frontmatter schema:

```yaml
---
epic: <epic-slug>
integration_branch: epic/<epic-slug>-integration
created_at: <iso8601>
# Optional additive SAFe-style intent block. Omit the whole block when unused; when
# present, epic_type and business_outcome_hypothesis are required and
# leading_indicators / nfrs are optional lists of strings.
intent:
  epic_type: <business | enabler>
  business_outcome_hypothesis: <measurable outcome the epic is expected to move>
  leading_indicators: [<early validation signal>, ...]
  nfrs: [<non-functional requirement>, ...]
features:
  - issue_num: <int>
    feature_folder: <resolvable-hint-basename>
    depends_on: [<upstream-issue_num>, ...]
---
```

- `issue_num` is the primary key: the stable GitHub issue number for the child feature. The
  DAG is keyed by `issue_num`, so it does not drift when a child is promoted from `active/` to
  `completed/`.
- `feature_folder` is a resolvable hint, not a stable identifier. It may resolve to a concrete
  path under `docs/features/active/<basename>` or `docs/features/completed/<basename>`; a
  lifecycle prefix is stripped to the basename during resolution.
- `depends_on` is an array of `issue_num` values (legacy manifests may still use
  `feature_folder` basenames). Each entry must resolve — via the union index of the
  `issue_num` set plus the `feature_folder` set — to another entry in `features[]`. A
  `depends_on` entry that does not resolve, or a duplicate `feature_folder` value, is a
  malformed manifest and is rejected before epic kickoff as a synthetic Blocking finding —
  `epic-orchestrator` does not guess.
- The optional `intent` block is additive and presence-gated: when present it is validated
  (`epic_type` in {business, enabler}, non-empty `business_outcome_hypothesis`, string-list
  `leading_indicators` / `nfrs`); when absent, validation is byte-identical to a manifest
  without it.
- The optional per-feature key `cross_epic_depends_on` names prerequisites in other epics; it
  never enters `depends_on` and moves no wave
  (`## Cross-Epic Dependencies (cross_epic_depends_on)`).
- Child CI opt-out (issue #1233): the optional epic-level key `child_ci` takes the value
  `per_child` or `integration_only`, and an absent key means `per_child`. Any other value is a
  malformed manifest and is rejected before epic kickoff as a synthetic Blocking finding.

Fast mode (issue #1246): the optional manifest key `fast_mode` is off when absent and takes a YAML
boolean `true` or `false` as written; any other present value (`"true"`, `1`, `yes`, `null`, a
list, or a map) is a malformed manifest and a synthetic Blocking finding before kickoff, as for
`child_ci`. `fast_mode: true` implies the child CI opt-out: with `child_ci` absent the epic
checkpoint records `child_ci: "integration_only"` at kickoff, and `fast_mode: true` with
`child_ci: per_child` or any other value is a malformed manifest.

## Wave Assignment

Wave assignment is computed deterministically by longest-path layering over the dependency DAG,
not by an arbitrary valid topological order:

```
wave(f) = 0                                   if depends_on(f) is empty
wave(f) = 1 + max(wave(d) for d in depends_on(f))   otherwise
```

`pwsh -NoProfile -File .claude/lib/epic-wave/Invoke-EpicWave.ps1 -ManifestPath <manifest>` is the shipped, tested
implementation of this formula (exit 0 with the JSON wave map, 1 for a cycle, self-loop, or
unresolved reference, 2 for a usage error); the Python module `epic_wave_computation` is this
repository's parity reference.

Compute this via memoized recursion with cycle detection: a `feature_folder` encountered while
still being resolved (i.e., it appears in its own dependency chain) indicates a cycle in the
manifest, which is rejected as a malformed manifest before kickoff. Within a wave, feature
ordering for emission into checkpoint arrays is lexicographic by `feature_folder`, purely for
deterministic serialization; wave *membership* itself has no ties to break since it is a pure
function of the DAG.

## Epic Integration Branch Lifecycle

1. Before wave 0's launch, `epic-orchestrator` creates the integration branch off the tip of
   `main`: `git fetch origin main`, `git checkout -b epic/<epic-slug>-integration origin/main`,
   `git push -u origin epic/<epic-slug>-integration`.
2. Before starting each wave, `epic-orchestrator` runs
   `git fetch origin epic/<epic-slug>-integration` so the wave's child worktrees branch off the
   current remote tip, not a stale local ref.
3. Before each wave launches (wave 0 included), `epic-orchestrator` runs
   `git fetch origin main` and then
   `git rev-list --count origin/epic/<epic-slug>-integration..origin/main`. A zero count
   proceeds directly to the wave. A non-zero count means `origin/main` has commits the
   integration branch lacks. Before the wave launches, `epic-orchestrator` merges `origin/main`
   into the integration branch (`git merge --no-ff origin/main`, resolving any conflicts; no
   rebase, no force-push), pushes the integration branch, re-runs step 2, and launches the wave.
   Commits that reach `origin/main` afterwards are picked up by the next wave's check or by the
   final integration PR in step 6.
   When that merge conflicts, the main-sync regenerate path runs only when the integration worktree holds a valid config/orchestration-regeneration.json (issue #1156).
   In that case `epic-orchestrator` aborts the conflicted merge and runs `pwsh -NoProfile -File .claude/lib/regeneration/Invoke-RegenerationPath.ps1 -Mode Merge -MergeRef origin/main -Trigger main_sync` in the integration worktree.
   On exit 0 it commits during the in-progress merge with `git commit -F <message file>`, pushes the integration branch, dispatches and verifies CI before the wave launches as `## Integration-Tip Regeneration` states, and appends an integration_regenerations[] entry with trigger main_sync.
   On any other exit the fallback runs this step unchanged: a fresh merge of `origin/main` with the conflict resolved as above.
4. Each child feature's worktree/branch (created via
   `Agent(orchestrator, isolation: "worktree", run_in_background: true)`) is branched from
   `origin/<integration_branch>`, not `origin/main`. The child's own `orchestrator` instance
   honors this via the epic-mode kickoff line below.
5. Each child feature's PR base branch is the integration branch, not `main` — an explicit
   epic-mode override recorded in the checkpoint, not a reliance on `pr-base-branch-merge-base`'s
   ancestry heuristic. Non-epic (standalone) orchestration is unchanged.
6. At epic completion (every feature in the final wave has `merge_status: "merged"`),
   `epic-orchestrator` drives a final PR merging `epic/<epic-slug>-integration` into `main`,
   delegating PR authoring to `Agent(pr-author)` and refreshing context via
   `mcp__drm-harness__collect_pr_context`. `epic-orchestrator` runs the same S9 CI-green
   procedure (`pwsh -NoProfile -File .claude/lib/ci-gate/Invoke-CiGateParser.ps1`) directly against this PR, records
   the result under the epic checkpoint's `epic_merge_pr` object, then executes
   `gh pr merge --merge` once green, gated by `enforce-epic-merge-gate.ps1`. Under a merge queue
   on `main`, `gh pr merge` can return before the merge happens, so
   `epic_merge_pr.merge_commit_sha` is recorded only after the merge is confirmed by polling and
   ancestry check, using the confirmation procedure of step 3 of
   `## Per-Item Merge to Main (Merge-on-Green)` in `.claude/skills/parallel-orchestrate/SKILL.md`
   with `main` as the base branch; each pull-request snapshot is classified with
   `pwsh -NoProfile -File .claude/lib/ci-gate/Invoke-MergeConfirmationParser.ps1 -PrJson <snapshot-json> -AsJson`
   (issue #952).

Child CI opt-out (issue #1233): under `child_ci: integration_only` the integration pull request
of step 6 still requires a green `CI` run through the same S9 procedure; only child pull requests
into the integration branch skip their own `CI` run. Child acceptance criteria that depend on CI
are checked off in the integration worktree after integration CI is green, under the
merged-feature follow-up allowance (issue #1141).

When a feature carries `cross_epic_depends_on`, `epic-orchestrator` runs
`Invoke-EpicCrossReadiness.ps1` with `-Mode main` before step 6 opens the integration-to-main PR;
on release the main sync runs first (step 3), and the check is re-run immediately before
`gh pr merge` (`## Cross-Epic Dependencies (cross_epic_depends_on)`).

Agent memory (issue #1273): `epic-orchestrator` commits its own `.claude/agent-memory/` notes on
`epic/<epic-slug>-integration` in the integration worktree with each status-document or sync
commit, after each child merge (each fan-in commit), and at halt or completion, using the
commit point sequence of `## Agent Memory Commit Points` in the `orchestrate` skill
(`Invoke-AgentMemoryCommitCheck.ps1`, then `git add -- <paths>`). Ignored mode records
"ignored, nothing to commit" and continues; a privacy finding or invalid configuration stages
nothing and halts. It never commits memory directly to the trunk (`main`).

## Merge-on-Green Kickoff Parameter

When `epic-orchestrator` delegates a child feature to `Agent(orchestrator)`, the prompt includes
the literal epic-mode kickoff line:

> `Epic mode: true. epic_feature_folder: <epic-slug>. integration_branch: epic/<epic-slug>-integration. epic_checkpoint_path: artifacts/orchestration/epic-orchestrator-state.json. PR base branch MUST be <integration_branch>, not main; pass --base <integration_branch> to gh pr create. Your final report MUST be exactly the bounded return shape (issue_num, feature_folder, merge_status, pr_number, merge_commit_sha, blocked_reason, branch_name, worktree_path) and nothing else; any additional narrative is discarded because the parent re-derives authoritative state regardless.`

The child's own `orchestrator`, on reading this line, records `epic_mode: true` and
`epic_context: { epic_feature_folder, integration_branch, epic_checkpoint_path }` at its first
checkpoint write, and on CI-green (S9 step 6) merges its own PR into the integration branch,
recording `epic_merge: { merge_commit_sha, target_branch, merged_at }`. The child records
`epic_merge` only after the merge is confirmed by polling and ancestry check against
`origin/<integration_branch>` (S9 step 6). Standalone (non-epic)
orchestration is unchanged: `epic_mode` absent or `false` makes S9 step 6 a no-op.

Child CI opt-out (issue #1233): when the epic checkpoint records `child_ci: integration_only`,
the prompt carries the separate line `Child CI: integration_only.` after the epic-mode kickoff
line, which stays unchanged. The child records `child_ci: "integration_only"` at its first
checkpoint write and follows the `Child CI opt-out (issue #1233)` paragraph of S9 in
`.claude/skills/orchestrate/SKILL.md`.

Epic-child CI verification (issue #1130): the child verifies CI on its own head before S9 step 6
merges. When no check whose `workflow` is `CI` exists on the child head, for example because the
repository's `CI` workflow does not list `epic/**` in its `pull_request` branches, the child runs
the S9 dispatch fallback of `.claude/skills/orchestrate/SKILL.md` and records
`ci_gate.dispatch_run_id`. When a child reports that it is blocked at S9 because no `CI` run exists
on its head, `epic-orchestrator` dispatches `CI` once on the child branch
(`gh workflow run CI --ref <child branch>`) as the fallback and resumes the child at S9 to record
the run. A child merge into the integration branch is never accepted without a green `CI` run on
the child head SHA: `enforce-epic-merge-gate-child-ci.ps1` denies it with
`EPIC_CHILD_CI_NOT_VERIFIED`.

Child CI opt-out (issue #1233): for a child whose epic records `child_ci: integration_only`,
`epic-orchestrator` never dispatches `CI` on the child branch, and the child merges on its
committed local final-QC evidence and a current concurrent review, which the same helper verifies
(`EPIC_CHILD_LOCAL_QC_NOT_VERIFIED`). The child's `features[]` entry moves from `pr_open` to
`merged` and is never recorded as `ci_green`. A child pull request still starts the automatic
`CI` run that the repository workflow triggers on `epic/**`; that run is not a merge condition.

The run gates `enforce-orchestration-preimplementation-gate.ps1` and `enforce-epic-wave-barrier.ps1` locate the epic checkpoint by the `integration_branch:` value of this line. They select the live worktree whose `artifacts/orchestration/epic-orchestrator-state.json` records `route_id` `epic` and that integration branch, prefer the worktree that has the branch checked out when more than one records it, and deny the delegation with `TARGET_WORKTREE_NOT_DERIVABLE` or `TARGET_WORKTREE_AMBIGUOUS` when none or more than one remains. A stale copy of the epic checkpoint is moved to `artifacts/orchestration/handoff/` rather than left at a worktree root. The child run's own delegations to implementation agents carry the canonical issue-number line and `branch:` label defined in `.claude/skills/orchestrate/SKILL.md` `## Issue Number Consistency`.

Fast mode (issue #1246): a fast-mode child opens no pull request, so after it returns with
`step9_status: "passed"` and a pushed head the epic orchestrator merges it directly into the
integration branch in seven steps. (1) Fetch the child branch and write `direct_merge: { head_sha,
requested_at }` to the child's `features[]` entry, where `head_sha` equals
`refs/remotes/origin/<branch_name>`. (2) Run `git -C <integration worktree> merge --no-ff --no-edit
<head_sha>` as its own Bash call; the direct-merge leg of the merge gate verifies it and denies
every other form with `EPIC_FAST_MERGE_NOT_VERIFIED`. (3) Confirm the merge commit with
`git rev-parse HEAD` and that its second parent equals `direct_merge.head_sha`. (4) Push the
integration branch, then record `merge_status: "merged"`, `merge_confirmed_at`, `merge_commit_sha`,
`direct_merge.merged_at`, and `pr_number`, `pr_url`, and `pr_opened_at` as JSON `null`; worktree
removal is unchanged. (5) Write `none (fast mode direct merge)` in the PR column of
`epic-status.md`. (6) On a conflict, follow the fast-mode conflict unit; dependents follow the
fast-mode unit of `## Early Dependent Starts (early_start)`. (7) Integration-tip regeneration is
unchanged. The integration pull request into `main` still requires a green `CI` run.

## Bounded Child Return Contract

A child `orchestrator`'s final report is consumed as a fixed eight-field shape and nothing else:

- `issue_num` — the child's GitHub issue number.
- `feature_folder` — the child's feature-folder path.
- `merge_status` — the child's terminal merge-status enum value.
- `pr_number` — the child's pull-request number, or null when none was opened.
- `merge_commit_sha` — the merge commit, or null when the child did not merge.
- `blocked_reason` — a short reason string when the child is blocked, otherwise null.
- `branch_name` — the child's feature branch.
- `worktree_path` — the child's isolated worktree path.

Content beyond these eight fields is **discarded**. A child that returns a longer narrative is not
in error; the excess is simply not read into the parent's context, which is what keeps the parent's
footprint flat as the child count grows.

Discarding is safe because the parent re-derives authoritative state regardless, from
`git worktree list --porcelain`, `git branch`, and
`gh pr view --json state,mergedAt,headRefOid`. `branch_name` and `worktree_path` are carried in the
shape only to spare the parent a re-parse of porcelain output per child before
`git worktree remove`; they are not authoritative and are re-derived like every other field. The
governing argument is the cache doctrine already recorded in
`.claude/rules/parallel-orchestration.md`, which is cited here rather than restated.

## Model Selection

When `epic-orchestrator` delegates a child feature to `Agent(orchestrator)`, the prompt appends the
session model-budget kickoff marker line, following the existing kickoff-marker pattern:

> `model_budget.fable_policy: <disabled|available|preferred>.`

The child's own `orchestrator` reads this line and applies the two-axis model-selection mechanism
documented in `.claude/skills/orchestrate/SKILL.md` (`## Model Selection`): it assesses a
judgment-based `complexity_band`, records `complexity_assessments[]` and `model_routing_receipts[]`,
and resolves each delegation's model tier under the given `fable_policy`. The two canonical, tested
reference implementations are `.claude/lib/model-routing/ModelRouting.psm1`
(`Get-ComplexityFloor`) and `.claude/lib/model-routing/ModelRouting.psm1`
(`Resolve-DelegationModel`). When the marker is absent, the value is `model_budget.fable_policy`
in `config/orchestration-routing.json`, the single authority for the default. Every child
delegation prompt carries the resolved `model_budget.fable_policy: <value>.` line, and the
coordinator never omits it.

When `epic-orchestrator` itself spawns `Agent(orchestrator)` or `Agent(pr-author)`, it applies
the same per-delegation resolution and passes `model` equal to the routing receipt's `model` on
the spawn call. It MUST NOT omit `model` (an omitted `model` falls back to the delegate's
frontmatter default — `opus` for these workers — which suppresses a `fable` resolution) and
MUST NOT hard-code `model=opus` in a way that overrides the resolved routing model, mirroring
step 5 of `## Model Selection` in `.claude/skills/orchestrate/SKILL.md`.

Every such spawn of `Agent(pr-author)` also carries the canonical issue number line and a
`branch: <name>` label naming the branch checked out in the worktree the pull request is opened
from, per `## Issue Number Consistency` in `.claude/skills/orchestrate/SKILL.md`.
`enforce-model-routing-receipt.ps1` identifies the item from those two lines and denies a gated
delegation it cannot identify, so a spawn that omits both is refused rather than validated against
whichever checkpoint occupies the calling session's root.

`route` is never an input to model selection; `route` remains file-count driven and governs only
agents, skills, and MCP tools. A skill whose frontmatter `context` field holds the value `fork`
inherits the parent model and ignores a model override, so model selection applies to agent
delegations, not to fork-routed skill invocations.

## Context Handoff to Dependent Features

When `epic-orchestrator` kicks off a feature with a non-empty `depends_on`, the delegation prompt
includes one literal citation line per dependency, appended after the epic-mode kickoff line
above:

> `Upstream context for <issue_num>: depends on <dep_issue_num> (spec: <dep_resolved_folder>/spec.md; plan: <dep_resolved_folder>/plan.<ts>.md; merged as PR #<dep_pr_number>, commit <dep_merge_commit_sha>, into <integration_branch>).`

`epic-orchestrator` resolves each dependency by its stable `issue_num` against its own
checkpoint's `features[]` records, and resolves `<dep_resolved_folder>` to the dependency's
concrete `feature_folder` path — under `docs/features/active/` or `docs/features/completed/`
depending on the dependency's current lifecycle state at emit time — before emitting the line.
Because the DAG is keyed by `issue_num`, no active→completed path-drift workaround is needed: the
concrete path is resolved from the checkpoint's current state, so the dependent feature's own
`orchestrator`/`atomic-planner` is told exactly which upstream artifacts are relevant rather than
being expected to rediscover prior design decisions from the diff alone.

A recorded `Owner directives:` block is passed verbatim to each child whose scope matches an
entry, as defined in the `owner-directives` skill; `epic-orchestrator` never authors or edits
entries. Pass-down is hook-level: the coordinator records a directive for the epic in the
ledger `artifacts/orchestration/owner-directives.jsonl` of the epic worktree, and on Claude Code
the PreToolUse hook `enforce-owner-directive-pass-down.ps1` reads the epic checkpoint and that
ledger for every child worker, so a directive reaches a running child without the epic
orchestrator acting. An entry whose scope names the epic issue and the integration branch
applies to every child (epic fan-out). The orchestrator stop hook reports
`OWNER_DIRECTIVE_RELAY_MISSING` for a running child (`merge_status` `worktree_created`,
`pr_open`, `ci_green`, or `merge_conflict`) whose checkpoint neither holds a selected entry nor
links back to this epic.

## Merge-Conflict Handling (Fan-In)

The merge-conflict remediation loop runs inside the child feature's own `orchestrator` instance
(the same one that executes S9 step 6), reusing the existing R1–R5 loop
(`.claude/skills/orchestrate/SKILL.md` "Remediation Loop (R1–R5)") unmodified — no new loop is
owned by `epic-orchestrator`.

When the child's feature worktree holds a valid config, the child-side check and the regenerate path run first: the child confirms CI on the integration tip as `## Integration-Tip Regeneration` states, then applies the regenerate path of `## Merge-Conflict Remediation` in `.claude/skills/orchestrate/SKILL.md`, and only its fallback starts the procedure below (issue #1156).

Procedure, triggered by S9 step 6's merge failure:

1. The child's `atomic-executor` runs `git fetch origin <integration_branch>`,
   `git merge --no-commit origin/<integration_branch>`, and on non-zero exit captures
   `git diff --name-only --diff-filter=U` (the conflicted file list) plus the raw conflict-marker
   (`<<<<<<<`/`=======`/`>>>>>>>`) content of each conflicted file.
2. This is written as `remediation-inputs.<timestamp>.md` in the **child feature's own active
   folder** (not the epic folder), severity `Blocking`, naming the conflicting branches, carrying
   the conflicted-file list and marker excerpts — the same shape the existing CI-failure handling
   already uses, substituting the conflict-detection output for `gh run view --log-failed`.
3. The existing R1–R5 loop processes this finding exactly as a local blocking finding:
   `atomic-planner` (R1) plans the resolution, `atomic-executor` performs preflight (R2) then
   resolves the conflict markers, stages, and commits (R3), `feature-review` re-audits (R4).
4. Conflict cycles share the child's own `remediation_loop.completed_attempts` count with
   local-finding and CI-failure cycles. The active cycle number is `completed_attempts + 1`, and a
   cycle without an applied candidate consumes no number.
5. After three completed attempts without resolution, the child's `orchestrator` records
   `step9_status: "blocked_conflict_loop_limit"` (parallel to `blocked_ci_loop_limit`), does not
   write DONE, and halts. It reports this status to `epic-orchestrator`, which mirrors it into
   the epic checkpoint's per-feature `merge_status: "blocked_conflict_loop_limit"` field.
6. A resolved conflict produces a new child head, so S9 runs again against it, and the fan-in
   merge is accepted only with a green `CI` run on that new head (issue #1130).

Additive index pass (issue #1273): when the conflicted file list names
`.claude/agent-memory/**/MEMORY.md` index files, those files are resolved through
`mcp__drm-harness__resolve_additive_index_conflicts` before the conflict halts or enters the
remediation loop. Note files are never passed to it, and a same-note conflict follows the
existing conflict procedure. Until the installed extension carries the tool, today's procedure
runs unchanged.

Fast mode (issue #1246): a conflicting direct merge is never resolved on the integration branch.
The epic orchestrator runs `git merge --abort` in the integration worktree, records
`merge_status: "merge_conflict"` for the child, and resumes the child at S9 with the conflict as a
synthetic Blocking finding; after the child syncs, its concurrent review and `local_qc_gate` are
re-established at the new head before the direct merge is retried.

## Wave Barrier (Two-Layer Design)

Wave-barrier enforcement is a two-layer design: no single hook mechanism can validate a whole
batch of concurrent `Agent` calls, since `PreToolUse` hooks fire per call with no
cross-call/conversation-state visibility.

- **Layer 1 — per-call deterrent:** `.claude/hooks/enforce-epic-wave-barrier.ps1`, a `PreToolUse`
  hook on the `Agent` matcher. It fires when `subagent_type == "orchestrator"` and the serialized
  prompt contains the marker `Epic mode: true`, resolves the target `feature_folder` from the
  prompt text, reads `artifacts/orchestration/epic-orchestrator-state.json`, looks up that
  feature's `depends_on`, and denies with reason `EPIC_WAVE_BARRIER_BLOCKED` unless every
  dependency's `merge_status` is `merged` or `worktree_removed`.
- **Layer 2 — retrospective backstop:** the wave-barrier ordering invariant of
  `validate_epic_orchestrator_state_text`, enforced at `epic-orchestrator` `SubagentStop` time by a
  PowerShell port, `Get-OrchestratorStateEpicWaveBarrierError` in
  `.claude/lib/orchestrator-state/OrchestratorStateEpicWaveBarrier.psm1`, which the parameterized
  `validate-orchestrator-output.ps1` hook invokes for `epic-orchestrator-state` after resolving the
  epic checkpoint through `WorktreeRunResolution.psm1`. The hook starts no Python process. Parity
  with `validate_epic_orchestrator_state_text` is pinned by the shared fixtures under
  `tests/fixtures/epic_wave_barrier/`, and the Python validator remains the authority used through
  the `mcp__drm-harness__validate_orchestration_artifacts` call. It checks only a dependent feature
  that is treated as started: one with a string `worktree_created_at`, or with a `merge_status`
  other than `not_started` (a missing or non-string `merge_status` counts as started). It appends
  exactly one error per violated dependency edge. When the dependency's `merge_status` is not
  `merged` or `worktree_removed`, the error is
  `EPIC_WAVE_BARRIER_VIOLATION: <f> is treated as started while dependency <d> is not merged`.
  Otherwise, when the dependency's `merge_confirmed_at` is later than the dependent's
  `worktree_created_at`, the error is
  `EPIC_WAVE_BARRIER_VIOLATION: <f> worktree_created_at precedes dependency <d> merge_confirmed_at`.
  A violation blocks with an instruction to report it to the operator and halt. The `SubagentStop`
  transport and exit-code defect that this check previously depended on was resolved by epic #904
  and issue #928: a violation blocks the stop with exit 2 and a stderr reason.

Both layers are required; neither alone closes the gap. `epic-orchestrator` does not launch wave
N+1 until every wave-N feature's dependency edges are durably confirmed merged, verified against
`git worktree list --porcelain`, `git branch`, and `gh pr view --json state,mergedAt,headRefOid`
on resume, not from in-memory completion notifications alone.

## Early Dependent Starts (early_start)

This section applies only to a feature whose manifest entry carries `early_start_on`. Without
that field this section does not apply, and every other section of this skill governs unchanged.
Under the main-session fallback of `## Nesting Depth`, no `epic-orchestrator` runs the parent
steps below, so the feature keeps the wave barrier and its `early_start_on` field is not acted on.

**Opt-in.** A feature opts in through the manifest field `early_start_on: <upstream issue_num>`,
which must be one of its `depends_on` values. The manifest is human-authored and the wave
computation reads only `depends_on`, so the field moves no wave. The dependent may then start
before its upstream merges, once the upstream has settled its interface, and it may reach
`pr_open` only after the upstream merged and the dependent merged that result into its branch.

**Key and writers.**

- `features[].early_start` on the dependent holds `dependency`, `upstream_branch`,
  `interface_settled_at`, `interface_evidence`, and later `synced_at`. `epic-orchestrator`, the
  only writer of `features[]`, writes it from the manifest field and the evidence file.
- `<upstream FEATURE>/evidence/other/interface-settled.<timestamp>.md` carries `Timestamp:`,
  `Upstream-Head:`, and `Interface-Paths:` (repository-relative paths). The upstream child writes
  it (a plan task, otherwise its `orchestrator` after S5) and pushes it to the upstream branch;
  the upstream's kickoff prompt asks for it only when a dependent names that upstream.
- `early_start_synced_at` is a tolerated top-level key of the dependent child's checkpoint,
  written by the child from the clock in step 8.
- `early_start.synced_at` on the epic feature is written by `epic-orchestrator` in the write that
  moves the feature to `pr_open` or later, after the ancestry check of step 9.

The bounded child return keeps its eight fields; the parent reads the child key from the child
checkpoint under `worktree_path`.

**Procedure.**

1. Parent: while an armed dependent waits, look for the evidence file on
   `origin/<upstream_branch>` every 30 seconds for at most 90 minutes. When none appears, keep the
   wave barrier.
2. Parent: write `early_start`, `merge_status: "worktree_created"`, and `worktree_created_at`,
   then validate the epic checkpoint through the D9 route: the repository CLI
   `scripts.dev_tools.validate_orchestration_artifacts` with its `epic-orchestrator-state`
   subcommand, run through Poetry in module form. Installed MCP lags this rule (D9) until the
   extension release that carries it is installed. An `EPIC_WAVE_BARRIER_VIOLATION` that names the
   feature means the route lacks the rule (installed MCP, or an integration branch older than this
   reduction): remove the three values and keep the barrier. The same fallback applies when the
   sibling `epic-wave-barrier-early-start.ps1` is absent or Layer 1 denies the launch. When the
   repository CLI is absent or does not run (a destination repository without `scripts/dev_tools/`),
   the parent likewise removes the three values and keeps the barrier.
3. Parent: launch with the literal `Epic mode: true` kickoff line plus
   `Early start: true. dependency: <dep_issue_num>. upstream_branch: <branch>. interface_evidence: <path>. Run the child procedure of ## Early Dependent Starts (early_start) before S7 and S8.`
   and, for the dependency, the line
   `Upstream context for <issue_num>: early start on <dep_issue_num> (spec: <path>; plan: <path>; upstream_branch: <branch>; not merged).`
4. Child: branch from `origin/<integration_branch>`, then run `git fetch origin <upstream_branch>`
   and `git merge --no-ff origin/<upstream_branch>` before the first plan task.
5. Child: after S6, wait for the upstream merge. Run
   `gh pr list --head <upstream_branch> --base <integration_branch> --state merged --json number,mergeCommit`
   every 30 seconds for at most 90 minutes, then
   `git merge-base --is-ancestor <merge commit> origin/<integration_branch>`. When the wait ends
   without a merge, stop with `blocked_reason: "policy_hold"`.
6. Child: run `git diff --name-only <Upstream-Head> <merge commit> -- <Interface-Paths>`. Any listed
   path stops the child with `blocked_reason: "premise_falsified"`, unsynced and with no PR.
7. Child: run `git merge --no-ff origin/<integration_branch>`. The sync is a merge, not a rebase.
   A conflict enters `## Merge-Conflict Handling (Fan-In)`.
   When the child's feature worktree holds a valid config, the child-side check and the regenerate path run first, as `## Merge-Conflict Remediation` in `.claude/skills/orchestrate/SKILL.md` states.
8. Child: re-run the local gate, commit, push, record `early_start_synced_at`, and only then
   start S7 or S8.
9. Parent: before the `pr_open` write, check
   `git merge-base --is-ancestor <upstream merge_commit_sha> origin/<child branch>`. Write
   `synced_at` only when the check passes and the child key exists; otherwise Layer 2 reports the
   unsynced message below.
10. Parent: after a stop in step 5 or step 6, read the diff against the child's plan. When no task
    cites a changed symbol, or the stop was the wait bound, record fresh `interface_settled_at` and
    `interface_evidence` and delegate once more on a branch `<child branch>-r<n>` from the pushed
    child branch, resuming at step 5; otherwise the edge stops with `premise_falsified`.
    `early_start` stays recorded, because removing it from a started feature would turn a truthful
    record into a barrier violation.

The sync of steps 5 to 8 finishes before S7 and S8, so the reviewed head is always a post-sync
head; conflict cycles of an early child are never light.

**Messages.** Layer 2 judges the one edge that a valid record names by its own table: a dependent
at `not_started` or `worktree_created` reports nothing; at any later or unknown status an unmerged
upstream reports
`EPIC_WAVE_BARRIER_VIOLATION: <f> is at pr_open or later while early_start dependency <d> is not merged`,
and a merged upstream without a non-empty string `synced_at` reports
`EPIC_WAVE_BARRIER_VIOLATION: <f> is at pr_open or later without a string synced_at for early_start dependency <d>`.
The validators compare no timestamps on this edge; the ancestry check of step 9 proves the sync.
Layer 1 skips only the named edge while the upstream is at `worktree_created`, `pr_open`,
`ci_green`, or `merge_conflict`, and its deny text is unchanged. Every other edge keeps the
checks of `## Wave Barrier (Two-Layer Design)`.

Fast mode (issue #1246): under fast mode the early-start procedure of this section does not run,
because its wait step reads a merged child pull request that does not exist. A dependent feature
launches only after the `features[]` entry of its dependency records `merge_status` `merged` or
`worktree_removed`.

## Cross-Epic Dependencies (cross_epic_depends_on)

This section applies only when a feature of the manifest carries `cross_epic_depends_on` (issue
#1162). Without the key it does not apply, and every other section of this skill governs
unchanged.

**Syntax (D1).** The optional per-feature key `cross_epic_depends_on` is one line: an inline flow
sequence of flow mappings, each with exactly the keys `epic`, `integration_branch`, and
`issue_num`, for example
`cross_epic_depends_on: [{ epic: provider-epic, integration_branch: epic/provider-epic-integration, issue_num: 1188 }]`.
`epic` is one plain segment that differs from this manifest's `epic`; `integration_branch` is
`epic/` plus the `epic` value plus `-integration`; `issue_num` names a `features[]` entry of the
other epic's manifest, read with `git show` from `origin` of that integration branch, or from
`origin/main` when the branch no longer exists. An absent key or `[]` means no edge. Cross-epic
edges never enter `depends_on` and move no wave.

**CLI.** `pwsh -NoProfile -File .claude/lib/epic-wave/Invoke-EpicCrossReadiness.ps1 -Mode validate|feature|main -ManifestPath <manifest> [-Issue <issue_num>] [-WaitSeconds <0 to 540>]`
exits 0 with compressed JSON (`Mode`, `Decision`, `Reason`, and per-edge or per-epic PR number,
merge commit SHA, and evaluation time), 1 for a manifest error, and 2 for a usage error.

**Kickoff validation.** At kickoff, alongside `Invoke-EpicWave.ps1`, run `Invoke-EpicCrossReadiness.ps1`
with `-Mode validate`. Each manifest error begins with its code and is reported as the same
synthetic Blocking finding as an unresolved `depends_on` entry; no feature is launched. The nine
codes are `EPIC_CROSS_DEPENDENCY_MALFORMED`, `EPIC_CROSS_DEPENDENCY_UNSUPPORTED_FORM`,
`EPIC_CROSS_DEPENDENCY_BRANCH_MISMATCH`, `EPIC_CROSS_DEPENDENCY_SAME_EPIC`,
`EPIC_CROSS_DEPENDENCY_DUPLICATE`, `EPIC_CROSS_DEPENDENCY_UNRESOLVED`,
`EPIC_CROSS_DEPENDENCY_MANIFEST_UNREADABLE`, `EPIC_CROSS_DEPENDENCY_CYCLE` (a feature-level cycle
across this manifest and the directly referenced manifests, one hop), and
`EPIC_CROSS_DEPENDENCY_EARLY_START_CROSS` (`early_start_on` may not name a cross-epic issue).

**Launch hold.** Before a feature with cross-epic edges receives a worktree, run the CLI with
`-Mode feature -Issue <issue_num>`. A held feature never receives a worktree and stays
`not_started`; its intra-epic dependents wait through the wave barrier, and independent features
proceed. The prerequisite PR is the one merged PR into the other integration branch whose listed
files include the prerequisite feature folder under `docs/features/active/` or
`docs/features/completed/`, or whose head branch carries the prerequisite issue number as a
hyphen-delimited token; main-sync chore PRs never match. Each edge takes the first matching row:

| Order | Condition | Decision | Reason |
|---|---|---|---|
| 1 | Adapter error, ancestry exit other than 0 or 1, or `PREREQ_SNAPSHOT_INVALID` | hold | `PREREQ_UNVERIFIABLE` |
| 2 | One matching PR, the other integration branch is absent, and its merge commit is an ancestor of `origin/main` | release | `PREREQ_IN_MAIN` |
| 3 | No matching merged PR | hold | `PREREQ_PR_NOT_FOUND` |
| 4 | More than one matching PR | hold | `PREREQ_PR_AMBIGUOUS` |
| 5 | Merge commit not an ancestor of the other integration branch | hold | `PREREQ_NOT_ANCESTOR` |
| 6 | Merge commit already an ancestor of the own integration branch | release | `PREREQ_ALREADY_INTEGRATED` |
| 7 | Otherwise | merge_required | `PREREQ_MERGED_INTEGRATION_MERGE_REQUIRED` |

Every edge `release` gives `release`; any `hold` gives `hold`; otherwise `merge_required` lists
the distinct integration branches to merge. A feature without cross-epic edges gives `release` with
`NO_CROSS_EPIC_EDGE`. Adapter failures never fail open.

**Integration merge (D4).** On `merge_required`, for each listed integration branch: fetch it from
`origin`; when the prerequisite merge commit is already an ancestor of the own integration branch,
make no merge; otherwise run `git merge --no-ff` of the fetched branch in the integration
worktree, never a rebase or fast-forward, with conflicts handled as in the main-sync step, then
push, re-fetch the own integration branch, record `integration_merge_commit_sha` and
`integrated_at` in the hold record, and launch the feature. `PREREQ_IN_MAIN` makes no merge,
because the main sync already brings the prerequisite in.

**Context handoff (D10).** After the merge, the child delegation carries one line per cross-epic
dependency, appended after the epic-mode kickoff line:
`Upstream context for {issue_num}: cross-epic depends on {epic}#{dep_issue_num} (spec: {dep_spec_path}; plan: {dep_plan_path}; merged as PR #{pr}, commit {sha}, into {other_integration_branch}; integrated into {own_integration_branch} as {integration_sha}).`
In preparation mode (`epic-plan`) the same line carries `not merged` in place of the merge facts.

**Main hold (D5).** Before step 6 of `## Epic Integration Branch Lifecycle` opens the
integration-to-main PR, run the CLI with `-Mode main`. Each distinct prerequisite epic takes the
first matching row: `MAIN_PREREQ_UNVERIFIABLE` (adapter error, hold), `MAIN_PREREQ_PR_NOT_MERGED`
(no merged PR from the other integration branch into `main`, hold), `MAIN_PREREQ_PR_AMBIGUOUS`
(more than one, hold), `MAIN_PREREQ_NOT_ANCESTOR` (merge commit not an ancestor of `origin/main`,
hold), otherwise `MAIN_PREREQ_RELEASED`. No edge gives `not_applicable`; every epic released gives
`release`; otherwise `hold`. Open the PR only on `release` or `not_applicable`. On release the
main sync runs first (step 3), so the PR diff no longer carries the other epic's commits. The
check is re-run immediately before `gh pr merge`. Record the result as `cross_epic_main_gate`.

**Bounded wait (D8).** Re-evaluate holds at every scheduling event. When every runnable feature is
held and nothing is in flight, or the main hold is in force, call the CLI with `-WaitSeconds 540`;
it polls every 60 seconds and returns at the first release or at the bound. Repeat the call at
most 40 times, then record `blocked_reason: "external_dependency"`, regenerate `epic-status.md`,
and stop; `/epic-run` on the same epic slug resumes. Hold records are a cache, re-derived from
`gh` and `git` on resume.

**Records (D7).** Each feature carrying the key copies `cross_epic_depends_on[]` into the epic
checkpoint with `status` (`held`, `released`, `integrated`, `in_main`), `reason`,
`prerequisite_pr_number`, `prerequisite_merge_commit_sha`, and `verified_at`; a held feature stays
`not_started`. The top-level `cross_epic_main_gate` carries `status` (`held` or `released`) and
`prerequisites[]` (`epic`, `integration_branch`, `pr_number`, `merge_commit_sha`, `verified_at`).
`epic-status.md` gains a cross-epic table (edge, status, reason) only when the key is present.
Validate the checkpoint through the repository CLI
`scripts.dev_tools.validate_orchestration_artifacts` with its `epic-orchestrator-state`
subcommand, run through Poetry in module form, because installed MCP lags these rules until the
extension release that carries them is installed.

**Status mapping (D7).** A `hold` decision records `held`. `PREREQ_IN_MAIN` records `in_main`.
`PREREQ_ALREADY_INTEGRATED`, or a completed D4 merge, records `integrated` before the feature is
launched. `released` is recorded only between a `merge_required` decision and its completed D4
merge, so a feature is launched only when every entry is `integrated` or `in_main`, the two
statuses the started-while-held invariant accepts. A main-gate `release` records
`cross_epic_main_gate` status `released`, and a main-gate `hold` records `held`.

**Disclosure (D5).** The merge-gate hook `enforce-epic-merge-gate.ps1` does not read
`cross_epic_main_gate`. The integration-to-main hold is a skill-level policy control enforced by
`epic-orchestrator`, with the completion invariant of the validators as a retrospective backstop,
consistent with the checkpoint-cache doctrine.

## Worktree Cleanup

After a child feature's `epic_merge.merge_commit_sha` is recorded (S9 step 6 succeeds) and
`epic-orchestrator` mirrors that into its own checkpoint's `merge_status: "merged"` and
`merge_confirmed_at`, recording the child's `pr_number` and `merge_commit_sha` in the matching
`features[]` entry, `epic-orchestrator` (running from the main repository checkout, not any
child worktree) issues `git worktree remove <worktree_path>`, gated by
`.claude/hooks/enforce-epic-worktree-removal-gate.ps1`, which denies with reason
`EPIC_WORKTREE_REMOVAL_BLOCKED` unless the epic checkpoint's matching `features[]` record has
`merge_status` in `{merged, worktree_removed}`. On success, `epic-orchestrator` sets
`merge_status: "worktree_removed"` and `worktree_removed_at`.

## Integration-Tip Regeneration

This section applies only to a repository that declares the regenerate path of `## Merge-Conflict Remediation` in `.claude/skills/orchestrate/SKILL.md` (issue #1156). It keeps generated files on the integration branch current after each child merge, so later child syncs do not conflict on them.

- **Default-off.** In this skill, the integration-tip flow runs only when the integration worktree holds a valid config/orchestration-regeneration.json.
  `epic-orchestrator` checks this with `pwsh -NoProfile -File .claude/lib/regeneration/Invoke-RegenerationPath.ps1 -Mode Validate` in the integration worktree; a valid config is one for which Validate mode exits 0, and the term has that meaning throughout this skill.
  Without a valid config, `epic-orchestrator` runs no Tip mode, dispatches no CI, waits for nothing, and appends no entry, so the epic proceeds exactly as before.
- **Post-merge flow.** After it records a child's `merge_status: "merged"`, the epic orchestrator fetches and fast-forwards the integration worktree, then runs `pwsh -NoProfile -File .claude/lib/regeneration/Invoke-RegenerationPath.ps1 -Mode Tip` there.
  When the result is applied and lists changed paths, it stages them with `git add -- <changed paths>`, commits with `git commit -F <message file>` (admitted by the preimplementation allowance `Get-EpicRegenerationAllowance`), and pushes the regeneration commit.
  It then dispatches `CI` on the integration branch with `gh workflow run CI --ref <integration branch>`, even when no regeneration commit was made, and locates the run with `gh run list --commit <integration tip> --workflow CI`; the epic orchestrator polls every 30 seconds for at most 90 minutes.
  It appends an integration_regenerations[] entry with trigger post_feature_merge, the merged child's issue number, the merge and regeneration commits, the command exit code, confined, idempotent, outcome, the CI run id and conclusion, and the verification time.
  The epic orchestrator does not merge another child and does not launch another wave until the integration tip has a successful completed CI run.
- **Not applied.** When the Tip result is not applied, the entry point has restored every path it changed, no regeneration commit is made, the CI dispatch and wait still run, and the entry records outcome not_applied. Later child syncs then reach the feature-side classifier as usual.
- **Child verification.** In epic mode, the child-side check applies: the child runs Validate mode in its feature worktree before merging the integration branch, in fan-in conflict handling and in early-start step 7.
  With a valid config it confirms that the integration tip has a successful completed CI run through `gh run list --commit <integration tip> --workflow CI`; the child polls every 30 seconds for at most 90 minutes, and on timeout it follows the existing wait branch with `blocked_reason: "awaiting_ci"`.
  Without a valid config the child does not wait.

## Documentation Maintenance Boundaries

`epic.md` (the merged manifest + narrative source of truth) and `epic-status.md` (a separate,
epic-orchestrator-maintained status document) are kept distinct. `epic.md`'s frontmatter is the
human-authored, largely static input; automatic epic decomposition is out of scope, so this
file is not repeatedly rewritten. `epic-status.md` is a generated projection only: it is
regenerated (never hand-authored) from the epic checkpoint and is never the source of the DAG.
`epic-orchestrator` maintains `docs/features/epics/<epic-slug>/epic-status.md`, regenerated from
the epic checkpoint at each of the following boundaries, not only at final completion:

- Epic kickoff — initial status table seeded from the manifest (one row per feature: wave,
  status `not_started`).
- Each time a feature's `merge_status` changes (`worktree_created`, `pr_open`, `ci_green`,
  `merge_conflict`, `merged`, `worktree_removed`) — the corresponding row is updated in place.
- Each wave transition (`current_wave` increments).
- Final integration PR opened, green, and merged.

Each row records: `feature_folder`, `issue_num`, `wave_number`, `merge_status`, PR link
(`pr_url`), `merge_commit_sha`, and the four lifecycle timestamps from the epic checkpoint.
`epic-status.md` is a human-readable projection of the epic checkpoint's `features[]` array; the
checkpoint JSON remains the durable, machine-authoritative source.

## Epic-Level Checkpoint

`artifacts/orchestration/epic-orchestrator-state.json` carries `objective`, `route_id: "epic"`,
`epic_feature_folder`, `epic_manifest_path` (which points at
`docs/features/epics/<epic-slug>/epic.md`), `epic_status_doc_path`, `integration_branch`,
`completed_steps`, `next_step`, `last_updated`, `current_wave`, `waves[]`, `features[]`,
`epic_merge_pr`, `epic_issue_num` (the epic-level issue `epic-planner` promoted),
`model_routing_receipts[]` (the routing receipt for each delegation `epic-orchestrator` itself
spawns), and the three receipt arrays (`delegation_receipts[]`, `skill_receipts[]`,
`mcp_call_receipts[]`). The
`merge_status` enum is: `not_started`, `worktree_created`, `pr_open`, `ci_green`,
`merge_conflict`, `blocked_conflict_loop_limit`, `merged`, `worktree_removed`. The optional
`intent` object (projection of the `epic.md` intent block) is validated presence-gated.

Every field needed to re-derive state durably on resume (`worktree_path`, `branch_name`,
`pr_number`, `merge_status`) is re-derivable from `git worktree list --porcelain`, `git branch`,
and `gh pr view --json state,mergedAt,headRefOid` — the checkpoint is a cache of that durable
state, not the source of truth.

Validate the checkpoint through the
`mcp__drm-harness__validate_orchestration_artifacts` call with
`artifact_type: "epic-orchestrator-state"`, supplying the `require_complete` argument on
that same call at the completion gate. The validation is implemented in
`scripts/dev_tools/validate_epic_orchestrator_state.py`.

When a feature carries `cross_epic_depends_on`, the checkpoint also carries the D7 hold records on
that feature and the top-level `cross_epic_main_gate`, both key-gated
(`## Cross-Epic Dependencies (cross_epic_depends_on)`).

Child CI opt-out (issue #1233): `epic-orchestrator` copies `child_ci` from the manifest to the
top level of the epic checkpoint at kickoff; an absent manifest key records nothing and means
`per_child`. The epic checkpoint validators tolerate the key.

**Checkpoint hygiene (issue #673).** The coordinating session never holds a per-feature checkpoint at its own root. Before the first child delegation of a run it moves any `artifacts/orchestration/orchestrator-state.json` at its root to `artifacts/orchestration/handoff/orchestrator-state.issue-<issue-num>.<yyyy-MM-ddTHH-mm>.json`, and writes none there for the rest of the run, because each item's checkpoint lives in that item's worktree. A gated call the coordinator issues on an item's behalf is resolved by the item's issue number and branch, never by the coordinator root.

**Integration-PR checkpoint shape (issue #663).** The integration-to-`main` pull request and its `Agent(pr-author)` delegation are gated against `artifacts/orchestration/epic-orchestrator-state.json`, and no per-feature checkpoint is written for them. Before `epic-orchestrator` opens that pull request, the epic checkpoint carries `route_id: "epic"`, `integration_branch`, `epic_issue_num`, and a `features[]` array in which every entry's `merge_status` is `merged` or `worktree_removed`. Before the `Agent(pr-author)` delegation, `epic-orchestrator` records the `pr-author` routing receipt in that file's `model_routing_receipts[]`. The pr-author gate, the epic base-branch check, the model-routing gate, and the preimplementation gate treat a call as epic scope when its branch signal (or, for a staging command or file edit, the worktree HEAD) equals `integration_branch`; the pull request base must then be `main`.

**Post-fan-in allowance (issue #1136).** Once fan-in is complete, meaning every `features[]` entry records `merge_status` `merged` or `worktree_removed`, the preimplementation gate admits a narrow set of writes on the integration branch that its epic-scope readiness predicate would otherwise deny with `'merge-in-progress'`. The allowance applies only when the worktree HEAD equals `integration_branch` and only for that exact readiness failure. It admits a Write or Edit of `artifacts/pr_body_<N>.md` or `artifacts/pr_body_<N>.receipt.json`, and a `git add` or `git commit` of the status document `docs/features/epics/<epic_feature_folder>/epic-status.md`, where the slug is one plain path segment and agrees with `epic_status_doc_path` when that field is set. A commit may carry only `-m`, `--message`, `-F`, `--file`, and `--trailer`, followed by no pathspec or by `-- <status doc>`; a commit without a pathspec is admitted only when the staged index of the integration worktree is exactly the status document. Two limits apply: a `-F` value or any other token containing a backslash makes the command unresolvable, so use a forward-slash path or `-m`; and in a chained `git add ... && git commit ...` without a pathspec the index is read before the add runs, so issue the commit separately or name `-- <status doc>`. Every other path and command keeps its deny. The allowance (`hook-epic-fan-in.ps1`) is a policy-level control, not a security control.

**Merged-feature follow-up allowance (issue #1141).** Before fan-in is complete, a follow-up on a child feature that has already merged into the integration branch, such as an evidence or documentation correction, is made in the integration worktree on the integration branch. The preimplementation gate admits it for the same exact `'merge-in-progress'` readiness failure, on the integration branch only, when the matching `features[]` entry of the epic checkpoint qualifies: `merge_status` is `merged` or `worktree_removed`, the `feature_folder` basename (after an optional `docs/features/active/` or `docs/features/completed/` prefix) is one plain path segment, `merge_commit_sha` is 40 or 64 lowercase hex characters, and `pr_number` is an integer greater than 0. The allowed roots are `docs/features/active/<basename>/` and `docs/features/completed/<basename>/` of each qualifying feature, plus the epic status document. The gate admits a Write or Edit whose path lies under an allowed root, a `git add [--] <paths>` whose every operand does, and a `git commit` carrying only `-m`, `--message`, `-F`, `--file`, or `--trailer`, followed by `-- <paths>` under the allowed roots or by no pathspec when the staged index is non-empty and every entry lies under an allowed root. `-a`, `--all`, `--amend`, `-A`, any other flag, globs, `..` segments, backslashes, chained non-git commands, and sibling folders such as `<basename>-x/` keep their unchanged deny. The epic checkpoint entry is the only evidence: the allowance reads no per-item checkpoint. Code corrections are not follow-ups; they go through a new orchestrated child. Agents never hand-author a readiness checkpoint to pass the gate. The allowance (`Get-EpicMergedFeatureFollowUpAllowance` in `hook-epic-fan-in.ps1`) is a policy-level control, not a security control.

Fast mode (issue #1246): at kickoff the epic checkpoint always records the top-level keys
`fast_mode` (JSON boolean) and `fast_mode_source` (`"manifest"`, `"argument"`, or `"default"`); an
epic checkpoint without the key is off. Under fast mode a child's `features[]` entry carries the
tolerated object `direct_merge` with `head_sha`, `requested_at`, and, after the merge, `merged_at`;
no new `merge_status` value is used. A child checkpoint records `fast_mode: true` only when fast
mode is on.

## Completion Requirements

`epic-orchestrator` must not report completion until:

1. Every feature in the manifest has `merge_status` in `{merged, worktree_removed}`.
2. The final integration-to-`main` PR has merged and `epic_merge_pr.merge_commit_sha` is
   recorded, and it is recorded only after the merge is confirmed by polling and ancestry check.
3. `docs/features/epics/<epic-slug>/epic-status.md` reflects the completed state.
4. The epic checkpoint passes `validate_epic_orchestrator_state_text` with
   `require_complete=True`.

When a feature carries `cross_epic_depends_on`, completion also requires a released
`cross_epic_main_gate` with one entry per distinct prerequisite epic.

## Nesting Depth

This chain runs three levels of subagents below the main session: the coordinator at depth 1, each per-feature `orchestrator` at depth 2, and the specialists that orchestrator delegates to at depth 3. Only the depth-2 orchestrator needs the `Agent` tool below the coordinator; specialists do not delegate.

Requirement: Claude Code 2.1.219 or later, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` unset or at least 3, and the skill invoked from the main session. A run started inside a subagent or fork adds one layer, and a lower limit withholds the `Agent` tool from the per-feature orchestrators.

Outcome when the depth is insufficient: an agent that starts without the `Agent` tool records `blocked_reason: "spawn_agent_unavailable"`, does no specialist work, and returns a line beginning `AGENT_TOOL_UNAVAILABLE`; a coordinator that receives that line from a child halts with the same reason instead of doing the child's work. The `enforce-epic-invocation-origin.ps1` hook also denies a chain delegation with `NESTING_DEPTH_INSUFFICIENT:` when the configured limit is below 3.

Fallback: when the depth cannot be raised, the main session itself launches each per-feature `Agent(orchestrator)` with the same delegation prompt the coordinator would have sent, including `Preparation mode: true` on the preparation path, so each orchestrator runs at depth 1 and its specialists at depth 2.
