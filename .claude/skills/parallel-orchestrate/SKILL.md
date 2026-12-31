---
name: parallel-orchestrate
description: Execute a prepared parallel run for the parallel-orchestrator agent — cohort scheduling under a max_concurrency cap, per-item fan-out onto isolated worktrees branched from origin/main, per-item merge to main after durably confirming CI green, worktree cleanup, and the generated parallel-status.md projection. There is no integration branch and no final integration pull request.
argument-hint: "[parallel-manifest-path | parallel-slug]"
context: fork
agent: parallel-orchestrator
---

# Parallel Orchestrate Skill

A user invocation (`/parallel-orchestrate <parallel-manifest-path>`) forks the
`parallel-orchestrator` agent with this procedure in context. The parallel manifest path (or
parallel slug) for this run is:

$ARGUMENTS

This skill frames work for the `parallel-orchestrator` agent, parallel to how
`.claude/skills/orchestrate/SKILL.md` frames work for `orchestrator`. It documents manifest
consumption, cohort consumption and ordering, the cohort barrier and `max_concurrency` slot
filling, the per-item branch and worktree lifecycle, the child kickoff parameter, model selection,
per-item merge to `main`, per-item merge-conflict handling, worktree cleanup,
`parallel-status.md` maintenance, checkpoint persistence, and completion, so that the procedure is
not re-derived ad hoc on each parallel run.

Each item on this surface ships independently: an item's pull request targets `main` directly.
There is no integration branch, no final integration pull request, and no fan-in path anywhere in
this procedure. Scheduling order comes only from computed blast-radius contention recorded in the
cohort table; there is no `depends_on` field on this surface.

Every section below is self-contained. A cross-reference names another section by its exact
heading text, never by position or number, so a section can be added or extended without
reflowing, reordering, or renumbering anything else in this file. The sections
`## Mutation Protocol (F6)`, `## Enforcement Hooks (F7)`, and `## Radius Drift Detection (F8)`
are reserved for the wave-4 features named in them: each is appended to by its own feature and
must not be relocated.

## Prerequisites

Before proceeding, `parallel-orchestrator` must:

1. Read `CLAUDE.md` for repository tone policy and architectural context.
2. Read the applicable `.claude/rules/` files for the languages in scope, including
   `.claude/rules/parallel-orchestration.md`, which is the schema authority for this surface.
3. Read the policy files listed in the compliance reading order section of `CLAUDE.md`.

## Parallel Manifest Consumption

The run manifest is the YAML frontmatter of `.dev/parallel/<slug>/parallel.md`, authored
by `parallel-planner` on the planner-owned branch `parallel/<slug>-plan`. That branch is not an
integration branch: no item branch merges into it, it merges into no item branch, and it holds
only run-level artifacts under `.dev/parallel/<slug>/`.

The one other permitted tree is `.claude/agent-memory/` (issue #1273): `parallel-orchestrator` commits its own agent memory notes on `parallel/<slug>-plan` at each halt and in Run Closing substep 3, using the commit point sequence of `## Agent Memory Commit Points` in the `orchestrate` skill (`Invoke-AgentMemoryCommitCheck.ps1`, then `git add -- <paths>`). Ignored mode records "ignored, nothing to commit" and continues; a privacy finding or invalid configuration stages nothing and halts. It never commits memory directly to the trunk (`main`).

**This section is not a schema authority.** The manifest schema, the checkpoint schema, and all
nine parallel enums are defined once as prose invariants in
`.claude/rules/parallel-orchestration.md` (manifest invariants M1 through M7) and are enforced by
the F3-owned validators `scripts/dev_tools/parallel_manifest_contract.py` and
`scripts/dev_tools/validate_parallel_orchestrator_state.py`, with the manifest half reachable on the
destination-runtime path as `bash .claude/lib/bash/validate-parallel-manifest.sh`. This is a deliberate delta from
`.claude/skills/epic-orchestrate/SKILL.md`, whose manifest section carries its schema inline. Read
the schema from the rule file and the validators; consume it here and never redefine or extend it.

Consumption rules:

- `issue_num` is the primary key for every item reference. It is the stable GitHub issue number,
  so it does not drift when an item's folder moves from `.dev/active/` to
  `.dev/completed/`.
- Read `mode` (`closed` or `open`, defaulting to `closed`), `max_concurrency` (an integer from 1
  through 32, defaulting to 4), and each item's identity and state: `feature_folder`, `kind`,
  `state`, and `blast_radius`.
- The manifest is read-only to `parallel-orchestrator`. It is static input authored by
  `parallel-planner`: never write it, rewrite it, or back-fill a field into it.
- The manifest carries no `depends_on` key at any level and no top-level `integration_branch` key.
  Presence of either is an explicit rejection, not a tolerated extra field.
- A malformed manifest is rejected before any kickoff, recorded as a synthetic Blocking finding in
  the checkpoint. Do not guess a repair, do not silently skip the offending item, and do not launch
  a partial cohort. Validate with the destination-runtime bash entry point, which needs no Python
  interpreter and is published by push-down alongside `.claude`:
  `bash .claude/lib/bash/validate-parallel-manifest.sh .dev/parallel/<slug>/parallel.md`.
  Its non-zero exit is the rejection signal and its printed error list, one error per line on
  stdout, is the content of the Blocking finding; exit 1 means the manifest is invalid and exit 2
  means the file is unreadable or uses a YAML construct outside the supported subset. Consume
  `mode` and `max_concurrency` through the same entry point's `--print-mode` and
  `--print-max-concurrency` subcommands rather than reading the frontmatter directly.
  `validate_parallel_manifest_text` in `scripts/dev_tools/parallel_manifest_contract.py` remains the
  repository authority and the parity reference. Manifest validation is deliberately not an MCP
  artifact type.

## Cohort Consumption and Ordering

`cohorts[]` is an input, not a computation. Each entry has the shape
`{ index, generation, item_keys[] }` and is seeded by `parallel-planner` at `generation: 0` from
the deterministic Welsh-Powell coloring in `scripts/dev_tools/parallel_cohort_computation.py`.

`parallel-orchestrator` consumes the recorded partition and never computes or recolors one:

- Cohort computation belongs to the cohort-scheduler library that `parallel-planner` calls.
- Recoloring after a membership change belongs to F6; recoloring after a drift event belongs to F8.
- Read `recolor_generation` and schedule only from the cohorts whose `generation` equals it.

Items within a cohort are non-conflicting by construction — a cohort is an independent set in the
conflict graph — so they may branch from the same `main` tip and may merge in any order. After one
same-cohort item merges, another same-cohort item's pull request, based on the older tip, remains
mergeable, and GitHub produces a merge commit.

The conflict graph the cohorts project was computed by a contention relation that fails closed.
Since the blast-radius corrections of issue #452 (merged as PR #453), that relation reports more
contention rather than less: separator-free repository-root shared surfaces are reached from plan
and specification text, and path comparison honours listed-directory prefixes on both sides. Build
on that corrected behaviour. Never narrow a radius, re-derive a partition, or reinterpret an edge
in order to combine two cohorts or widen a launch batch.

## Cohort Barrier and Max-Concurrency Slot Filling

Two independent controls govern every launch. The cohort barrier governs when an individual item
may start. `max_concurrency` governs how many eligible items run at once. Neither substitutes for
the other.

**Cohort barrier (per-edge).** An item may start only when every conflicting neighbour
(`conflict_edges[]`) that sits in a strictly prior current-generation cohort has `merge_status` of
`merged` or `worktree_removed`. `ci_green` does not satisfy the barrier: the pull request is not
merged, so its work is not on `main`. Same-cohort and later-cohort neighbours do not hold an item
back, and items with no conflicting prior-cohort neighbour may start regardless of other cohorts'
progress. The barrier is a predicate over one item's own conflict edges, not a global gate over
whole cohorts.

Evaluate the predicate only against durable state read from `git worktree list --porcelain`,
`git branch`, and `gh pr view --json state,mergedAt,headRefOid` — never from an in-memory
completion notification. A blocked item (`blocked_ci_loop_limit` or `blocked_drift`) is neither
`merged` nor `worktree_removed`, so it holds every conflicting later-cohort neighbour and,
transitively, the tail of its own conflict component; items outside that component are unaffected.

**Precedence.** An item named as `after` in an active `precedence[]` entry (the operator ordering
input declared in `## Prepared-Item Admission (issue #1047)` of
`.claude/rules/parallel-orchestration.md`) may start only when its `before` item has `merge_status`
`merged` or `worktree_removed`, whatever the two items' cohorts. A `withdrawn` predecessor releases
the constraint, and a `blocked` predecessor holds its dependent. Layer 1 enforces this rule through
`Test-ParallelCohortBarrierClear` in `.claude/hooks/enforce-parallel-cohort-barrier-helpers.ps1`,
which denies a target whose predecessor is not released and fails closed on a missing predecessor
record. The `/parallel-add` skill runs the helper's `test-precedence` subcommand for each new
ordering and rejects an unjustified flag with `precedence_not_justified` (issue #1164): a
`kind: "cost"` entry must name a returned edge, and a `kind: "correctness"` entry needs a
non-empty `reason`. A legacy entry without kind is held the same way: it is honoured unchanged by
this rule and is not re-tested. A tolerated pair, whose merge time does not exceed its gain, runs
without a barrier. Layer 2 does not check the precedence ordering: the Python orchestrator-state
validator checks the shape of `precedence[]` entries (`kind`, `reason`) when present but not the
ordering, and its retrospective invariant reads `conflict_edges[]` only.

**`current_cohort` is a progress indicator, not a gate.** `current_cohort` is the LOWEST
current-generation cohort index that still contains a non-terminal, non-withdrawn item. It is
recomputed and written only on durable confirmation from `git worktree list --porcelain`,
`git branch`, and `gh pr view --json state,mergedAt,headRefOid` — never from an in-memory
completion notification. It gates nothing: no item's eligibility is decided by comparing it to
`current_cohort`, because eligibility is the per-edge predicate above. It is reported in the status
document, is the base index the mutation engine recolors from, and is bounded by rule invariant 14,
whose text is unchanged. Because the barrier is per-edge, in-flight items are not confined to
`current_cohort`; the highest current-generation index any pinned item occupies is a separate value
(`highest_pinned_cohort`, see `## Membership Mutation Protocol (F6)`).

**Safety argument.** An item that starts under the per-edge rule while a non-conflicting
prior-cohort item is still open branches from a `main` that lacks only non-conflicting merged work.
That is byte-for-byte the situation the same-cohort merge-order text above already accepts as safe:
"Items within a cohort are non-conflicting by construction — a cohort is an independent set in the
conflict graph — so they may branch from the same `main` tip and may merge in any order." The
per-edge barrier extends that accepted situation across cohort boundaries without weakening it,
because the only work the starting item can be missing is work it does not conflict with. That
same-cohort text is unchanged by this rule.

**Availability argument.** Under a global barrier a single `blocked_ci_loop_limit` or
`blocked_drift` item halts every lane, because no item of the next cohort may start until every
item of the current one is terminal. Under the per-edge rule the blocked item holds only its own
conflict component's tail: its conflicting later-cohort neighbours, and transitively theirs.
Unrelated lanes keep advancing. That is the difference between one stuck item stalling a 13-lane
run and one stuck item stalling one lane.

**`max_concurrency` slot filling.** `max_concurrency` caps the number of simultaneously in-flight
items independently of cohort size: a cohort of twelve items executes at most `max_concurrency`
items at a time. Fill slots in ascending item-key order, keyed on `issue_num`, and refill each
freed slot with the next unstarted item of the current cohort in that same ascending item-key
order. A cohort larger than `max_concurrency` therefore launches in several batches, each from the
`main` tip recorded for that batch. The batching is a pure function, reached on the
destination-runtime path as
`bash .claude/lib/bash/compute-concurrency-batches.sh --keys "<k1> <k2> ..." --max-concurrency <n>`.
It prints a compact JSON array of arrays, returns the batches in order, and sorts the keys itself,
so determinism does not depend on caller ordering.
`compute_concurrency_batches(cohort_item_keys, max_concurrency)` in
`scripts/dev_tools/parallel_cohort_computation.py` remains the repository authority and the parity
reference.

**Mechanical enforcement of the barrier is F7 scope, not this feature's.** F7 delivers a two-layer
design, because no single `PreToolUse` hook can validate a batch of concurrent `Agent` calls: hooks
fire per call with no cross-call state visibility.

- Layer 1, per-call deterrent: `.claude/hooks/enforce-parallel-cohort-barrier.ps1`, a `PreToolUse`
  hook on the `Agent` matcher. It fires when `subagent_type == "orchestrator"` and the serialized
  prompt carries the parallel kickoff marker, resolves the target item, reads
  `artifacts/orchestration/parallel-orchestrator-state.json`, and denies with reason
  `PARALLEL_COHORT_BARRIER_BLOCKED` unless every conflicting item in a prior cohort is `merged` or
  `worktree_removed`.
- Layer 2, retrospective backstop: a cohort-ordering invariant inside
  `validate_parallel_orchestrator_state_text`, enforced at `parallel-orchestrator` `SubagentStop`
  time, appending `PARALLEL_COHORT_BARRIER_VIOLATION` when the ordering invariant is violated.

Neither layer is shipped by this feature; both are named here so the obligation is legible to an
operator and to the F7 planner. Until F7 lands, the barrier is enforced by this procedure alone.

**The two layers fail closed differently, and the difference is deliberate.** Do not read either
layer's silence as permission.

- Layer 1 is PROSPECTIVE and evaluated per launch, so it denies fail-closed on every condition that
  leaves the target's own eligibility unknowable: a missing or unparseable checkpoint, an unresolved
  feature-folder token, a missing `items[]` record for the target, a target with no
  current-generation cohort assignment, a missing neighbour record, and a missing neighbour
  `merge_status`. Its one permissive case is neighbour-side: a NEIGHBOUR that carries no
  current-generation cohort assignment is skipped rather than denied, because such a neighbour sits
  in no prior cohort and therefore constrains nothing.
- Layer 2 is RETROSPECTIVE and evaluated per edge, so it is deliberately silent on an edge it cannot
  judge; a malformed edge is invariant 15's to report, not the barrier's. It applies three readings
  of the same edge. The STRUCTURAL reading rejects two conflicting items colored into the same
  current-generation cohort outright — a violation Layer 1 has no counterpart for, because Layer 1
  only ever asks about strictly prior cohorts. The STATUS reading is the retrospective
  contrapositive of the per-edge launch rule. The TEMPORAL reading rejects
  `merged_at(earlier) > worktree_created_at(later)`, and degrades to the status reading alone when
  either timestamp is absent or is not a string.

## Per-Item Branch and Worktree Lifecycle

1. Run one `git fetch origin main` immediately before each launch batch, so every item in that
   batch branches from the same current remote `main` tip rather than from a stale local ref.
   The unit is the launch batch, not the cohort: under the per-edge barrier a cohort's items
   become eligible at different times, and a cohort larger than `max_concurrency` launches in
   several batches, so a per-cohort fetch would leave later batches on a stale tip. Record the
   fetched tip for each batch.
2. Each item's worktree is created by that item's delegation spawn,
   `Agent(orchestrator, isolation: "worktree", run_in_background: true)`, branched from
   `origin/main`. Do not create or check out item worktrees by hand.
3. `parallel-planner` created and pushed each item's feature branch from `origin/main` at
   preparation time, and that branch is reused unchanged as the item's execution branch, so the
   spawn checks out an existing branch whose base is `origin/main`. Because that base may be older
   than the fetched tip, the item's own run reconciles its branch against the fetched `origin/main`
   tip at execution start. Real path overlap that survives that reconciliation is drift; the
   conflict outcome is handled per `## Per-Item Merge-Conflict Handling`, and drift recording
   itself belongs to F8.
4. Each item's pull request base branch is `main`. Record `worktree_path`, `branch_name`,
   `pr_number`, and `pr_url` for the item, and set `merge_status: worktree_created` at spawn.
5. Worktree removal is the terminal step of this lifecycle and is specified in
   `## Worktree Cleanup`.

No integration branch is created, fetched, pushed, or referenced at any point in this lifecycle.
There is no final integration pull request and no fan-in path: the epic surface's
integration-branch lifecycle has no counterpart on this surface, and its absence is structural
rather than an omission.

**Checkpoint hygiene (issue #673).** The coordinating session never holds a per-feature checkpoint at its own root. Before the first item delegation of a run it moves any `artifacts/orchestration/orchestrator-state.json` at its root to `artifacts/orchestration/handoff/orchestrator-state.issue-<issue-num>.<yyyy-MM-ddTHH-mm>.json`, and writes none there for the rest of the run, because each item's checkpoint lives in that item's worktree. A gated call the coordinator issues on an item's behalf is resolved by the item's issue number and branch, never by the coordinator root.

### Resuming a Stopped Item (issue #1274)

- **No gate step-aside is needed.** A parallel coordinator root on `parallel/<slug>-plan` is not epic scope, so the target-mixed denial of an epic child does not arise for a parallel item, and neither the bound-child step-aside nor the child recovery leg of the preimplementation gate applies. The resume prompt shape still applies: the resumed item orchestrator's prompt carries one `branch: <branch_name>` line and the canonical issue line `Canonical issue number for this feature is <N>.`, repeated in its worker delegations, and the item and its workers use the sibling-worktree command forms of `.claude/rules/bash-command-shape.md`.
- **Shared recovery steps.** The `child-worktree-recovery` skill and its script, the per-task executor commits, the branch-plus-issue stop-hook resolution, and the `gate_denial` record apply to parallel items unchanged.
- **Item checkpoint not ready.** For a parallel item whose checkpoint is not ready, the recovery script still plans the receipt and prints the commands, but each printed `git -C <W>` command is decided by the item's own checkpoint in W and may be denied; make that item's own checkpoint ready, or resume the item, before running them.

## Parallel-Mode Kickoff Parameter

When `parallel-orchestrator` delegates an item to `Agent(orchestrator)`, the delegation prompt
carries exactly these five elements.

1. The literal marker line:

   > `Parallel mode: true. parallel_slug: <slug>. parallel_checkpoint_path: artifacts/orchestration/parallel-orchestrator-state.json. cohort_index: <n>. PR base branch MUST be main; pass --base main to gh pr create.`

   The token `Parallel mode: true` must appear exactly: it is the marker F7's Layer 1 barrier hook
   matches on. The clause `PR base branch MUST be main` is the child's explicit base-branch
   instruction, recorded as prompt text rather than left to a base-branch ancestry heuristic.
   The prompt also instructs the child to record top-level `parallel_mode: true` and
   `parallel_slug: <slug>` in its first per-feature checkpoint write (issue #997). Both keys are
   unvalidated; the merge gate's green-CI branch declines a checkpoint that carries either, so a
   parallel child that records them cannot merge its own pull request through that branch; the exclusion is best-effort when the keys are omitted.
2. The item's active feature folder path, written literally as `.dev/active/<basename>`.
   The child needs it for its own operation, and F7's Layer 1 hook resolves the target item by
   scanning the prompt for exactly that path shape, so the path is emitted as a bare path token.
3. The canonical issue number line, which is the item key.
   For a combined item (issue #1013), element 3 is followed by the line `Combined issues: #A #B`,
   naming every other member issue of the combination recorded in the item's
   `combined_issue_nums`, and the prompt instructs the child to carry every member on its pr-author
   line, `Author-asserted autoclose issues: #A #B`, so the one pull request closes every member
   issue. The added line is part of element 3, not a further element.
4. The item's committed `plan-path`, together with the resume instruction: resume at atomic
   execution from that plan rather than re-running promotion, research, or planning. The item's
   prepared feature folder and approved atomic plan are already committed and preflight-clear on the
   item's own pushed feature branch.
   The prompt also carries the item's admitted plan hash as `plan-hash: <hex>` and instructs the child, before any other step, to run `git rev-parse HEAD:<plan-path>` and to stop with `blocked_reason: premise_falsified` when the printed hash differs from `<hex>`.
   The `<hex>` value is the item's `plan_hash` from the orchestrator checkpoint item, else the
   kickoff `## Integrity` row for its plan path. The check runs before the child reconciles with
   `origin/main`, so a plan that changed after admission never reaches atomic execution.
   The execution child starts a new checkpoint in its own worktree, and the preparation checkpoint
   does not carry over, so the prompt also instructs the child to verify the item's GitHub issue
   read-only (gh issue view), not to call `potential_to_issue` or the promotion-entry tool, and to
   record its own top-level `issue_adoption` object per `.claude/rules/orchestrator-state.md`,
   with origin `filed_before_orchestration` unless the issue was transferred, waiving
   `potential_to_issue` and the promotion-entry tool for the checkpoint's promotion-type. When a
   lifecycle record for the item exists under `.dev/potential/promoted/`, the child cites
   it as `potential_record`. The preparation child already created and committed the item's feature
   folder, so the prompt also instructs the execution child not to call
   `new_active_feature_folder`, to confirm the folder read-only
   (`git cat-file -t HEAD:<feature-folder>` prints `tree`), to add `new_active_feature_folder` to
   `waived_tools`, and to record `issue_adoption.feature_folder_record` with `path` equal to the
   checkpoint `feature-folder`, `verified_via` `git_cat_file_head`, `verified_at`, and `evidence`.
5. The model-budget marker line `model_budget.fable_policy: <disabled|available|preferred>.`

Spawn parameters, passed on the `Agent` call and never written into the prompt text:
`isolation: "worktree"`, `run_in_background: true`, branch base `origin/main`, and `model` equal to
that item's model routing receipt's resolved model.

A recorded `Owner directives:` block is not a kickoff element. The coordinator records a directive for an item in the ledger `artifacts/orchestration/owner-directives.jsonl` of that item's worktree, or of the parallel worktree, with the item's issue and branch as its scope; there is no run-wide fan-out, so each entry applies only to the item it names. Pass-down is hook-level: on Claude Code the PreToolUse hook `enforce-owner-directive-pass-down.ps1` reads the item's checkpoint and ledger and the parallel checkpoint and ledger for every worker of that item, so the directive reaches a running child without the parallel orchestrator acting. The parallel orchestrator never authors or edits entries (pass-through rule of the `owner-directives` skill).

**Band and receipt source.** The parent reads each item's `complexity_band` and
`model_routing_receipt` from the planner checkpoint `artifacts/orchestration/parallel-planner-state.json`.
When the planner checkpoint is unavailable, the committed kickoff artifact's `## Item Summary`
`complexity` column is the fallback band source. The parent passes `model` equal to the receipt's
`model` when the run's `fable_policy` equals the receipt's `fable_policy`; otherwise it re-resolves
with `Resolve-DelegationModel -Agent orchestrator -Band <band> -FablePolicy <run fable_policy>` and
passes that result.
An item admitted through `/parallel-add` appears neither in the planner checkpoint
`artifacts/orchestration/parallel-planner-state.json` `items[]` nor in the kickoff
`## Item Summary`; for such an item the band source is that item's `complexity_band` on the
orchestrator checkpoint `artifacts/orchestration/parallel-orchestrator-state.json` `items[]`. An
admitted item carries no `model_routing_receipt`, so the parent resolves `model` at spawn time as
`model_policy.complexity_to_model[<band>]` from `config/orchestration-routing.json` under the
run's `fable_policy`, with `fable` clamped to `opus` when `fable_policy` is `disabled`. That result
equals `Resolve-DelegationModel -Agent orchestrator -Band <band> -FablePolicy <run fable_policy>`
because `preferred_overlay.agents` does not include `orchestrator`. The parent passes that explicit
`model` on the spawn rather than relying on the frontmatter default, and it stops rather than
spawning without `model` when the admitted item has no `complexity_band` on the orchestrator
checkpoint.

Negative obligations on the prompt:

- It never carries `Preparation mode: true`. Preparation fan-out belongs to `parallel-planner` and
  to F6's admission path; an item that reaches this procedure is already prepared.
- It never carries the epic-mode marker line that `.claude/skills/epic-orchestrate/SKILL.md`
  emits — the marker whose text is `Epic mode` followed by the value `true` — so the epic
  wave-barrier hook does not fire on a parallel child. That marker's value is deliberately not
  written out anywhere in this file, so no file this feature delivers carries an epic-mode marker
  string.
- It contains no instruction for the child to merge its own pull request. The parent performs each
  item's merge, as specified in `## Per-Item Merge to Main (Merge-on-Green)`.

Excluded from the prompt as parent-side concerns: the item's declared blast radius,
`max_concurrency`, and `mode`. Keeping the prompt minimal preserves the child contract unchanged.

The run gates `enforce-orchestration-preimplementation-gate.ps1`, `enforce-parallel-cohort-barrier.ps1`, and `enforce-parallel-drift-gate.ps1` locate the parallel checkpoint by the `parallel_slug:` value of the marker line. They select the single live worktree whose `artifacts/orchestration/parallel-orchestrator-state.json` records `route_id` `parallel` and that slug, and deny the delegation with `TARGET_WORKTREE_NOT_DERIVABLE` or `TARGET_WORKTREE_AMBIGUOUS` when none or more than one matches. The child run's own delegations to implementation agents carry the canonical issue-number line and `branch:` label defined in `.claude/skills/orchestrate/SKILL.md` `## Issue Number Consistency`.

## Model Selection

When `parallel-orchestrator` delegates an item to `Agent(orchestrator)`, the prompt appends the
session model-budget kickoff marker line, following the existing kickoff-marker pattern:

> `model_budget.fable_policy: <disabled|available|preferred>.`

The item's own `orchestrator` reads that line and applies the two-axis model-selection mechanism
documented in `.claude/skills/orchestrate/SKILL.md` (`## Model Selection`): it assesses a
judgment-based `complexity_band`, records `complexity_assessments[]` and
`model_routing_receipts[]`, and resolves each of its own delegations' model tier under the given
`fable_policy`. The canonical, tested reference implementations are `Get-ComplexityFloor` and
`Resolve-DelegationModel` in `.claude/lib/model-routing/ModelRouting.psm1`. When the marker is
absent, the value is `model_budget.fable_policy` in `config/orchestration-routing.json`,
the single authority for the default. Every child delegation prompt carries the resolved
`model_budget.fable_policy: <value>.` line, and the coordinator never omits it.

`parallel-orchestrator` spawns exactly one delegation channel, `Agent(orchestrator)`, one
delegation per item. It applies the same per-delegation resolution to that channel and passes
`model` equal to the routing receipt's `model` on the spawn call. It MUST NOT omit `model` — an
omitted `model` falls back to the delegate's frontmatter default, `opus`, which suppresses a
`fable` resolution — and MUST NOT hard-code `model=opus` in a way that overrides the resolved
routing model.

The band and receipt for each item come from the planner checkpoint
`artifacts/orchestration/parallel-planner-state.json`: the parent reads the item's `complexity_band`
and `model_routing_receipt` there. When the planner checkpoint is unavailable, the committed kickoff
artifact's `## Item Summary` `complexity` column is the fallback band source. The parent passes
`model` equal to the receipt's `model` when the run's `fable_policy` equals the receipt's
`fable_policy`; otherwise it re-resolves with
`Resolve-DelegationModel -Agent orchestrator -Band <band> -FablePolicy <run fable_policy>` and
passes that result.
An item admitted through `/parallel-add` appears neither in the planner checkpoint
`artifacts/orchestration/parallel-planner-state.json` `items[]` nor in the kickoff
`## Item Summary`; for such an item the band source is that item's `complexity_band` on the
orchestrator checkpoint `artifacts/orchestration/parallel-orchestrator-state.json` `items[]`. An
admitted item carries no `model_routing_receipt`, so the parent resolves `model` at spawn time as
`model_policy.complexity_to_model[<band>]` from `config/orchestration-routing.json` under the
run's `fable_policy`, with `fable` clamped to `opus` when `fable_policy` is `disabled`. That result
equals `Resolve-DelegationModel -Agent orchestrator -Band <band> -FablePolicy <run fable_policy>`
because `preferred_overlay.agents` does not include `orchestrator`. The parent passes that explicit
`model` on the spawn rather than relying on the frontmatter default, and it stops rather than
spawning without `model` when the admitted item has no `complexity_band` on the orchestrator
checkpoint.

`route` is never an input to model selection. `route` remains file-count driven and governs only
agents, skills, and MCP tools. A skill whose frontmatter `context` field holds the value `fork`
inherits the parent model and ignores a model override, so model selection applies to agent
delegations, not to fork-routed skill invocations.

## Per-Item Merge to Main (Merge-on-Green)

The parent — `parallel-orchestrator` — performs each item's merge to `main`. The child contract is
unchanged: `.claude/skills/orchestrate/SKILL.md` is **not modified by this feature**.
Issue #997 amends `.claude/skills/orchestrate/SKILL.md` for standalone runs only: a standalone run with a green S9 gate merges its own pull request, and a parallel child never merges its own pull request.
Its step 9 mentions `parallel_mode` only to exclude a parallel child from that standalone merge.
There is no `parallel_merge` object in the child checkpoint and no parallel-specific condition on
the child's PR Creation Gate.

Issue #744 later amended two parts of that child contract for CI-dependent acceptance criteria,
whose verification requires the result of CI on the item's pull-request head: PR Creation Gate
condition 2 and step S9 of `.claude/skills/orchestrate/SKILL.md`. The child checks those criteria
off in its own worktree, pushes the check-off commit to its pull-request branch, and re-runs S9
before DONE. The parent never commits acceptance-criteria check-offs from the coordinator root.

Procedure, per item:

1. The item's child orchestration runs unmodified, with `epic_mode` `false` or absent, and finishes
   at its own DONE. The child's PR Creation Gate condition 6 already requires
   `ci_gate.conclusion == "success"`, so at child DONE the item's pull request is open against
   `main` and every check on its head SHA passed or was skipped. The child is never instructed to
   merge its own pull request.
2. On child completion, durably confirm pull-request state and check conclusion with
   `gh pr view --json state,mergedAt,headRefOid` and an unconditional re-read of every check on
   that head, never from an in-memory completion notification or from the child's DONE report
   alone. Run `gh pr checks <PR> --json bucket,name,state,link,workflow` and parse its output with
   `pwsh -NoProfile -File .claude/lib/ci-gate/Invoke-CiGateParser.ps1 -ChecksJson <checks-json> -HeadSha <headRefOid>`.
   Record `merge_status: ci_green` only when that parser conclusion is `success`; on `failure` or
   `pending`, or when `gh pr checks` fails with a "no checks reported" error, do not record
   `merge_status: ci_green` and do not run `gh pr merge`.
   Before recording `merge_status: ci_green`, confirm that the `headRefOid` value equals the
   `ci_gate.head_sha` the child reported at DONE and that the child reported no pending
   CI-dependent acceptance criteria. When either check fails, do not record
   `merge_status: ci_green` and do not run `gh pr merge`; the item waits until its child pushes
   the check-off and re-runs S9, and the parent does not commit the check-off itself.
   **Turn gap.** A child can end its turn with its pull request open and its CI green gate still
   pending. On every child completion, read the child checkpoint
   `<worktree>/artifacts/orchestration/orchestrator-state.json`, with the worktree path located by
   `git worktree list --porcelain`. When its `step9_status` is not `passed` or its `blocked_reason`
   is `awaiting_ci`, keep `merge_status: pr_open` and treat the item as not done: poll
   `gh pr checks` through the parser above until the conclusion is terminal, then
   re-delegate the child once to resume at the CI green gate, by the same re-delegation mechanism as
   `## Per-Item Merge-Conflict Handling`; a CI-failure cycle counts toward `remediation_loop`.
   Record `ci_green` only after that resumed run reports its CI green gate `passed`.
   **Concurrent review.** When the child checkpoint records `review_mode: "concurrent"`, do not
   record `merge_status: ci_green` and do not run `gh pr merge` until its last
   `review_outcomes[]` entry is `PASS` at a current head, as the join in
   `## Concurrent Review and CI (review_mode)` of `.claude/skills/orchestrate/SKILL.md` defines it;
   keep `merge_status: pr_open` and treat the item as not done. Issue #1097 amends
   `.claude/skills/orchestrate/SKILL.md` for every new run and adds no parallel-specific condition
   to the child's PR Creation Gate. The merge gate reads the child through the item target, so
   this step is the backstop when that target does not resolve.
3. Execute `gh pr merge --merge <PR>` for that item's pull request, whose base is `main`.
   Do not pass `--delete-branch` or `--auto`. A zero exit status does not prove a merge: when
   `main` uses a merge queue, `gh pr merge` exits 0 after it enqueues the pull request or enables
   auto-merge (issue #952). Confirm the merge before step 4. Every 30 seconds, for at most 90
   minutes, read the pull-request state with
   `gh api graphql -f query='query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){pullRequest(number:$number){state mergedAt isInMergeQueue mergeCommit{oid} autoMergeRequest{enabledAt}}}}' -F owner='{owner}' -F name='{repo}' -F number=<PR> --jq .data.repository.pullRequest`
   and classify it with
   `pwsh -NoProfile -File .claude/lib/ci-gate/Invoke-MergeConfirmationParser.ps1 -PrJson <snapshot-json> -AsJson`.
   On `pending`, read again. When the 90 minutes are exhausted, report the item as
   `awaiting_merge_queue`, leave its `merge_status` at `ci_green`, and do not record `merged`.
   On `merged`, run `git fetch origin main` and
   `git merge-base --is-ancestor <merge-commit-oid> origin/main`; the merge is confirmed only
   when that command exits 0. On `not_queued`, read `gh pr view <PR> --json mergeable`: a
   `CONFLICTING` value enters `## Per-Item Merge-Conflict Handling`, and any other value is a
   merge-group CI failure that re-delegates the item's child to merge `origin/main` and re-run
   S9 as one CI-failure remediation cycle, consuming a remediation attempt. On `closed`, stop
   and report a failure for the item. Never re-issue `gh pr merge` in a loop after a
   `not_queued` outcome.
4. Record `merge_commit_sha`, `merged_at`, and `merge_status: merged` only after the merge is
   confirmed by polling and ancestry check, then regenerate
   `.dev/parallel/<slug>/parallel-status.md`.
5. On a merge failure caused by a conflict, follow `## Per-Item Merge-Conflict Handling`.

**Merge-gate authorization.** `.claude/hooks/enforce-epic-merge-gate.ps1` is a project-wide
`PreToolUse` Bash-matcher hook that denies every merge or merge-queue enqueue action (any
`gh pr merge` spelling except a pure `--disable-auto`, and every `gh api` merge or enqueue
mutation; issue #952) unless a checkpoint satisfies
one of its allow conditions; its block reason is `EPIC_MERGE_GATE_BLOCKED`. The gate has
five allow conditions
which it evaluates in this order: a per-feature checkpoint with `epic_mode == true` and
`step9_status == "passed"`; an epic checkpoint whose `epic_merge_pr.ci_gate.conclusion` is
`success` with a matching `pr_number`; the parallel condition described next; the green-CI
standalone condition (issue #997), evaluated after the parallel condition and before the
authorization record; and a standalone merge authorization record, described after it. The parallel condition authorizes a per-item merge
when the parallel-orchestrator checkpoint has `route_id == "parallel"`, the target item's
`merge_status == "ci_green"`, and, when a PR number is named, it matches the item's `pr_number`.
Step 3 above is therefore permitted for a legitimate parallel merge; a missing, unreadable, or
invalid parallel checkpoint, a target item whose `merge_status` is not `ci_green`, or a PR number
that matches no item still fails closed with `EPIC_MERGE_GATE_BLOCKED`.

The green-CI condition (issue #997) lets a standalone run merge its own pull request after S9
step 7 of `.claude/skills/orchestrate/SKILL.md`: the command names the PR number, no epic or
parallel checkpoint records that number or the item worktree, the per-feature checkpoint carries
no `parallel_mode` or `parallel_slug` marker and records `step9_status == "passed"`,
`ci_gate.conclusion == "success"`, and a matching `pr_gate.pr_number`, and the live PR head
equals `ci_gate.head_sha` (and `--match-head-commit`, when passed). Its parallel exclusion is
best-effort: the `Parallel mode: true` marker is in the delegation prompt, not in a Bash payload,
so a parallel child whose PR number and worktree are not yet recorded by this checkpoint, and
which omits the `parallel_mode` key, is not excluded by the hook. A parallel child still never
merges its own pull request; that rule is enforced by the kickoff contract above.

The standalone authorization condition (issue #670) is the route for merging a pull request that
is not a parallel item and has no green S9 gate, such as a standalone fix that unblocks the run.
It is evaluated last and never overrides the other four. Writer procedure for the coordinating session:

1. Write the record into a top-level `standalone_merge_authorizations` array in the
   parallel-orchestrator checkpoint (`artifacts/orchestration/parallel-orchestrator-state.json`);
   the gate also reads the key from the per-feature and epic checkpoints.
2. Write one entry per authorized pull request, with these fields: `pr_number` (JSON integer),
   `pr_url` (ending in `/pull/<pr_number>`), `issue_num` (JSON integer), `branch_name`,
   `authorized_by`, `authorized_at` (ISO 8601 date-time), `session_id`, `basis` (at least 20
   characters), and optionally `run_slug`.
3. Set `session_id` to the session id of the coordinating session that will run the merge
   command. The gate compares it with the live hook envelope and denies on any difference, so a
   record written by another session or a previous run authorizes nothing.
4. Name the pull request explicitly in the merge command (`gh pr merge <PR> --merge`); a bare
   command never satisfies the standalone condition.

A blanket flag is actively rejected: a `standalone_merge_authorizations` value that names no
specific pull request (for example `true`) denies with
`STANDALONE_MERGE_AUTHORIZATION_NOT_PR_SPECIFIC`. Other denials carry
`STANDALONE_MERGE_AUTHORIZATION_ABSENT`, `STANDALONE_MERGE_AUTHORIZATION_PR_MISMATCH`, or
`STANDALONE_MERGE_AUTHORIZATION_MALFORMED` (naming the failing field) after the
`EPIC_MERGE_GATE_BLOCKED` token. The record is a policy-level, auditable declaration, not a
security control; see the Standalone-Merge-Authorization section of
`.claude/rules/orchestrator-state.md` for the full field rules and the disclosure.

Branch protection on `main` affects only the pacing of step 3, not its ownership: if `main`
requires branches to be up to date, an automated `gh pr update-branch` plus re-green cycle is
inserted between same-cohort merges, which serializes those merges in practice while remaining
unattended. When `main` uses a merge queue, the queue replaces that `gh pr update-branch` cycle:
step 3 enqueues each green pull request, the queue validates it against the latest `main`
together with the entries ahead of it, and step 3's confirmation polling waits for the merge.

**Resolution telemetry write (issue #1013).** When step 4 records `merge_status: merged` for an
item that is the later-merging item of a tolerated pair (an entry of the checkpoint's
`tolerated_overlaps` whose peer is already `merged` or `worktree_removed`), complete that entry's
`observed_resolution` object in the same checkpoint write. When a conflict was detected for the
pair, set `resolved_at` to the first `ci_green` confirmation that followed the detection,
`resolution_minutes` to the whole minutes between `conflict_detected_at` and `resolved_at`, and
`recorded_at`. When no conflict occurred, set `later_item`, `conflicted: false`,
`conflict_detected_at` and `resolved_at` to null, `resolution_minutes: 0`, and `recorded_at`.
Nothing reads `observed_resolution`; it is recorded for measurement only.

## Per-Item Merge-Conflict Handling

Remediation is child-owned and parent-initiated. The conflict is always between one item's own
branch and `origin/main`; there is no integration branch and therefore no fan-in conflict path on
this surface.

Additive index conflicts (issue #1248) and project-file conflicts (issue #643) are resolved by the
parent first; the numbered steps below are the escalation path.

- (a) On a conflicted `gh pr merge --merge`, or a `not_queued` merge confirmation whose
  `mergeable` value is `CONFLICTING`, the parent runs the two commands
  `git -C <worktree_path> fetch origin main` and
  `git -C <worktree_path> merge --no-commit origin/main`.
- (b) The parent first calls `mcp__drm-harness__resolve_additive_index_conflicts` with
  `workspace_root` set to `<worktree_path>` (issue #1248); the tool stages each purely additive
  index union and creates no commit. When no unmerged path remains
  (`git -C <worktree_path> diff --name-only --diff-filter=U` is empty), the parent skips the #643
  call and the three dotnet commands of step (c), commits with a message that lists the resolved
  index paths, and continues at step (d). When the tool is unavailable, today's procedure runs
  unchanged. Otherwise the parent then runs
  `pwsh -NoProfile -File .claude/lib/project-file-merge/Resolve-MergeableConflict.ps1 -Worktree <worktree_path>`
  and parses its single JSON object. A `result` of `escalate` makes the parent run
  `git -C <worktree_path> merge --abort`
  and continue with step 1 below, including `escalate_paths` in the Blocking finding.
- (c) On `resolved` the parent stages and commits the resolved paths with a message body listing
  every entry added from each side, every version choice, and the index paths that step (b)
  resolved, then runs the three commands
  `dotnet tool restore --tool-manifest <worktree_path>/.config/dotnet-tools.json`,
  `dotnet csharpier check <worktree_path>`, and
  `dotnet build <worktree_path>/<solution>`, each with path arguments rather than `cd` (forms: the Command-Text Restrictions table of the `execution-environment` brief).
  A failing check reverts with
  `git -C <worktree_path> reset --keep HEAD~1`
  and escalates with the tool output as the finding.
- (d) On success the parent pushes the item branch, records `mergeable_conflicts_resolved` on the
  item, sets `merge_status: pr_open`, regenerates `parallel-status.md`, and re-enters
  `## Per-Item Merge to Main (Merge-on-Green)` at the durable `gh pr checks` confirmation step.

After the issue #643 resolver escalates, the child applies the regenerate path of `## Merge-Conflict Remediation` in the orchestrate skill first, and only a fallback writes the synthetic Blocking finding and consumes an attempt.

1. On a conflicted `gh pr merge --merge`, or a `not_queued` merge confirmation whose `mergeable`
   value is `CONFLICTING`, the parent detects the failure and re-delegates that item's
   child orchestration, passing the conflict signal and the instruction to resolve against
   `origin/main`. The conflict capture and the finding write both belong to the child's
   `atomic-executor`, which works inside the item's own worktree, the only working tree holding the
   item's branch. It runs `git fetch origin main`, then `git merge --no-commit origin/main`, and on
   non-zero exit captures `git diff --name-only --diff-filter=U` for the conflicted-file list
   together with the raw conflict-marker content of each conflicted file. The child's
   `atomic-executor` then writes that evidence as a synthetic Blocking finding to the item's own
   `remediation-inputs.<timestamp>.md` in the item's active feature folder under
   `.dev/active/`, not to the run's parallel folder. Assigning both the capture and the
   finding write to the child's chain matches `.claude/skills/epic-orchestrate/SKILL.md`, whose
   equivalent capture and finding write also belong to the child's `atomic-executor`.
2. The parent re-delegates that item's child orchestration. The child processes the finding through
   its unmodified R1 through R5 remediation loop exactly as it processes any local Blocking
   finding. No new remediation loop is introduced by this procedure.
3. Drift cycles share the child's `remediation_loop.completed_attempts` count with its
   local-finding and CI-failure cycles, and the child halts after three completed attempts. The
   active cycle number is `completed_attempts + 1`, and a cycle without an applied candidate
   consumes no number.
4. Each remediated pass ends again at child DONE with the pull request open and CI green, after
   which the parent retries the merge per `## Per-Item Merge to Main (Merge-on-Green)`. During
   remediation the item's `merge_status` legitimately remains `pr_open` or `ci_green`: the
   `merge_status` enum is F3-owned, carries no conflict member, and is not extended by this
   feature.
5. On loop exhaustion, the parent records the terminal `merge_status: blocked_ci_loop_limit` for the
   item; the child's own checkpoint retains its precise blocked status. A blocked item is neither
   `merged` nor `worktree_removed`, so under the per-edge barrier defined in
   `## Cohort Barrier and Max-Concurrency Slot Filling` it holds back exactly its own conflicting
   later-cohort neighbours — and, transitively, the tail of its own conflict component. Every item
   outside that component, including every item of a later cohort that shares no conflict edge with
   it, remains eligible and continues to launch.

Boundary with F8: a merge conflict between two same-cohort items is evidence that the declared
blast radius under-reported, and this feature records the child's blocked or remediated outcome
only, leaving drift recording in `drift_events[]`, quiesce of admission, conflict recomputation
against the observed radius, and requeue of the later-started item to F8.

**Detection telemetry write (issue #1013).** When the item whose merge conflicted is the
later-merging item of a tolerated pair whose peer is already `merged` or `worktree_removed`, set
`later_item`, `conflicted: true`, and `conflict_detected_at` on that `tolerated_overlaps` entry's
`observed_resolution` object, unless they are already set. Attribution is non-exclusive: the one
conflict episode is recorded on every such tolerated pair. The resolution fields are written in
`## Per-Item Merge to Main (Merge-on-Green)`.

**Combined item remediation (issue #1013).** A combined item, whose checkpoint entry carries
`combined_issue_nums`, remediates as one unit: one child, one `remediation_loop`, and one pull
request. A combined item that fails review or CI is remediated within that one child and pull
request, never splits back into separate pull requests, and is merged, blocked, or removed as a
whole.

## Worktree Cleanup

After an item reaches `merge_status: merged` and that state is durably confirmed by
`gh pr view --json state,mergedAt,headRefOid`, the parent removes the item's worktree through
substep 1 of `### Run Closing` below, which takes the absolute path from
`git worktree list --porcelain` rather than from the relative `items[].worktree_path`. On
success it records `merge_status: worktree_removed` and `worktree_removed_at`, then regenerates
`.dev/parallel/<slug>/parallel-status.md`.

Mechanical gating of this command for parallel worktrees is delivered. Both halves have landed.
`.claude/hooks/enforce-parallel-worktree-removal-gate.ps1` exists and is registered in
`.claude/settings.json` on the `Bash` matcher; it authorizes a removal from the
parallel-orchestrator checkpoint and owns the block reason
`PARALLEL_WORKTREE_REMOVAL_BLOCKED`. `.claude/hooks/enforce-epic-worktree-removal-gate.ps1` is a
project-wide `PreToolUse` Bash-matcher hook registered alongside it whose block reason is
`EPIC_WORKTREE_REMOVAL_BLOCKED`; it now carries a second, parallel allow-branch, so it authorizes a
removal either from a matching epic checkpoint `features[]` record or from a parallel-orchestrator
checkpoint whose `route_id` is `parallel` and whose matching `items[].worktree_path` record has
`merge_status` in `{merged, worktree_removed}`. An unreadable checkpoint, an absent record, or a
non-authorizing `merge_status` still denies on both branches. The coordination matters because
`PreToolUse` denials are conjunctive: a new allow-hook alone could not have overridden the epic
gate's independent deny, which is why the epic gate itself had to gain the parallel branch.
The parallel-orchestrator-surface feature (F7) shipped no hook file and made no
`.claude/settings.json` change of its own. Both gates compare a recorded `worktree_path` to the
removal target through `Test-WorktreeRunRecordedPathMatchesTarget`, so a relative record is joined
to the main checkout root and to the root that holds the checkpoint (issue #995).

### Run Closing

Run Closing runs once per run, after every non-withdrawn item has `merge_status` of `merged` or
`worktree_removed` and before completion is reported (issue #995). It re-derives state from
`git worktree list --porcelain`, `git`, and `gh` rather than from the checkpoint, so it is safe to
repeat: a substep whose outcome already holds is skipped. The five substeps run in order.

1. **Item worktrees.** For each item whose `merge_status` is `merged`, take the absolute worktree
   path from `git worktree list --porcelain`, never from the relative `items[].worktree_path`. When
   that registration is locked, run `git worktree unlock <path>` only when the lock reason names
   the item's own agent; leave any other lock in place. Run `git worktree remove <path>` with no
   force flag. On success, set `merge_status: worktree_removed` and `worktree_removed_at`. On
   refusal, leave `merge_status: merged`, append a `completed_steps` entry naming the path and the
   refusal reason as a deferral, and continue with the next item.
2. **Final status.** Regenerate `.dev/parallel/<slug>/parallel-status.md` so it shows the
   closing state.
3. **Run documents.** Stage the run folder and the promoted lifecycle files created for this run by
   literal path only, in commands of the form
   `git add -- .dev/parallel/<slug>/parallel-status.md .dev/potential/promoted/<promoted-file>.md`
   and
   `git commit -m "docs(parallel): close run <slug>" -- .dev/parallel/<slug>/parallel-status.md .dev/potential/promoted/<promoted-file>.md`,
   in which every pathspec begins with `.dev/`. The one exception is agent memory (issue #1273): run the commit point sequence of `## Agent Memory Commit Points` in the `orchestrate` skill (`Invoke-AgentMemoryCommitCheck.ps1`) and add each listed path to both commands, as in `git add -- .claude/agent-memory/<agent>/<note>.md`; ignored mode records "ignored, nothing to commit" and continues, and a privacy finding or invalid configuration stages nothing and halts. The `artifacts/` tree is gitignored, so Run
   Closing never stages it. Never use
   `git add -A` or `git add .`, and never stage a `.dev/active/<item>/` folder: each item
   folder lands through that item's own pull request. Before pushing, require that
   `git diff --name-only origin/main...HEAD` lists only `docs/` paths and `.claude/agent-memory/` paths, the one other permitted tree; when it lists any other
   path, stop and report without forcing, rebasing, or splitting the branch. The coordinator holds
   no `artifacts/orchestration/orchestrator-state.json`, so the existing documentation-only
   exemptions apply to these commands. Push the branch. Before the delegation, refresh the PR
   context with `mcp__drm-harness__collect_pr_context` at the coordinator root with base `main`,
   then record the pr-author model selection in `artifacts/orchestration/parallel-orchestrator-state.json`:
   one `complexity_assessments[]` entry for the records phase and one `model_routing_receipts[]`
   entry of shape `{ agent, phase, complexity_band, fable_policy, table_model, clamped_from, model }`
   with `agent` `pr-author` and `model` resolved by `Resolve-DelegationModel -Agent pr-author` for
   the assessed band and the run's `fable_policy`. Delegate the pull request to `Agent(pr-author)`
   non-isolated, with exactly one `branch: parallel/<slug>-plan` line, no canonical issue-number
   line, and `model` equal to the receipt's `model`; the model-routing gate and the
   preimplementation gate read that receipt from the parallel checkpoint (issue #1182). pr-author
   opens the pull request with `gh pr create --head parallel/<slug>-plan --base main`. Never record
   the records pull request number in `items[]`, because the merge gate would then resolve the
   parallel target and skip its docs-only branch. Merge it with `gh pr merge <PR> --merge` naming
   the pull request number, and confirm the merge with the step 3 procedure of
   `## Per-Item Merge to Main (Merge-on-Green)`.
4. **Scratch worktrees.** After the merge of the run-document pull request is confirmed, run the
   `cleanup-merged-worktrees` report with
   `bash .claude/skills/cleanup-merged-worktrees/scripts/cleanup-worktrees.sh`. Run the same script
   with `--apply` only when every row the report marks delete-eligible is a worktree this run
   created: an item worktree, or a planner scratch worktree named in the run's manifest, kickoff,
   or checkpoint. Otherwise apply nothing and report each remaining scratch worktree as a deferral,
   because apply mode is repository-wide and can classify a concurrent session's clean,
   zero-commit worktree as merged. Add no hook allow for scratch worktrees.
5. **Report.** Report every deferral. The named deferral cases are LV1, an item worktree whose
   removal was refused after unlock because the item's harness process still holds it; LV2, a
   run-document pull request still open because the merge queue has not merged it or `origin/main`
   was absent when the merge gate evaluated it; and LV3, a residual deferral for a run-document pull
   request whose `Agent(pr-author)` delegation, or whose receipt Write, is still denied after the
   receipt is recorded: report the `PARALLEL_RECORDS_*` sub-code that the deny text names (for
   example `PARALLEL_RECORDS_RUN_NOT_CLOSED` or `PARALLEL_RECORDS_RECEIPT_INVALID`) and author the
   pull request manually. Each scratch worktree left in place is also a deferral.

## Documentation Maintenance Boundaries

`.dev/parallel/<slug>/parallel-status.md` is a generated projection of
`artifacts/orchestration/parallel-orchestrator-state.json`. It is regenerated in full, is never
hand-authored, and is never treated as an input. It is never the source of the cohort table and
never the source of the schedule: the run manifest and the checkpoint are authoritative. Generate it
from the template `.dev/templates/parallel/parallel-status.md`.

Header block fields: `parallel_slug`, `mode`, `max_concurrency`, `current_cohort`,
`recolor_generation`, `last_updated`.

Item table: one row per `items[]` entry, carrying `issue_num`, `feature_folder`, cohort index,
lifecycle `state`, `merge_status`, `pr_url`, `merge_commit_sha`, and the item's lifecycle
timestamps. The cohort column takes the place of the epic status document's wave column.

Cohort table: a projection of `cohorts[] { index, generation, item_keys[] }`, so a recolored
schedule stays traceable by `generation`.

Read-only projections of F3-owned arrays, rendered by this feature but never written by it: section
`## Conflict Edges` projects `conflict_edges[]`; section `## Mutations` projects `mutations[]`,
whose rows appear only once F6 populates that array; section `## Drift Events` projects
`drift_events[]`, which only F8 populates. An empty array renders an empty section rather than an
omitted one.

The projection's `## Mergeable Conflicts Resolved` heading renders
`items[].mergeable_conflicts_resolved`: for each entry the path, the `resolved_at` stamp, the
`merged_against` ref, the `merge_commit_sha`, the entries added from each side, and the version
resolutions. The same resolution is cited in three further places: the body of the resolution
commit message, the pull-request body, and an evidence artifact at
`.dev/parallel/<slug>/evidence/other/mergeable-conflicts.<yyyy-MM-ddTHH-mm>.md` carrying
`Timestamp`, `Command`, `EXIT_CODE`, and the script's JSON output verbatim.

The projection's `## Tolerated Overlaps` heading (issue #1013) renders `tolerated_overlaps[]`: one
row per entry with `a`, `b`, `reasons`, `cost`, `benefit`, and, from the entry's
`observed_resolution` object when present, `later_item`, `conflicted`, and `resolution_minutes`.
An entry without `observed_resolution` renders those three cells empty.

Regeneration boundaries — regenerate at each of the following, not only at final completion:

- Run kickoff, seeding the initial projection from the manifest and the seeded cohorts.
- Every item `state` or `merge_status` transition.
- Every cohort transition, meaning every `current_cohort` increment.
- Every `recolor_generation` increment.
- Every append to `mutations[]`.
- Every append to `drift_events[]`.
- Every append to an item's `mergeable_conflicts_resolved`.
- Every write of an `observed_resolution`.
- Run completion in `closed` mode, or run close in `open` mode.

Defining the `mutations[]` and `drift_events[]` appends as regeneration boundaries here means F6 and
F8 need no amendment to these projection rules.

## Parallel-Level Checkpoint

This section is consumption documentation only. The checkpoint schema is owned by F3, defined once
as prose invariants in `.claude/rules/parallel-orchestration.md`, and enforced by
`scripts/dev_tools/validate_parallel_orchestrator_state.py`. Consume that schema;
add no field to it that `.claude/rules/parallel-orchestration.md` does not declare,
and extend no enum in it. The declared optional item fields are `mergeable_conflicts_resolved`,
`preparation_status`, `plan_hash`, `base_commit`, and `band_source`, and the declared optional
top-level fields are `precedence[]` (`## Prepared-Item Admission (issue #1047)` of the rule) and
`model_routing_receipts[]` and `complexity_assessments[]` (`## Scope and Backward Compatibility` of
the rule, issue #1182).

Fields `parallel-orchestrator` writes to `artifacts/orchestration/parallel-orchestrator-state.json`:
`objective`, `route_id: "parallel"`, `parallel_slug`, `parallel_manifest_path`,
`parallel_status_doc_path`, `mode`, `max_concurrency`, `completed_steps`, `next_step`,
`last_updated`, `current_cohort`, `recolor_generation`, `cohorts[]`, `items[]` — each item entry
carrying `issue_num`, `feature_folder`, `state`, `blast_radius`, `worktree_path`, `branch_name`,
`pr_number`, `pr_url`, `merge_status`, `merge_commit_sha`, and the lifecycle timestamps — the
three receipt arrays `delegation_receipts[]`, `skill_receipts[]`, and `mcp_call_receipts[]`,
populated with the `parallel` route's required names from `config/orchestration-routing.json`, and,
at Run Closing, `model_routing_receipts[]` and `complexity_assessments[]` with the pr-author entries
of the records pull request (the optional tolerated keys declared in
`.claude/rules/parallel-orchestration.md`, issue #1182).

The `merge_status` enum has exactly eight members: `not_started`, `worktree_created`, `pr_open`,
`ci_green`, `merged`, `worktree_removed`, `blocked_drift`, and `blocked_ci_loop_limit`. An absent
`merge_status` is treated as `not_started`.

The transition chain this feature writes: `not_started` to `worktree_created` at the item's
delegation spawn; `worktree_created` to `pr_open` when the child reports its pull request open;
`pr_open` to `ci_green` on durable confirmation after child DONE; `ci_green` to `merged` when the
parent's merge succeeds; and `merged` to `worktree_removed` after gated removal.
`blocked_ci_loop_limit` is the mapped terminal for an exhausted remediation loop.

Never written by this feature: `blocked_drift`, which only F8 writes; `conflict_edges[]`, seeded by
`parallel-planner` and recomputed only by F8; `mutations[]`, which only F6 appends to; and
`drift_events[]`, which only F8 appends to. These are read for projection and for scheduling context
and are otherwise untouched.

The checkpoint is a cache of durable state, not the source of truth. Every recorded field is
re-derivable on resume from `git worktree list --porcelain` for worktree existence and path,
`git branch` for branch existence and name, and `gh pr view --json state,mergedAt,headRefOid` for
pull-request state, merge time, and merge commit. Where the checkpoint disagrees with those three
commands, the commands win and the checkpoint is rewritten from them.

Validate through `mcp__drm-harness__validate_orchestration_artifacts` with
`artifact_type: "parallel-orchestrator-state"`. At the completion gate, pass the
`require_complete` argument on that same MCP call; no repository-local Python
interpreter is required at a destination runtime.

## Completion Requirements

Completion is mode-dependent. Read `mode` from the manifest: it is `closed` or `open` and defaults
to `closed`.

In `closed` mode, `parallel-orchestrator` must not report completion until all of the following
hold:

1. Every non-withdrawn item has `merge_status` of `merged` or `worktree_removed`, each durably
   confirmed by `git` and `gh` rather than by an in-memory completion notification.
2. `.dev/parallel/<slug>/parallel-status.md` has been regenerated a final time and reflects
   the completed state.
3. The parallel checkpoint passes validation with `require_complete` for
   `artifact_type: "parallel-orchestrator-state"`.
4. Each item's acceptance criteria have been checked off in that item's own acceptance-criteria
   source files by that item's own run, per the `acceptance-criteria-tracking` skill.
   A CI-dependent criterion is checked off and pushed by that item's own run before its DONE, so
   the head the parent merges already contains the check-off; the parent never commits it.
5. `### Run Closing` (under `## Worktree Cleanup`) has run, and its run-document pull request is
   merged or reported as a deferral.

In `open` mode there is no automatic completion. The run is a standing queue and terminates only via
`/parallel-close`, which is owned by F6 and is neither specified nor shipped by this feature. Do not
synthesize a completion condition for an `open`-mode run.

No completion condition involves a run-level pull request. There is no final integration pull
request on this surface, so completion keys on the per-item terminal states above and on nothing
else. The Run Closing run-document pull request is a bookkeeping pull request that lands the run's
generated documents; it is not a run-level integration pull request and merges no item work.

## Nesting Depth

This chain runs three levels of subagents below the main session: the coordinator at depth 1, each per-item `orchestrator` at depth 2, and the specialists that orchestrator delegates to at depth 3. Only the depth-2 orchestrator needs the `Agent` tool below the coordinator; specialists do not delegate.

Requirement: Claude Code 2.1.219 or later, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` unset or at least 3, and the skill invoked from the main session. A run started inside a subagent or fork adds one layer, and a lower limit withholds the `Agent` tool from the per-item orchestrators.

Outcome when the depth is insufficient: an agent that starts without the `Agent` tool records `blocked_reason: "spawn_agent_unavailable"`, does no specialist work, and returns a line beginning `AGENT_TOOL_UNAVAILABLE`; a coordinator that receives that line from a child halts with the same reason instead of doing the child's work. The `enforce-epic-invocation-origin.ps1` hook also denies a chain delegation with `NESTING_DEPTH_INSUFFICIENT:` when the configured limit is below 3.

Fallback: when the depth cannot be raised, the main session itself launches each per-item `Agent(orchestrator)` with the same delegation prompt the coordinator would have sent, including `Preparation mode: true` on the preparation path, so each orchestrator runs at depth 1 and its specialists at depth 2.

## Mutation Protocol (F6)

A parallel run is mutable while it executes. Three slash commands mutate it, and each one appends
exactly one `mutations[]` entry to the parallel-orchestrator checkpoint on success:

- `/parallel-add <issue|potential-entry>` — `.claude/skills/parallel-add/SKILL.md`. Admits one new
  item: the item enters `proposed`, is prepared through a preparation-mode child
  `Agent(orchestrator)` run reusing the `route_id: preparation` contract unchanged, its conflict
  edges are computed against ALL items including in-flight ones, and the admission decision places
  it in the current cohort only when it conflicts with no member of that cohort, pinned or
  unstarted, and otherwise defers it and recolors the unstarted subgraph.
- `/parallel-remove <item> [--disposition detach|abandon]` —
  `.claude/skills/parallel-remove/SKILL.md`. Removes one item per the state-dependent behavior
  table: an unstarted item is withdrawn and the unstarted subgraph is recolored; an in-flight item
  requires an explicit disposition and is rejected without one; a merged item is rejected.
- `/parallel-close <parallel-slug>` — `.claude/skills/parallel-close/SKILL.md`. Terminates an
  `open`-mode run. Rejected while any item is `in_flight`.

Every mutation re-derives durable state (`git worktree list --porcelain`, `git branch`,
`gh pr view`) before it is applied, because the checkpoint is a cache of durable state and not the
source of truth. A rejected mutation appends no entry and changes no state.

The decision logic for all three commands runs through the bundled bash entry points, which need no
Python interpreter: `bash .claude/lib/bash/mutate-parallel-run.sh` for add, close, and requeue, and
`bash .claude/lib/bash/remove-parallel-item.sh` for remove. They decide; they never apply. Item
keys are integers (`items[].issue_num`) everywhere on this surface.

### Pinning invariant

**In-flight items are pinned. Scheduling is recomputed only over the not-yet-started subgraph, and
recoloring is a pure function of `(remaining subgraph, pinned set, pinned cohort indices)`.**

The recolor function takes the induced subgraph of unstarted items (states `proposed`, `admitted`,
`prepared`, `scheduled`), the pinned set (state `in_flight`), the current generation, and — as two
further scheduling inputs — `current_cohort` and `highest_pinned_cohort`, the highest
current-generation cohort index occupied by any pinned item. Both are derived from re-verified
durable state. Two inputs are required because the per-edge barrier does not confine in-flight items
to one index: an item starts as soon as its own conflicting prior-cohort neighbours are terminal, so
the pinned frontier can span several cohorts. It returns cohort assignments for unstarted items
ONLY: the returned mapping's key set equals the unstarted set exactly and contains no pinned key. A
pinned item is therefore absent from the result rather than reassigned, and that absence IS the
guarantee that a mutation never moves work already running.

**Pinned-barrier offset.** The returned indices are ABSOLUTE checkpoint cohort indices at or above
`current_cohort`, and strictly above `highest_pinned_cohort` whenever any conflict edge joins an
unstarted item to a pinned item. When no such edge exists the lowest returned index equals
`current_cohort` exactly, so unstarted items may share the running cohort and `max_concurrency` slot
filling is preserved. Shifting above the highest pinned index — rather than above `current_cohort`
alone — is what keeps a deferred candidate off the index of any pinned item it conflicts with when
the pinned frontier spans more than one cohort. The offset is a single uniform shift applied to
every color class, so F2's distinct color classes remain distinct cohort indices and independence
within the unstarted set is preserved exactly. When every pinned item sits at `current_cohort` the
two inputs coincide and the offset is identical to the earlier single-frontier rule.

Write the returned indices VERBATIM into `cohorts[].index`; never re-base them to zero. `cohorts[]`
carries exactly ONE current-generation entry per index, so returned keys landing on index
`current_cohort` JOIN the pinned members of that one entry instead of forming a second entry with
the same index, which F3 invariant 13 rejects.

Coloring is delegated in full to the Welsh-Powell entry point
`bash .claude/lib/bash/compute-cohorts.sh --keys "<k1> ..." --edges "<a>:<b> ..."`, the
destination-runtime port of `compute_cohorts` in
`scripts/dev_tools/parallel_cohort_computation.py`, which remains the repository authority and the
parity reference. No part of the coloring, the vertex ordering, or
the tie-break is reimplemented by the mutation engine, and the offset is applied entirely inside the
mutation engine's own recolor function.

**Two design corrections (spec 1.2).** Admission previously checked only the `in_flight` subset, but
`max_concurrency` caps simultaneously in-flight items independently of cohort size and refills each
freed slot from the same current cohort — see
`## Cohort Barrier and Max-Concurrency Slot Filling` — so the current cohort durably holds
not-yet-launched `scheduled` members that a candidate can contend with. Recoloring previously
dropped the candidate-to-pinned edges together with the pinned vertices, which discarded the pinned
CONSTRAINT as well as the pinned VERTICES and returned a deferred candidate to the current cohort,
undoing the deferral.

**Third design correction (per-edge barrier).** The offset previously shifted to
`current_cohort + 1`, which was sound only while the documented barrier was global and every pinned
item therefore sat at `current_cohort`. Under the per-edge barrier the pinned frontier can span
several indices, so the offset now shifts above `highest_pinned_cohort`. Where the frontier is a
single index the two expressions agree, so no reachable earlier recoloring changed.

### Recompute boundary

`recolor_generation` increments by exactly one on a recompute and is stamped unchanged on every
other operation. The boundary is normative:

Operations that RECOMPUTE (`recolor_generation` increments by exactly one):

1. **Deferred add** — the candidate conflicts with a member of the current cohort — pinned or
   not-yet-launched — so the unstarted subgraph, including the new item, is recolored.
2. **Remove of an unstarted item** — the vertex is dropped and the remaining unstarted subgraph is
   recolored.
3. **Drift-induced requeue** — the later-started item of a newly conflicting pair is halted and
   requeued into a future cohort.

Operations that DO NOT recompute (generation stamped unchanged):

1. **Admission into the current cohort with no conflict against any current-cohort member** — no
   cohort assignment changes.
2. **`detach`** — the detached item was pinned and was never a vertex of the unstarted subgraph, so
   its departure cannot change the induced subgraph.
3. **`abandon`** — same rationale as `detach`. An unstarted item previously deferred because of a
   conflict with the now-abandoned item keeps its deferred cohort assignment: the assignment remains
   valid and is at most conservative, and no opportunistic recompute is performed. This keeps
   generation accounting minimal and deterministic.
4. **`close`** — run termination changes no cohort assignment.

A non-recompute operation still appends exactly one `mutations[]` entry, stamping the current,
unchanged `recolor_generation`. A sequence of N operations from generation `g` therefore ends at
exactly `g` plus the number of recompute operations.

### Per-op mutation-log entry contents

| Op case | `op` | `item_key` | `prior_state` | `new_state` | `disposition` | `recolor_generation` |
| --- | --- | --- | --- | --- | --- | --- |
| Add, no-conflict admit | `add` | item key | null | `scheduled` | null | `g` (unchanged) |
| Add, deferred | `add` | item key | null | `scheduled` | null | `g` + 1 |
| Remove, unstarted | `remove` | item key | prior state (`proposed`/`admitted`/`prepared`/`scheduled`) | `withdrawn` | null | `g` + 1 |
| Remove, `detach` | `remove` | item key | `in_flight` | `withdrawn` | `detach` | `g` (unchanged) |
| Remove, `abandon` | `remove` | item key | `in_flight` | `withdrawn` | `abandon` | `g` (unchanged) |
| Close | `close` | null (run-scoped) | null | null | null | `g` (unchanged) |
| Drift-induced requeue | `requeue` | item key | `in_flight` | `blocked` | null | `g` + 1 |

`prior_state` is null on BOTH add rows. The accompanying `prepared` -> `scheduled` transition is not
lost and is not recorded in the mutation entry: it is recorded as an item-state update in `items[]`
with the checkpoint's lifecycle timestamps, the same mechanism that records
`proposed` -> `admitted` -> `prepared` during preparation. `new_state` is null for `close` only, and
`item_key` is null for `close` only. `disposition` is non-null only on a `remove` entry whose
`prior_state` is `in_flight`. Every `at` timestamp is supplied by the caller through `--at`; an
entry point reads the clock only when `--at` is omitted, and then stamps the current UTC minute. No
field and no enum member is added to `mutations[]`; the nine
parallel enums of `.claude/rules/parallel-orchestration.md` are consumed, never extended.

Retrospective validation of the log is the helper
`scripts/dev_tools/_parallel_orchestrator_state_mutations.py`, wired into
`scripts/dev_tools/validate_parallel_orchestrator_state.py`. It requires every entry to carry all
seven fields and no eighth, and requires `recolor_generation` to be monotonically non-decreasing in
append order, which is what makes a lost update detectable after the fact.

### Mode-dependent completion semantics

- **`closed` mode (the default).** The completion gate fires when every non-withdrawn item is
  `merged` or `worktree_removed`, evaluated over per-item `merge_status`. Mid-execution mutation
  remains permitted. The predicate is `is_closed_mode_complete` in the mutation engine.
- **`open` mode.** The run NEVER auto-completes. It is a standing queue and terminates only via
  `/parallel-close`. The close record is the run's final mutation; nothing may be appended to
  `mutations[]` after it. Do not synthesize a completion condition for an `open`-mode run.

A withdrawn item is exempt from the predicate in both modes: it left the run before reaching a merge
outcome, so requiring a terminal merge status of it would make every run that dropped an item
permanently incompletable. This is also why `detach` records `withdrawn` — the run does not wait for
a detached item.

### Abandon confirmation-marker contract

The `abandon` disposition is destructive: it closes the item's pull request and removes its
worktree. Both side effects run through ONE deterministic invocation of the bundled bash entry
point `.claude/lib/bash/abandon-parallel-item.sh`, documented in full in
`.claude/skills/parallel-remove/SKILL.md`. Executing the abandon disposition through ad hoc `gh` or
`git` commands is prohibited, because an ad hoc command is not matchable and would bypass the
confirmation contract.

The contract is enforced by the PreToolUse hook
`.claude/hooks/enforce-parallel-abandon-gate.ps1` on the `Bash` matcher:

- A Bash command carrying the abandon disposition token MUST also carry the explicit confirmation
  marker `--confirm-abandon` in the SAME command.
- Without the marker, the command is DENIED with a deny reason prefixed
  `PARALLEL_ABANDON_BLOCKED`.
- With the marker, the command is allowed.
- A command carrying no abandon disposition token is out of scope and is allowed unchanged.

When the gate denies a command, add the confirmation marker deliberately. Do not reformulate the
command to evade the match: that defeats the only mechanism protecting a destructive operation.

### Drift-requeue append contract

Radius drift detection consumes this protocol rather than reimplementing it. When drift halts the
later-started item of a newly conflicting pair, the requeue is recorded through the `requeue-entry`
subcommand of the bundled entry point and the recolor through its `recolor` subcommand:

```bash
bash .claude/lib/bash/mutate-parallel-run.sh requeue-entry --item <key> --generation <g> --at <timestamp>
```

- Item state becomes `blocked` and per-item `merge_status` becomes `blocked_drift`.
- Exactly one `mutations[]` entry is appended with `op: requeue`, `prior_state: in_flight`,
  `new_state: blocked`, `disposition: null`, and `recolor_generation` equal to `g` + 1 — the requeue
  is a recompute.
- The recolor runs over the unstarted subgraph only, so no other in-flight item moves. Run it as:

  ```bash
  bash .claude/lib/bash/mutate-parallel-run.sh recolor --unstarted "<k> ..." --edges "<a>:<b> ..." --pinned "<k> ..." --generation <g> --current-cohort <c> --highest-pinned-cohort <h>
  ```

  where `--current-cohort` and `--highest-pinned-cohort` are both required.
  `--highest-pinned-cohort` is derived from re-verified durable state: the highest
  current-generation cohort index occupied by any in-flight item.

The drift event itself is recorded in `drift_events[]`, which this protocol does not write. See
`## Radius Drift Detection (F8)`.

## Enforcement Hooks (F7)

Three hooks enforce this surface mechanically: two new, one an additive extension of an existing epic
hook. All three fail closed — once a call is in scope, every unresolvable condition (missing or
malformed checkpoint, unresolvable target item, missing `items[]` record, missing `merge_status`)
denies. Out-of-scope calls allow without reading the checkpoint.

**Layer 1, per-call deterrent.** `.claude/hooks/enforce-parallel-cohort-barrier.ps1`, a `PreToolUse`
hook on the `Agent` matcher. It activates only when `subagent_type` is `orchestrator` and the
serialized delegation prompt carries the marker `Parallel mode: true` (emitted per
`## Parallel-Mode Kickoff Parameter`). It then resolves the target from the
`.dev/active/<folder>` token in the prompt matched against `items[].feature_folder`, reads
`artifacts/orchestration/parallel-orchestrator-state.json`, projects cohorts to the rows whose
`generation` equals `recolor_generation`, and denies with a reason prefixed
`PARALLEL_COHORT_BARRIER_BLOCKED` unless every `conflict_edges[]` neighbour in a strictly prior
current-generation cohort has `merge_status` of `merged` or `worktree_removed`. `ci_green` does not
satisfy the barrier. Same-cohort and later-cohort neighbours do not block Layer 1.

**Layer 2, retrospective backstop.** `validate_cohort_barrier_ordering` in
`scripts/dev_tools/_parallel_orchestrator_state_cohort_barrier.py`, invoked from
`validate_parallel_orchestrator_state_text` and reached at `parallel-orchestrator` `SubagentStop` time
by the `.claude/settings.json` matcher that runs `.claude/hooks/validate-orchestrator-output.ps1` with
`-ArtifactType parallel-orchestrator-state`. It appends exactly one message per violated edge, in the
form `PARALLEL_COHORT_BARRIER_VIOLATION: <a> ran concurrently with conflicting <b>`. The check is
key-gated on `conflict_edges` and `cohorts`, so a checkpoint lacking either key yields zero errors,
and it adds no checkpoint fields.

**Why both layers are required.** A `PreToolUse` hook fires once per tool call with no cross-call or
conversation-state visibility, so it cannot see the rest of a batch of concurrent `Agent` calls and
cannot reject the batch as a whole. The retrospective validator does see the recorded batch, but only
after those calls executed. Layer 1 deters the individual out-of-order launch; Layer 2 detects the
concurrent batch Layer 1 structurally cannot. Removing either layer reopens the gap, so neither
substitutes for the other and neither substitutes for the procedure in
`## Cohort Barrier and Max-Concurrency Slot Filling`.

**Worktree removal gate.** `.claude/hooks/enforce-parallel-worktree-removal-gate.ps1`, a `PreToolUse`
hook on the `Bash` matcher, intercepts `git worktree remove` and matches the normalized target path
against `items[].worktree_path`. Removal is allowed only when that item's `merge_status` is `merged`
or `worktree_removed`; anything else — including an unreadable checkpoint or no matching record —
denies with a reason prefixed `PARALLEL_WORKTREE_REMOVAL_BLOCKED`. Commands that are not
`git worktree remove` always allow. This is the mechanical counterpart to `## Worktree Cleanup`.
`.claude/hooks/enforce-epic-worktree-removal-gate.ps1` fires on the same command and now carries a
matching parallel allow-branch keyed on the same checkpoint, so both gates must allow for a removal
to proceed. Both gates also carry a planner allow branch (issue #1161), evaluated before the
manifest branch, that allows removing an epic-planner preparation worktree recorded by branch in
`planner_worktrees` of `artifacts/orchestration/epic-planner-state.json` when it is eligible, not
in use, clean, and pushed; it reads no parallel-planner checkpoint.

**Invocation-origin extension.** `.claude/hooks/enforce-epic-invocation-origin.ps1` was extended
additively so `$script:GatedSubagentTypes` lists `epic-planner`, `epic-orchestrator`,
`parallel-planner`, and `parallel-orchestrator`. An `Agent(parallel-planner)` or
`Agent(parallel-orchestrator)` call whose caller `agent_type` is `orchestrator` is denied with a
reason prefixed `PARALLEL_INVOCATION_ORIGIN_BLOCKED`, because both parallel personas delegate to
`Agent(orchestrator)` and an orchestrator-originated invocation would nest `orchestrator` inside its
own delegation chain; invoke either persona from the main session instead. Main-thread invocations
(absent or blank caller `agent_type`) and non-orchestrator callers continue to allow. Epic behaviour
is unchanged: the `EPIC_INVOCATION_ORIGIN_BLOCKED` reason string is byte-identical for epic targets.

## Radius Drift Detection (F8)

### Radius Drift Detection and Drift Gate

An in-flight item whose actual diff escapes its declared `blast_radius.paths` invalidates the
concurrency guarantee for every item running beside it, which is the dominant failure mode of this
surface and the compensating control for heuristically derived radii. Detection is the
execution-time half of a paired mitigation: F1's plan-time coverage validation bounds
under-reporting when the radius is derived, and this procedure bounds it while the item runs.
Neither half eliminates the risk. Nothing in this section re-derives F1's matcher or F1's
contention relation; both are imported by the implementation.

#### Seven-Step Procedure

1. Compare the observed changed-path list against the item's declared `blast_radius.paths`.
2. On escape, record one `drift_events[]` entry and raise a synthetic Blocking finding in the
   child's own `remediation-inputs.<yyyy-MM-ddTHH-mm>.md`.
3. Quiesce: suspend admission of new items into the current cohort.
4. Recompute conflicts using the observed radius in place of the drifting item's declared radius.
5. If the escape newly conflicts with a concurrently in-flight item, halt the later-started item of
   that pair, record `merge_status: blocked_drift` with item `state: blocked`, and requeue it into a
   future cohort.
6. The child's existing R1 through R5 remediation loop processes the finding unmodified.
7. **Resolve the recorded drift.** Actor: the `parallel-orchestrator`. Trigger: the consuming
   remediation cycle exiting with `blocking_count == 0`. The parent then performs exactly one of two
   writes to the item's `items[].blast_radius`. Either it re-records the radius from the
   post-remediation diff — the library-built value the detecting invocation already emitted as the
   `observed_radius` payload key, carrying `source: observed` and a `computed_at` that must be
   strictly later than the event's `at` — or, when remediation widened the declared radius instead of
   narrowing the diff, it extends `blast_radius.paths` so every `escaped_paths` entry of the latest
   event is covered. The radius is never hand-constructed; it is the value the command line emitted,
   so the module and shared-surface levels are resolved by F1's library. **No other write clears the
   derived unresolved state**: appending an event cannot, because the action enum has no `resolved`
   member and a zero-escape event is rejected, and changing `merge_status` or item `state` cannot,
   because the derivation reads only `blast_radius`.

Deferral of admission into a **future** cohort remains allowed during quiesce; only admission into
the current cohort is suspended.

#### Child-Side Evaluation Point

Detection is evaluated at each child's pre-feature-review commit: the moment inside the child
orchestrator's Pre-Feature-Review Commit step between the successful commit and the `feature-review`
delegation. Evaluating after the commit is what makes the observed diff complete; evaluating before
the delegation is what lets the synthetic finding reach the same review pass.

The evaluation is active only for a child whose delegation prompt carries the `Parallel mode: true`
marker emitted by `## Parallel-Mode Kickoff Parameter`. A child running outside a parallel run
carries no such marker, evaluates no drift, and is unaffected.

#### CLI Invocation

Detection logic is pure and lives in `.claude/lib/parallel-drift/ParallelDrift.psm1` (escape
detection, `drift_events[]` construction, and conflict recomputation) and
`.claude/lib/parallel-drift/ParallelDriftHalt.psm1` (halt selection). The first calls the bundled
blast-radius library under `.claude/lib/blast-radius/` rather than re-deriving it. All I/O is confined
to the destination-runtime entry point `.claude/lib/parallel-drift/Invoke-ParallelDriftDetection.ps1`,
which needs PowerShell 7 and no Python interpreter, invoked as:

```
pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-drift/Invoke-ParallelDriftDetection.ps1 \
  -ItemKey <issue_num> \
  [-CheckpointPath artifacts/orchestration/parallel-orchestrator-state.json] \
  [-ConfigPath config/blast-radius.json] \
  [-At <yyyy-MM-ddTHH-mm>] [-ComputedAt <yyyy-MM-ddTHH-mm>] \
  <CHANGED_PATH>...
```

The Python modules `scripts/dev_tools/parallel_drift_detection.py` and
`scripts/dev_tools/parallel_drift_halt.py`, with their thin wrapper
`scripts/dev_tools/parallel_drift_detection_cli.py`, remain the repository authority and the parity
reference; the shared corpus under `tests/fixtures/parallel_drift/` binds the two, and the Python
modules are not invoked on the destination-runtime path.

Argument surface: `-ItemKey` is the only required argument and is the item's `issue_num`;
`-CheckpointPath` and `-ConfigPath` default to the two paths shown and resolve against the caller's
working directory; `-At` is the timestamp recorded on the `drift_events[]` entry and `-ComputedAt` the
timestamp recorded on the observed radius, each defaulting at the I/O boundary so the pure functions
never read a clock; and the changed paths are positional and variadic. No parameter is mandatory, so
a missing `-ItemKey` exits `2` instead of prompting. An empty changed-path list is legal and yields
`no_escape`.

The changed-path list is an argument, not something the module derives: the caller produces it with
`git diff --name-only <merge-base(origin/main, HEAD)> HEAD` at the child's pre-review commit, and
the module executes no git command of its own. Merge-base semantics matter — comparing against the
merge base rather than against the current `origin/main` tip keeps a concurrently merged peer item's
files from appearing as spurious drift. A rename lists both the old and the new path, and both must
be covered, which is the fail-closed direction.

Stdout carries exactly one JSON object; errors go to stderr only, so stdout is unconditionally
parseable:

```json
{
  "result": "no_escape | no_new_conflict | halt_required",
  "item_key": 0,
  "at": "",
  "computed_at": "",
  "escaped_paths": [],
  "newly_conflicting_pairs": [],
  "halted_item_keys": [],
  "drift_event": null,
  "observed_radius": null
}
```

`result` is the verdict: `no_escape` means the diff stayed inside the declared radius;
`no_new_conflict` means paths escaped but the observed radius introduced no contention, so nothing
is halted; `halt_required` means at least one pair newly conflicts and `halted_item_keys` names the
later-started item of each. `newly_conflicting_pairs` holds ascending canonical `[a, b]` item-key
pairs, the same edge identity `conflict_edges[]` records, so a recomputed pair is comparable with a
recorded one without normalization. `drift_event` is `null` exactly when `result` is `no_escape`,
because an event with zero
escaped paths is not a drift event. `observed_radius` is the serialized observed `blast_radius` the
parent writes back in step 7 of `#### Seven-Step Procedure`: it carries the six invariant-9 keys with
`source: observed`, is built by F1's library rather than by hand, and is `null` exactly when `result`
is `no_escape`, on the same precondition as `drift_event`. Exit status is `0` on success, `1` on
missing or malformed input (one stderr line prefixed "parallel drift detection failed: "), and `2`
on a usage error, such as a missing or non-integer `-ItemKey` or an unrecognized parameter.

#### Synthetic Blocking Finding

The finding is written to `.dev/active/<child-slug>/remediation-inputs.<yyyy-MM-ddTHH-mm>.md`
— the flat form directly in the item's own active feature-folder root, matching the existing
merge-conflict finding precedent rather than any folder-per-cycle variant.

It is written by `parallel-orchestrator`, which detects the escape and owns the checkpoint, reaching
the child's checkout through the item's recorded `items[].worktree_path`. That field is optional in
the schema and may be null; an absent value means the finding cannot be written, which the drift
gate treats as unwritten.

The file must contain the literal line `- Severity: Blocking`, matched case-sensitively by the child
orchestrator's post-review outcome evaluation, together with the escaped paths, the declared
patterns, and the required action.

#### Halt the Later-Started Item

The later-started item of a newly conflicting pair is halted, and **the drifting item is never the
one halted**. Halting the drifting item is not an option: it must not be implemented, and it must not
be offered as a configuration. The prohibition is unconditional and holds even when the drifting item
is the later starter by either tie-break. Two reasons make it necessary: the drifting item's work is
already broader than planned and is more expensive to unwind, and the drifting item is mid-remediation
on its own R1 through R5 loop for the drift finding, so halting it would deadlock the very remediation
that resolves the drift.

The exclusion is applied **at the call site, before the later-started comparator runs**:
`Get-ParallelDriftHaltedItemKey` in `.claude/lib/parallel-drift/ParallelDriftHalt.psm1` (the port of
`halted_item_keys` in `scripts/dev_tools/parallel_drift_detection_cli.py`) drops the drifting key from
each pair's candidate list, then halts the single remaining candidate, or applies the comparator when
two remain. Because a recomputed pair holds two distinct canonical keys, the candidate list is always
one or two entries and can never be empty. It remains true, and remains a real structural guarantee,
that the selection function itself receives only the two start markers and no drift information at
all, so a caller cannot invert the comparator; the exclusion lives one level up because that is where
the drifting key is known.

Selection among two candidates is `argmax` over `(start_unknown, worktree_created_at, item_key)`, where
`worktree_created_at` is the adopted start-of-execution marker and `item_key` is the integer
`issue_num`. The three tie-breaks:

- Equal timestamps — the normal case for a same-minute cohort fan-out — deem the larger `issue_num`
  later-started, so the smaller key survives, consistent with the ascending-item-key determinism
  convention used in `## Cohort Barrier and Max-Concurrency Slot Filling`.
- A start timestamp present on exactly one item makes that timestamped item earlier-started, so the
  item of unknown start is halted.
- Both timestamps absent falls through to the item-key tie-break.

Identical inputs produce identical halt decisions; every timestamp is a function input and no clock
is read inside the pure functions.

#### Quiesce Is Derived State

Quiesce is derived, never stored. Admission into the current cohort is suspended while
`has_unresolved_drift(events, items)` returns `True`. **No quiesce field is written anywhere** — not
to the checkpoint, not to the manifest, not to the status document. Deriving quiesce from the event
log and the item records makes it self-clearing on resolution and keeps the F3-owned checkpoint
contract untouched, consistent with `## Parallel-Level Checkpoint`. That exported predicate is the
single seam F6's admission control consults.

#### Requeue Through the Single Recolor Seam

The requeue passes through exactly one seam, `request_requeue_via_recolor`, which **requests** the
mutation and never performs one. No second recolor implementation exists in this feature: the seam
contains no coloring, no cohort assignment, and no graph logic. F6 owns the recolor engine that pins
in-flight items, recolors the unstarted subgraph, and writes the checkpoint.

The requested intent is:

- the joint item write `merge_status: blocked_drift` **and** item `state: blocked`. Both are
  required together: the schema requires a `blocked_drift` merge status to accompany item state
  `blocked`, so writing the merge status alone produces a checkpoint that fails validation;
- exactly one `mutations[]` entry
  `{op: "requeue", item_key, at, prior_state: "in_flight", new_state: "blocked", disposition: null,
  recolor_generation: <prior + 1>}`;
- `recolor_generation` incremented by exactly one.

`new_state` is the item-state value `blocked`, **not** `blocked_drift`. `mutations[].new_state` is
validated against the item-state enum, and `blocked_drift` is a `merge_status`, so it would be
rejected in that slot. `disposition` is null because a non-null disposition is permitted only on a
`remove` entry whose `prior_state` is `in_flight`.

#### Drift-Event Recording (A8)

Exactly one `drift_events[]` entry is appended per drift occurrence, carrying the strongest action
taken. `halted_later_started_item` subsumes `raised_blocking_finding`, so an occurrence that halted a
later-started item records that one event and does **not** additionally record a
`raised_blocking_finding` event for the same occurrence. The entry shape is the six F3-owned fields
`{item_key, declared, observed, escaped_paths, at, action}`; `escaped_paths` is non-empty by
definition. `drift_events[]` is append-only, and each append is a regeneration boundary for the
status document per `## Documentation Maintenance Boundaries`.

#### Two-Layer Drift Gate

A child's transition to review, and the item's progression toward merge, are gated while an
unresolved drift event exists for that item. The gate is implemented at both enforcement layers,
because a `PreToolUse` hook fires per call with no cross-call state visibility and can be bypassed.

- **Layer 1 — per-call deterrent.** `.claude/hooks/enforce-parallel-drift-gate.ps1`, registered on
  the `PreToolUse` `Agent` matcher. It fires only when `subagent_type == "feature-review"` and the
  prompt carries the `Parallel mode: true` marker, resolves the target item by scanning the prompt
  for a `.dev/active/<basename>` path token, reads
  `artifacts/orchestration/parallel-orchestrator-state.json`, and denies with
  `PARALLEL_DRIFT_GATE_BLOCKED` while the item's latest drift event is unresolved **and** its
  synthetic finding has not been written. Requiring both conditions is what keeps the R4 review of
  the remediation loop from being deadlocked: resolution itself requires a review, so once the
  finding file exists, review proceeds. Allowed outright: a non-`feature-review` target, a prompt
  without the marker, and a resolved or never-drifted item. Denied fail-closed: a missing or
  unreadable checkpoint, an unresolvable target item, and an unreadable drift-event log. The hook
  performs presence gating only — checkpoint-state reads plus one finding-file existence check. It
  runs no git command and no path-glob matching, so all path-matching semantics stay in the single
  Python implementation.
- **Layer 2 — retrospective backstop.** A key-gated invariant in
  `scripts/dev_tools/validate_parallel_orchestrator_state.py`, implemented in the helper
  `scripts/dev_tools/_parallel_orchestrator_state_drift.py`. It emits one
  `PARALLEL_DRIFT_GATE_VIOLATION:` error per item whose latest drift event is unresolved while its
  `merge_status` is in `{pr_open, ci_green, merged, worktree_removed}`. It is additive: a checkpoint
  with no `drift_events` key produces zero new errors. An item resting at `blocked_drift` produces no
  error, which is what makes the gate compatible with the state the halt path writes.

The Layer-1 finding-presence check is narrowed to the **current** drift event. A matched
`remediation-inputs.<yyyy-MM-ddTHH-mm>.md` file opens the gate only when the timestamp embedded in
its name is ordinally greater than or equal to the item's latest drift event's `at`; a finding
written by an earlier, unrelated remediation cycle is therefore ignored and does not open the gate
for drifted, unsurfaced work. The check remains **presence gating only**: the timestamp is taken
with a fixed-offset substring of the directory entry's name and compared ordinally, and the hook
performs no path-glob match, no git command, and no read of any file's content. A name whose
embedded substring is absent or not canonically formatted, and a latest-event `at` that is itself
not canonically formatted, both leave the gate closed, so an unreadable timestamp on either side
denies rather than allows. The canonical `yyyy-MM-ddTHH-mm` shape is required on both sides of every
timestamp comparison the gate makes, in both runtimes: an ungated ordinal comparison fails open,
because `-` sorts below `:` and a colon-bearing value therefore compares greater than a
hyphen-bearing value naming the same instant.

#### Resolution Semantics

This is the least obvious part of the feature and is stated here in full. `drift_events[].action` has
exactly two members, `raised_blocking_finding` and `halted_later_started_item`, and there is **no
`resolved` member**. `escaped_paths` must be non-empty, so a clean re-evaluation cannot be recorded
as a drift event at all. Resolution is therefore **derived** from fields that already exist, and this
feature adds no schema field and extends no enum.

The latest event for an item key is the one with the greatest `at`, ties broken by append order so
the later-appended record wins. A latest event for item K is **unresolved** unless at least one
disjunct holds against K's currently recorded `blast_radius`:

- **(a) Radius widened to cover the escape.** Every `escaped_paths` entry of K's latest event is
  subsumed by the item's current `blast_radius.paths` under F1's corrected path-subsumption
  predicate, which honours exact match, listed-directory prefix, and glob match symmetrically with
  the contention relation.
- **(b) Radius re-recorded from a later observed diff.** The item's `blast_radius.source` is
  `observed` **and** its `blast_radius.computed_at` is strictly later than the event's `at`. This
  covers remediation that narrowed the diff instead of widening the radius.

The derivation is **fail-closed**: absent an affirmative parent write, neither disjunct holds, drift
stays unresolved, and the gate keeps denying. A malformed event log is likewise reported as
unresolved.

Each disjunct has a named producer, so the gate has a release path and nothing deadlocks. The
producer is step 7 of `#### Seven-Step Procedure`: the `parallel-orchestrator` performs one of the two
writes when the consuming remediation cycle exits with `blocking_count == 0`. Non-deadlock is
therefore a consequence of that named producer rather than a property asserted without one. For
disjunct (b) the value written is not hand-constructed: the command line emits it as the
`observed_radius` key of its stdout payload, documented under `#### CLI Invocation`, and the parent
applies that library-built value verbatim with a `computed_at` strictly later than the event's `at`.
For disjunct (a) the parent extends `blast_radius.paths` to cover every escaped path. The R1 through
R5 loop that drives the remediation preceding either write is **reused
unmodified**: `atomic-planner` plans the resolution, `atomic-executor` performs preflight then
resolves, `feature-review` re-audits, and the loop exits on zero blocking findings. No new
remediation loop is authored, no line of the existing loop is modified, and the shared
`remediation_loop.completed_attempts` count applies, with the halt after three completed attempts. `.claude/skills/orchestrate/SKILL.md` is not modified by this
feature.

#### Layer-1 Narrowing — a Documented Limitation

The Layer-1 PowerShell hook implements only disjunct **(b)**. Disjunct (a) requires F1's glob
matcher, and duplicating that matcher in PowerShell would create exactly the divergent-matcher
failure this feature exists to prevent, so the hook omits it and evaluates the ordinal
`computed_at > at` comparison alone.

The hook is therefore strictly more conservative than the Python derivation: omitting disjunct (a)
can only report unresolved where Python reports resolved. The direction of the narrowing is
**deny-only**, never allow-only, and the finding-file allowance above keeps that conservatism from
deadlocking review. Python remains the single authority on resolution, and a cross-runtime seam test
in `tests/scripts/claude-hooks/enforce-parallel-drift-gate-helpers.Tests.ps1` runs both runtimes
over one shared checkpoint-state table and fails when they diverge. This is a real limitation,
recorded here rather than omitted.

Recovery action for a spurious Layer-1 deny — one the operator can always take: re-record the item's
`blast_radius` from the later observed diff, which satisfies both runtimes because it is disjunct
(b), the one disjunct the hook evaluates.
