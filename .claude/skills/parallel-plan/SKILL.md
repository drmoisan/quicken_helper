---
name: parallel-plan
description: Prepare a set of thematically unrelated items for concurrent execution before any execution begins - item intake over issue numbers and potential-entry paths, concurrent preparation-mode child orchestrator delegations, blast-radius computation and V1-V3 validation, cohort seeding with a recomputation-parity check, run-manifest and planner-checkpoint authoring, and the parallel-orchestrator kickoff artifact.
argument-hint: "[items: issue numbers and/or potential-entry paths] [--after <later>:<earlier> [--reason <text>] ...]"
context: fork
agent: parallel-planner
---

# Parallel Plan Skill

A user invocation (`/parallel-plan <slug> <item> [<item> ...]`) forks the `parallel-planner` agent
with this procedure in context. The run slug and item list for this run are:

$ARGUMENTS

This skill frames work for the `parallel-planner` agent, parallel to how
`.claude/skills/epic-plan/SKILL.md` frames work for `epic-planner`. The `parallel` surface
schedules thematically unrelated items by computed blast-radius contention: there is no worthiness
assessment, no operator-supplied ordering beyond the optional `--after <later>:<earlier>`
precedence flags, and no shared branch into which item work merges.
Planning ends at preflight clearance and cohort seeding; no atomic execution, PR authoring, or CI
monitoring occurs under this skill.

## Prerequisites

Before proceeding, `parallel-planner` must:

1. Read `CLAUDE.md` for repository tone policy and architectural context.
2. Read applicable `.claude/rules/` files for the languages in scope, including
   `.claude/rules/parallel-orchestration.md`, which is the schema authority for the run manifest,
   both parallel checkpoints, and the nine parallel enums.
3. Read the policy files listed in the compliance reading order section of `CLAUDE.md`.

## Item Intake

Initial intake must provide the complete item set in one `/parallel-plan <slug> <item> [<item> ...]` invocation before waves are calculated. `/parallel-add` is not an initial-intake path.

Invocation shape: `/parallel-plan <slug> <item> [<item> ...]`, where each `<item>` is either a
GitHub issue number (already-promoted work) or a potential-entry path (unpromoted work). This is
the same intake domain as `/parallel-add`, so initial intake here and F6's add operation accept
identical forms.

- **Promotion.** Unpromoted items are promoted by their own preparation-mode child, not by the
  planner. The `preparation` route already carries the promotion MCP tools (`new_potential_entry`,
  `potential_to_issue`, `new_active_feature_folder`).
- **Issue adoption.** Issue-number items are adopted, not promoted. The item's GitHub issue
  already exists, so its preparation child verifies the issue read-only and records a top-level
  `issue_adoption` object in its checkpoint instead of calling `potential_to_issue` or the
  promotion-entry tool. The delegation prompt carries that instruction as the issue-adoption line
  under `## Preparation Fan-Out`.
- **`issue_num` resolution.** `issue_num` is the primary key for every item reference. It is known
  at intake for issue-number items. For potential-entry items, record negative placeholders in
  intake order (`-1`, `-2`, ...) and back-fill the real number from each child's promotion receipt
  as preparation completes. Ordering is safe by construction: cohort seeding requires declared
  radii, radii require approved plans, and plans require promotion, so every placeholder resolves
  before seeding runs.
- **Fully resolved before kickoff.** The manifest is committed in fully resolved form — no negative
  `issue_num` remaining — before the kickoff artifact is written.
- **`feature_folder`.** Recorded at intake as a resolvable-hint basename, then resolved to a
  concrete `.dev/active/<basename>` path after promotion with any lifecycle prefix
  stripped, per the `epic-orchestrate` convention. The concrete location is additionally fixed by
  the per-item `branch_name` recorded in the checkpoint.
- **`kind`.** Record `kind: feature | bug` at intake from the item source (issue labels, or the
  potential entry's declared kind). When the source is indeterminate, default to `feature` and note
  the choice `[recommendation, not upstream-constrained]`.
- **Admission assessment.** Run the same `assess` subcommand `/parallel-add` step 2 runs for every
  item whose branch is pushed:
  `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 assess -Branch origin/<item branch> -FeatureFolder <feature folder>`.
  An item with no pushed branch (an unpromoted potential entry) takes `full_preparation`. Fan-out
  takes only the items whose `next_action` is not `admit_prepared`. An item whose `next_action` is
  `admit_prepared` (stage `cleared`, verdict `fresh`) runs no preparation child: record its
  `plan_path`, `research_path`, `plan_hash`, `base_commit`, `branch_name`, and
  `preflight_status: PREFLIGHT: ALL CLEAR` from the branch, set `preparation_status: prepared`
  (the planner ready value that corresponds to the admission stage `cleared`), and record
  `topology_receipt` as not applicable, because no preparation child ran for it.
- **Precedence input.** Record each `--after <later>:<earlier> [--reason <text>]` flag as one
  top-level `precedence[]` entry `{before, after, source, recorded_at, kind[, reason]}` with
  `source: "operator"`, as declared in `## Prepared-Item Admission (issue #1047)` of
  `.claude/rules/parallel-orchestration.md`. A `--reason` binds to the immediately preceding
  `--after`. Without `--reason` the entry records `kind: "cost"` and no `reason`; with `--reason`
  the entry records `kind: "correctness"` and the supplied text as `reason`. An ordering the
  planner proposes itself is recorded the same way with `source: "planner"`. Every entry passes
  the scheduling rule of `## Cohort Seeding` through `test-precedence`. The flags are optional and
  are never requested.

The operator is never asked for ordering edges, cohort assignments, or a worthiness verdict.
Intake proceeds directly to preparation fan-out.

## Preparation Fan-Out

One preparation-mode `Agent(orchestrator)` run per incomplete item, that is, per item whose
`assess` `next_action` is not `admit_prepared`; the waves below cover the incomplete items only.
Preparation produces documents and plans
rather than code, and items carry no ordering constraint, so preparations may run concurrently —
but they are BOUNDED, not unbounded.

**Launch preparations in waves of at most `max_concurrency`.** Compute the waves with the same
deterministic chunker the execution phase uses:

```
bash .claude/lib/bash/compute-concurrency-batches.sh --keys "<all item keys>" --max-concurrency <n>
```

(already granted to this agent at `.claude/agents/parallel-planner.md:18`). It prints a compact
JSON array of arrays, returns the batches in order, and sorts the keys itself, so wave membership
does not depend on caller ordering. Launch wave *k* as one message carrying that wave's `Agent`
calls, each `isolation: "worktree"` and `run_in_background: true`.
Create each preparation worktree's branch from `origin/main`.
A resumed item (`next_action` `resume_preparation`) instead runs on its pushed branch, as
`## Issue Combination` step 3 does, so its completed stages stay on that branch.
Launch wave *k+1* only after every child of wave *k* has TERMINATED — not merely reported
progress. All of this happens inside a single `/parallel-plan` invocation with no operator action
between waves.

The bound is `max_concurrency` itself, and no new knob is introduced. A preparation child and an
execution child are the same workload class — one background orchestrator per item — so the
operator's declared appetite for concurrent children applies to both phases. At the motivating
scale, `max_concurrency: 13` over 69 items runs `ceil(69 / 13) = 6` waves.

**A `max_preparation_concurrency` manifest key was considered and is explicitly NOT adopted now.**
Such a key would carry the same `1..32` bounds and the same boolean rejection as M4 and would
default to `max_concurrency`. It is deferred because no evidence yet shows the two phases need
different caps, and adding a second knob would force every operator to reason about two numbers
where one suffices. Revisit it only if a real run shows preparation and execution have materially
different concurrency profiles.

**`/parallel-add` is NOT the intake path.** It performs incremental admission into an
already-running open-mode queue: exactly one item per invocation, with a single sequential
preparation child. Preparing 69 items through it would take 57 or more separate operator
invocations after the initial plan. Use `/parallel-plan` for intake and `/parallel-add` only to
admit an item into a run that is already in flight.

Each delegation prompt includes this literal kickoff line, followed by the model-budget marker
line, for an issue-number item only, the issue-adoption line, for a resumed item only, the
preparation-resume line, and the preparation-receipt line:

> `Preparation mode: true. route_id: preparation. parallel_slug: <slug>. Perform promotion, research, feature documents (spec.md, user-story.md), atomic planning, and preflight clearance only. Atomic execution, PR authoring, and CI monitoring are out of scope for this run and are executed later by parallel-orchestrator. After the atomic-executor preflight returns PREFLIGHT: ALL CLEAR, commit the feature folder and plan to the current branch, push the current branch to origin, set out-of-scope step statuses to not-applicable, set next_step to S5_atomic_execution, and stop, reporting the plan-path and preflight status.`
>
> `model_budget.fable_policy: <disabled|available|preferred>.`
>
> `Issue adoption: this item's GitHub issue already exists. Verify it read-only (gh issue view), do not call potential_to_issue or the promotion-entry tool, and record a top-level issue_adoption object in the checkpoint per .claude/rules/orchestrator-state.md with origin filed_before_orchestration (or transferred when the issue was transferred), waiving potential_to_issue and the promotion-entry tool for the checkpoint's promotion-type. When a lifecycle record for the item exists under .dev/potential/promoted/, cite it as potential_record.`
>
> `Preparation resume: stage <stage>. Existing artifacts: <paths>. Do not repeat a completed stage; supersede with new timestamped files.`
>
> `Preparation receipt: before the commit, write <feature folder>/evidence/other/preparation-receipt.<yyyy-MM-ddTHH-mm>.json with schema_version, stage, research_path, spec_path, plan_path, plan_hash, base_commit, preflight_status, and recorded_at.`

Properties of that line, each individually load-bearing:

- The markers `Preparation mode: true.` and `route_id: preparation.` are reused verbatim. Route
  selection is marker-driven, so no issuer identity is required.
- `parallel_slug: <slug>.` replaces the epic context fields.
- The push instruction is an addition to the planner's own prompt, not to the child contract text
  in `.claude/skills/orchestrate/SKILL.md`. It is required so each item's prepared work is durable
  before its worktree is removed.
- Downstream attribution reads "executed later by parallel-orchestrator". The planner authors its
  own prompt; the `orchestrate` skill text is untouched.
- The `model_budget.fable_policy` marker line is appended per the pattern in
  `.claude/skills/epic-orchestrate/SKILL.md` `## Model Selection`. When the marker is absent, the
  value is `model_budget.fable_policy` in `config/orchestration-routing.json`,
  the single authority for the default. Every child delegation prompt carries the resolved
  `model_budget.fable_policy: <value>.` line, and the coordinator never omits it.

**Deliberate omissions.** The kickoff line above carries neither mode marker. It contains no
`Epic mode: true`, so `enforce-epic-wave-barrier.ps1` — which gates execution-phase delegations —
does not apply to preparation. It contains no `Parallel mode: true`, so F7's future cohort-barrier
hook, which matches that marker, will not gate preparation either. Both omissions are intentional
and must be preserved verbatim when the line is emitted.

**Issue-adoption line.** The issue-adoption line is emitted only for an issue-number item, after
the model-budget marker line, and is omitted for a potential-entry item, whose child promotes it.
The line carries no mode marker, no digits, and no active feature-folder path, so hook target
resolution and mode classification are unchanged. The preparation checkpoint does not carry over
to execution, so the execution child records its own adoption (see
`.claude/skills/parallel-orchestrate/SKILL.md`, kickoff element 4). Because the preparation child
creates and commits the feature folder, the execution child's adoption also waives
`new_active_feature_folder` and records `feature_folder_record` for that committed folder.

**Preparation-resume line.** The preparation-resume line is emitted only for a resumed item, after
the issue-adoption line (or after the model-budget marker line for a potential-entry item). Its
`<stage>` is the `assess` `resume_stage`, and its `<paths>` are the existing `research_path`,
`spec_path`, and `plan_path` written relative to the feature folder. The line carries no mode
marker and no active feature-folder path and does not match the hook issue-number pattern, so hook
target resolution and mode classification are unchanged. A stale item resumes at preflight with
the `assess` `changed_cited_paths` as findings under the unchanged single-pass rule of
`.claude/skills/orchestrate/SKILL.md` `## Delegation Model`; a falsified premise resumes at `plan`,
and a superseded artifact is replaced by a new timestamped file and never deleted.

**Preparation-receipt line.** The preparation-receipt line is emitted for every delegated item. The
child resolves `<feature folder>` to its own folder and writes the receipt declared in
`## Prepared-Item Admission (issue #1047)` of `.claude/rules/parallel-orchestration.md` before its
commit, so a later `assess` reads the stage, plan hash, and base commit from the branch.

**No edit to shared surfaces.** No edit is made to `.claude/skills/orchestrate/SKILL.md` or to
`config/orchestration-routing.json`, including the `preparation` route. The route mechanism is
marker-driven; the child contract's "commit ... to the current branch" wording is satisfied by a
branch created off `origin/main`; and `routes.preparation` declares no epic-specific required
agent, skill, or MCP tool.

**Collected per child at termination:** `plan-path`, preflight status, the promotion receipt (the
`issue_num` back-fill source for a potential-entry item) or, for an issue-number item, the
`issue_adoption` record from the child checkpoint, the model-routing receipt with
`agent: "orchestrator"`, the topology receipt, `branch_name`, and `worktree_path`. There is no fan-in merge step: the planner
fetches and records each pushed item branch, back-fills `issue_num` into the manifest on
`parallel/<slug>-plan`, and updates the checkpoint.

## Artifact Home

**Per-item artifacts.** Each item's prepared feature folder and approved atomic plan live on that
item's own feature branch, created from `origin/main` at preparation time, committed by the
unchanged `route_id: preparation` terminal step, pushed to `origin` before its worktree is removed,
and reused unchanged as the item's execution branch. Record `branch_name` and `worktree_path` per
item in the checkpoint.

**Run-level artifacts.** `.dev/parallel/<slug>/parallel.md` (the run manifest) and
`.dev/parallel/<slug>/parallel-kickoff.md` (the durable kickoff copy) live on the
planner-owned branch `parallel/<slug>-plan`, created off `origin/main` and pushed. That branch is
explicitly not an integration branch: no item branch ever merges into it, it never merges into any
item branch, and it holds only `.dev/parallel/<slug>/**`, a subtree no item's blast radius
may include. Each item opens its own pull request against `main`.

**Plan-home checkout.** After the last preparation child has terminated (the re-plan delegations
for a V1 or V2 failure count as preparation children) and before `## Manifest Authoring`, the
planner prepares the plan-home branch in its own session checkout: it runs `git fetch origin main`
and then `git checkout -b parallel/<slug>-plan origin/main`. When the branch already exists, as on
a resumed run, it runs `git checkout parallel/<slug>-plan` instead of recreating it. If the
checkout is refused, stop planning and report the refusal; do not stash, force, or reset. The run
folder is written in place, committed through the pathspec-bearing forms of
`### Integration Commit Form (issue #539)`, and pushed with
`git push -u origin parallel/<slug>-plan`. The checkout stays on `parallel/<slug>-plan` for the
remainder of the run.

**Read access.** Readers — validators, the planner itself, and the future `parallel-orchestrator` —
reach both artifact classes by ref: `git fetch origin <branch>` followed by `git show <ref>:<path>`,
without checking the ref out, per the technique documented in `.claude/skills/epic-run/SKILL.md`.
The planner reads each item's approved plan text and `spec.md` text for `### Planner procedure`, and
performs the git-integrity check, with `git fetch origin <branch>` followed by
`git show origin/<branch>:<path>` or `git cat-file -e`; it never checks an item branch out.

**No planner worktrees.** The planner runs no `git worktree add` for any step of planning: it
authors `parallel/<slug>-plan` in its own session checkout and reads item text by ref. The only
worktrees created during planning are the preparation children's `isolation: "worktree"` worktrees,
and the Claude Code runtime creates and removes them: it removes one immediately when the child
leaves no changes, and otherwise through its periodic sweep once the commits are pushed and the
tree is clean. A worktree the planner creates itself is outside every record the removal gates read
and outside the runtime sweep, so it stays registered after the run closes and only the
repository-wide cleanup apply mode can remove it.

Three residual risks are recorded rather than eliminated:

1. **Stale execution base.** An item branch created at preparation time is based on an older `main`
   tip by the time its cohort executes. Mitigation is F5-owned (the execution-phase child merges
   `origin/main` at start, and cohort construction keeps peers non-conflicting); real overlap is
   caught by F8 drift detection. This skill records the branch-reuse contract only.
2. **Branch accumulation on withdrawal.** Withdrawn or abandoned items leave pushed preparation
   branches. F6's `--disposition abandon` path is expected to delete the branch; the cleanup
   expectation is recorded here so F6 can implement it.
3. **Per-branch git-integrity requirement — F4-owned.** The readiness gate's git-integrity check
   must verify committed plan blobs against each per-item branch ref plus the
   `parallel/<slug>-plan` ref, rather than against a single shared ref. This obligation belongs to
   the planner surface, not to the schema feature: `.claude/rules/parallel-orchestration.md` states
   that F3's `require_ready_for_execution` gate is structural only and leaves git-integrity checks,
   launch-evidence binding, and kickoff-contract cross-checks to F4.

## Radius Computation and Validation

Reach blast-radius derivation, validation, and contention through the **destination-runtime
PowerShell port** under `.claude/lib/blast-radius/`, which is published by push-down and needs no
Python interpreter:

```powershell
$repoRoot = git rev-parse --show-toplevel
Import-Module (Join-Path $repoRoot '.claude/lib/blast-radius/BlastRadius.psm1') -Force -ErrorAction Stop
```

The default PowerShell 5.1 execution policy blocks `Import-Module` of a `.psm1` file, so `pwsh` is
mandatory here.

The facade re-exports the five functions this skill needs: `Get-PlanPaths` (port of
`extract_plan_paths`), `Get-BlastRadius` (port of `derive_blast_radius`),
`Get-BlastRadiusFromObservedPaths` (port of `radius_from_observed_paths`), `Test-BlastRadius`
(port of `validate_blast_radius`), and `Test-BlastRadiusConflict` (port of `conflicts`). Wrap a
call to `Test-BlastRadius` in `@(...)`: it writes its findings to the pipeline, so a zero-element
result writes nothing and a one-element result writes a single object.

`Test-BlastRadiusConflict` reads the optional `mergeable_paths` list from that truth table and
contributes no `path_overlap` edge for a path matching it, while the path itself stays in the
declared radius and is still read by every audit.

The truth table the port reads is `config/blast-radius.json`, which push-down publishes into the
destination workspace alongside `.claude`.

The Python modules named below remain the repository authority and the parity reference; they are
cited for their contract, not invoked on the destination-runtime path. Landed contract, consumed
as-is and never reimplemented here:

- **Derivation.**
  `derive_blast_radius(plan_text, spec_text, feature_folder, config, *, source, computed_at) -> BlastRadius`
  in `scripts/dev_tools/compute_blast_radius.py`. It takes the approved atomic plan's **document
  text** and the feature `spec.md`'s **document text**, the feature folder name, and the parsed
  `config/blast-radius.json` truth table. It does not take file paths: read the documents and pass
  their text.
- **Serialized shape.** `BlastRadius.to_dict()` yields exactly the key set
  `("paths", "modules", "shared_surfaces", "contracts", "source", "computed_at")`, which is the
  shape both the manifest and the checkpoint record.
- **Validation.** `validate_blast_radius(radius, plan_text, config, *, tracked_file_count)` in
  `scripts/dev_tools/_blast_radius_validation.py` returns findings over three rules:
  `RULE_COVERAGE = "V1"`, `RULE_SHARED_SURFACE = "V2"`, and `RULE_OVER_BREADTH = "V3"`. Each finding
  carries a severity of `Blocking` or `Advisory`.
- **Contention.** `conflicts(a, b, config) -> ConflictResult`, re-exported from
  `compute_blast_radius.py`. The signature takes three arguments; the third is the parsed
  `config/blast-radius.json`. Reasons come from the fixed vocabulary
  `{path_overlap, module_overlap, shared_surface_overlap, contract_dependency}`, and the relation
  fails closed. Read the verdict from the conflict field of the returned ConflictResult.
  The result's boolean projection now agrees with that field, so `if conflicts(a, b, config):`
  yields the verdict rather than the unconditional truth a bare object test gave before issue #576.

**The F1a corrections (issue #452, merged PR #453) are load-bearing.** Derivation now reaches
separator-free repository-root shared surfaces from plan and spec text, admitting such a token only
as an exact ordinal member of the configured `shared_surfaces` list in `config/blast-radius.json`;
and the contention path comparison now honours listed-directory prefixes on both sides, aligning
with `is_path_subsumed`. Both corrections move results in the fail-closed direction — they report
more contention, not less. Do not work around either correction.

**The exclusions are configured, not improvised (issue #489).** `config/blast-radius.json` carries
an optional `mandate_reads` list naming the paths every agent is instructed to read before doing
any work: the policy rules, the tier map, and the process artifacts. A citation of one of those
paths is evidence that the author obeyed the reading order, not evidence that the change will write
the file, so `derive_blast_radius` drops it from the harvest and `validate_blast_radius` drops it
from its plan-side extraction, which keeps V1 and V2 self-consistent. The extractor likewise rejects
five token shapes that were never write claims: a wildcard-free token naming a directory rather
than a file, a `.dev/` glob whose wildcard occupies or truncates the feature-folder
segment, a contract token carrying no ASCII letter, a token containing a placeholder or
interpolation marker, and a contract token that is a default spreadsheet sheet name. These
exclusions are part of the landed contract, so the prohibition now
reads: do not narrow a radius beyond the configured exclusions in order to suppress a conflict edge.

**Appending an excluded path is the planner's obligation, not an exception.** An exclusion describes
the default reading relationship, not a permanent ban. When an item's plan will genuinely WRITE a
path that the exclusions remove — amending a rule file under `.claude/rules/`, editing
`quality-tiers.yml`, or changing an instruction document under `.github/instructions/` — the planner
MUST append that exact path to the item's declared radius explicitly after normalization. Omitting
it under-reports contention and lets two items that both rewrite the same policy file run
concurrently.

### Planner procedure

1. After an item's plan is approved and preflight-clear, read the approved plan text and the
   feature `spec.md` text, derive the radius with `source: "declared"`, then call
   `normalize_declared_radius(radius, config)` to re-apply the current extraction rules and the
   configured exclusions, append any excluded path the plan's diff will genuinely write, and record
   the result on the item. The `declared` radius is the authoritative input to scheduling.
2. Validate the radius and record the findings under the item's `radius_validation` entry. Then
   derive read_paths with access-paths:
   `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 access-paths -Entry <json carrying items with issue_num, plan_path, and blast_radius>`
   prints one `read_paths` list per `issue_num`: the radius paths that every naming task reads
   (first title word Read, Verify, Confirm, Inspect, Review, Baseline, Run, or Execute, no write
   verb in the title, and no Create task naming the path). Record the list on the item as
   `read_paths`. Declare `separable_paths` for radius paths whose edits sit in separable sections
   of a shared file, with a one-line rationale per path recorded in the planner checkpoint item's
   `separable_rationale` map. Both lists stay members of `blast_radius.paths`: a declaration never
   removes a path from the radius, and narrowing a radius to suppress an edge stays prohibited.
3. **V1 (coverage) or V2 (shared-surface enumeration) Blocking failure.** The item does NOT
   transition to `prepared`. Record the findings in the checkpoint and issue a follow-up
   preparation-mode delegation for that item carrying the findings as plan-revision instructions —
   the same iterate-until-clear posture the child already applies to preflight. The item is
   re-planned, not rejected. Withdrawal is a caller decision made through F6's remove operation and
   is never a planner default.
4. **V3 (over-breadth) Advisory.** Record it in the checkpoint and surface it in the completion
   report. It has no state effect.
5. **Readiness conjunction.** `prepared` requires BOTH `preflight_status == "PREFLIGHT: ALL CLEAR"`
   AND a `declared` radius that passed V1 and V2.

Derivation, the V1-V3 rules, and the contention relation are implemented upstream. This skill calls
them; it defines none of them.

## Complexity Assessment

**Assessment point.** Assess each item's complexity band after the item is `prepared` — its
preflight status is `PREFLIGHT: ALL CLEAR` and its `declared` radius is V1/V2-clear — and before
cohort seeding, which consumes the band through the scheduling entry point. The parallel parent
reads the same band to choose the `model` of that item's `Agent(orchestrator)` spawn, so an item
without a band cannot be routed.

**Signals and scale.** Read the signal catalog and the band scale from `model_policy` in
`config/orchestration-routing.json`. Record every signal the item's approved plan and spec exhibit
in `signals_present`, then choose a band from the scale.

**Floor.** Compute the floor with `Get-ComplexityFloor -SignalsPresent <signals>` from
`.claude/lib/model-routing/ModelRouting.psm1` in PowerShell, or `compute_complexity_floor(signals)`
in Python. The chosen band must be at or above the floor; the floor is a lower bound only.

**Model resolution.** Resolve the child model with
`Resolve-DelegationModel -Agent orchestrator -Band <band> -FablePolicy <fable_policy>` from the same
module, or `resolve_delegation_model("orchestrator", band, fable_policy)` in Python, using the
run's `model_budget.fable_policy`.

**Per-item record.** Write three fields on the item:

- `complexity_band` — one of `C1`, `C2`, `C3`, `C4`.
- `complexity_assessment` — `{ band, floor, signals_present, rationale, assessed_at }`, where `band`
  equals `complexity_band`, `floor` is the computed floor, `rationale` is a non-empty string, and
  `assessed_at` is a non-empty ISO-8601 string.
- `model_routing_receipt` — `{ agent: "orchestrator", phase, complexity_band, fable_policy,
  table_model, clamped_from, model }`, copied from the resolver output, with `complexity_band`
  equal to the item's band.

The kickoff artifact's `## Item Summary` `complexity` cell for the item equals its
`complexity_band`.

**Routing input, not a verdict.** The band is a routing input for model selection and edge
derivation. It is distinct from the deliberately absent worthiness verdict: assessing a band never
admits, rejects, or reorders an item.

## Issue Combination

Combination (issue #1013) runs once, at planning time, after every item is prepared, its radius is
declared, and its band is assigned, and before cohort seeding. The rules are stated in
`### Integration-cost scheduling (issue #722)` of `.claude/rules/parallel-orchestration.md`; this
section states the planner's steps.

1. **Find combinations.** Call Get-BlastRadiusCombination from the facade `BlastRadius.psm1` with
   `-Item` (each item's key, declared radius, and band), `-Config` (the parsed truth table), and
   `-Relation ${function:Test-BlastRadiusConflict}`. Combination proceeds without operator
   approval. It returns nothing when `conflict_tolerance` is absent or tolerance_percent is 0.
2. **P6 skip.** If applying every combination would leave fewer than two items (ready-gate
   invariant P6), apply none, and report each qualifying pair as not combined with the reason
   "applying the combinations would leave fewer than two items".
3. **Re-plan on the primary branch.** For each combination, issue one follow-up preparation-mode
   delegation on the primary item's pushed branch, the same re-plan posture as a V1 or V2 failure.
   The delegation carries the unchanged preparation kickoff line, followed by the line
   `Combined issues: #A #B` naming each other member by issue number and by branch name only.
4. **Child work.** The child imports each other member's committed feature folder by path from that
   member's pushed branch ref (a path checkout, not a branch merge, so there is still no fan-in
   merge), authors one atomic plan in the primary feature folder covering every member's spec,
   re-runs preflight, commits, and pushes.
5. **Fresh assessment.** Re-derive the combined item's declared radius from the combined plan, read
   by ref as `**Read access.**` describes, and run a fresh `## Complexity Assessment` for it.
6. **Record.** Remove the non-primary members from `items[]`, record `combined_issue_nums` (the other
   members' issue numbers) on the primary item, and add the combination (members, primary, pairs
   with cost and benefit, `estimated_savings`) to the checkpoint's `combinations` list.
7. **Capped scheduling.** Only then run the scheduling entry point over the post-combination item
   set; its aggregate cap applies to every remaining item.

Each combination re-plan delegation is a preparation child, so the `**Plan-home checkout.**` of
`## Artifact Home` follows its termination. The planner reads the combined plan by ref and never
checks an item branch out. The non-primary members' preparation branches stay in place and are
reported, the same residual as risk 2 in `## Artifact Home`.

## Cohort Seeding

Two items run sequentially if and only if the expected merge time exceeds the expected time gained by running them in parallel.

Both estimates are integer minutes: merge time is the summed overlap-class weights, and a path that one side only reads costs 0; gain is the shorter of the two band durations. Hard classes are always edges. At `tolerance_percent` 100 the rule is exactly merge time greater than gain, and a tie runs in parallel. `--after` flags and planner-proposed orderings pass the same test and are rejected with `precedence_not_justified` unless marked as a correctness ordering with `--reason`.

Reach cohort computation through the **destination-runtime bash entry point** under
`.claude/lib/bash/`, which is published by push-down and needs no Python interpreter:

```bash
bash .claude/lib/bash/compute-cohorts.sh --keys "<k1> <k2> ..." --edges "<a>:<b> <a>:<b> ..."
```

`--edges` is optional; omitting it, or passing an empty string, means the conflict graph has no
edges. The entry point prints a compact JSON array of arrays on stdout, identical to Python
`json.dumps(..., separators=(",", ":"))`. On malformed input it prints the reference
implementation's exact message on stderr and exits 1; a token outside the accepted integer lexis
`-?(0|[1-9][0-9]*)` is rejected fail-closed with exit 2.

Landed contract, mirrored byte for byte by the bash entry point:

- `compute_cohorts(item_keys, conflict_edges) -> list[list[int]]` in
  `scripts/dev_tools/parallel_cohort_computation.py` is the repository authority and the parity
  reference. The signature accepts exactly two parameters, `item_keys: Iterable[int]` and
  `conflict_edges: Iterable[tuple[int, int]]`. There is no third parameter and nothing further to
  supply at seeding time.
- The return value is a plain list of lists in deterministic Welsh-Powell order: vertices are
  visited by the composite key `(-degree, item_key)` ascending — descending distinct-neighbour
  degree with ties broken by ascending item key — and each vertex takes the lowest cohort index not
  already held by one of its neighbours.
- Recoloring support belongs to F6 and F8, which is why the landed seeding signature needs no
  additional state input.

**Mapping to the recorded shape.** This planner maps the returned list of lists into the F3-owned
`cohorts[]` object shape, supplying `index` from the outer-list position and `generation: 0` itself.
The library returns the partition; the planner supplies the record fields.

### Seeding procedure

1. Invoke `compute-cohorts.sh` exactly once per plan run, over the full conflict graph, after every
   item is `prepared` and radius-validated. Derive the conflict edge set with one call to the
   scheduling entry point over every item's `declared` radius and complexity band: Get-BlastRadiusConflictEdge
   (`Get-BlastRadiusConflictEdge -Item <records carrying key, radius, band, read_paths, separable_paths> -Config <parsed truth table> -Relation ${function:Test-BlastRadiusConflict}`)
   in PowerShell, or `schedule_conflict_edges(items, config)` (re-exported from
   `compute_blast_radius.py`, taking `SchedulingItem` records) in Python. Do not apply the
   detection relation to each pair by hand: the entry point applies it to every unordered pair and
   then applies the integration-cost edge rule of `.claude/rules/parallel-orchestration.md`
   (hard classes, integer cost, pairwise benefit, and the configured `conflict_tolerance`). It
   returns `edges` and `tolerated_overlaps`. The -Relation argument is required; pass the facade's
   Test-BlastRadiusConflict function object as shown. Run test-precedence after the scheduling
   entry point returns, over the recorded `precedence[]`, the returned `edges` and
   `tolerated_overlaps`, and the items' `complexity_band`:
   `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 test-precedence -Entry <json carrying precedence, edges, tolerated_overlaps, and items>`.
   A `kind: "cost"` entry passes only when its pair is a returned edge, a `kind: "correctness"`
   entry passes only with a non-empty `reason`, and a legacy entry without `kind` is not
   re-tested. A rejected flag stops the scheduling step with the helper's
   `PARALLEL_ADMISSION_REJECTED: precedence_not_justified: ...` line; the operator removes the flag
   or re-issues it with `--reason`. Pass the returned `edges` pairs as
   `--edges "<a>:<b> ..."` and the item keys as `--keys "<k1> <k2> ..."`. Add each recorded
   `precedence[]` pair to `--edges` as one more separating `<a>:<b>` edge with `a < b`, so the
   coloring always separates the pair. Then pass the coloring through the precedence lift:
   `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 order-cohorts -Cohorts <compute-cohorts output> -Edges "<a>:<b> ..." -Precedence "<before>:<after> ..."`.
   No item has started at seeding, so the call passes no option that holds an item in place, and
   its `cohorts` output is the table steps 3 and 5 record. A `precedence_cycle` or
   `precedence_unknown_item` rejection (exit 1) stops the run with the helper's stderr line.
   The detection relation inside the entry point contributes no `path_overlap` edge for a path
   matching the truth table's optional `mergeable_paths` list, and the path stays in the declared
   radius. When `Test-BlastRadiusConflict` is called directly (for example, while investigating a
   single pair), read the verdict from the conflict key of the returned hashtable: the hashtable
   itself is always truthy, so a bare boolean test on the result treats every pair as conflicting.
   This is the sibling hazard to the `@(...)` warning above for `Test-BlastRadius`: that function
   writes an `IList`-shaped pipeline result whose emptiness is falsy, while this one returns a
   hashtable whose emptiness is not expressible at all.
2. Immediately after the conflict-edge set is derived and before anything consumes it, run the
   lane-assertion diagnostic:
   `bash .claude/lib/bash/report-lane-assertion.sh --manifest .dev/parallel/<slug>/parallel.md --edges "<a>:<b> ..."`
   (a bash invocation against the published payload; it requires no Python interpreter at the
   destination runtime). It compares the manifest's
   optional `expected_conflict_components` assertion (invariant M8) against the connected
   components of the DERIVED conflict graph and prints one `ADVISORY` line per finding in four
   classes: expected-together-but-derived-apart, expected-apart-but-derived-together, a member
   naming no manifest item, and — informational only — a manifest item covered by no expected
   component.
   **The diagnostic is ADVISORY ONLY.** It never blocks the run, never modifies or suppresses a
   derived edge, never feeds `compute_cohorts`, and never influences scheduling. It always exits 0,
   including when it reports disagreements. A disagreement is a signal to re-examine the blast
   radii; it is never a licence to narrow a radius to suppress an edge, which stays prohibited.
   When the manifest carries no `expected_conflict_components` key the diagnostic still runs and
   reports every item as uncovered, which is the expected output for a run with no assertion.
   Recording the diagnostic's result in the planner checkpoint is a tolerated extra field, not a
   validated one; no validator changes for it.
3. Record `cohorts[]` at `generation: 0`, each cohort's `item_keys[]` sorted ascending.
4. Record `conflict_edges[]` as `{a, b, reason, hard, cost, benefit}` entries, the merge-time
   (`cost`) and gain (`benefit`) estimates in integer minutes as the entry point returns them,
   hard edges included. Record the returned tolerated overlaps in a `tolerated_overlaps` list on
   the planner checkpoint, one `{a, b, reasons, cost, benefit}` entry per detected, non-hard pair
   within tolerance. No reason member is added. The validators of
   `.claude/rules/parallel-orchestration.md` check these fields when present; the verdict is list
   membership. Write the same decisions to the manifest's `pair_decisions` (invariant M9, see
   `## Manifest Authoring`).
   **Soft-overlap merge rule.** A tolerated pair is not an edge: its two items run in the same or
   adjacent cohorts without a barrier. The later-merging item of a tolerated pair merges
   `origin/main` under the existing per-item merge-conflict handling and re-passes CI before it
   merges. This is the operator-directed configured policy of issue #722; it never licenses
   hand-narrowing a radius.
5. Record `recolor_generation: 0` and `current_cohort: 0`.
6. Record `max_concurrency` — default 4, bounded 1 through 32 by the F3 schema — without enforcing
   it. Enforcement is F5's, through
   `bash .claude/lib/bash/compute-concurrency-batches.sh --keys "<k1> ..." --max-concurrency <n>`
   (the bash port of `compute_concurrency_batches(cohort_item_keys, max_concurrency)`), which fills
   slots in ascending item-key order. Recoloring under add, remove, or drift mutation is F6 and F8
   scope. This skill performs seeding only.
7. **Durable scheduling record.** Build the record content with
   `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 record -RunFolder .dev/parallel/<slug> -Entry <entry-json>`
   from the recorded `conflict_edges`, `tolerated_overlaps`, `precedence`, and `items`; the helper
   prints the content and makes no git write. Write it to
   `.dev/parallel/<slug>/parallel-scheduling.json` and commit it on `parallel/<slug>-plan`
   with the manifest. A re-seed applies the reuse rule per item with
   `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 reuse-edges -Slug <slug> -IssueNum <issue> -PlanHash <plan_hash>`,
   where `<plan_hash>` is the item's `plan_hash` from its `assess` output. The helper reads the
   committed record by ref from `origin/parallel/<slug>-plan`, runs no fetch, and prints
   `{action, edges, reason}`. On `action` `reuse` the printed `edges` are that item's recorded
   edges and are reused; on `action` `recompute` (reason `record_missing`, `unknown_item`, or
   `plan_hash_changed`) that item's edges are recomputed.

### Recomputation parity (planner-owned check)

Planner invariant P5 in `.claude/rules/parallel-orchestration.md` is deliberately absent from the
F3 validator and states that recomputation parity against the cohort-computation module is the
planner-surface feature's check — the analogue of the epic planner's wave-number cross-check. This
skill discharges that obligation as documented procedure, not as a new module:

1. After writing `cohorts[]` into the checkpoint and **before** emitting the kickoff artifact,
   re-invoke `compute_cohorts` over exactly the `item_keys` and `conflict_edges` recorded in the
   checkpoint (through `compute-cohorts.sh`), plus the separating edges of the recorded
   `precedence[]` pairs, and pass the result through `order-cohorts` with the recorded precedence,
   exactly as `### Seeding procedure` step 1 does.
2. Assert that the recomputed list of lists maps to exactly the recorded `cohorts[]` at
   `generation: 0`: the same partition, the same `index` assignment, and the same ascending
   `item_keys[]` ordering. Then run
   `pwsh -NoProfile -NonInteractive -File .claude/lib/parallel-admission/Invoke-ParallelAdmission.ps1 test-cohorts -CheckpointPath artifacts/orchestration/parallel-planner-state.json`,
   which rejects with `precedence_violated` when a cohort places an `after` item at or before an
   active `before` item.
3. A mismatch is a **Blocking** condition, and so is a `test-cohorts` rejection. Stop the run and
   report the mismatch or the rejection. Do not auto-correct the recorded cohorts, and do not emit
   the kickoff artifact.

No production module is added for this check; it is a re-invocation of the landed library.

## Manifest Authoring

Write `.dev/parallel/<slug>/parallel.md` conforming to the F3-owned frontmatter schema
recorded in `.claude/rules/parallel-orchestration.md` (manifest invariants M1-M9):

- `parallel` — the run slug, a non-empty string.
- `mode` — `closed` or `open`; defaults to `closed` when absent.
- `max_concurrency` — an integer from 1 through 32; defaults to `4` when absent.
- `created_at` — a non-empty ISO-8601 string.
- `items[]` — one entry per item, each carrying `issue_num` (a positive integer, unique across
  items), `feature_folder` (a non-empty string), `kind` (`feature` or `bug`), `state`, and
  `blast_radius` carrying `paths`, `modules`, `shared_surfaces`, `contracts`, `source: "declared"`,
  and `computed_at`.
- `expected_conflict_components[]` — OPTIONAL (invariant M8). A block sequence of objects, each
  carrying a required non-empty `members` list of positive `issue_num` integers that resolve to
  declared items, with no item in two components, plus an optional non-empty-string `name` used as
  a diagnostic label only. A flow-style value (`members: [101, 102]`) is outside the bash YAML
  subset and must not be authored. The field is an ASSERTION consumed by the advisory lane
  diagnostic in `### Seeding procedure`: it never overrides a derived edge, never feeds
  `compute_cohorts`, and never influences scheduling.
- `pair_decisions[]` — OPTIONAL (invariant M9), written at seeding. A block sequence with one
  `{a, b, reasons, hard, cost, benefit, verdict}` entry per detected pair returned by the
  scheduling entry point: `a < b`, both resolving to manifest items; `reasons` the pair's reason
  kinds; `hard` a boolean; `cost` and `benefit` the integer-minute estimates; and `verdict` `edge`
  for a returned edge or `tolerated` for a tolerated overlap, with `hard: true` requiring
  `verdict: edge`.

The manifest carries no `depends_on` field at any level and no top-level `integration_branch`
field; both are prohibited-key rejections in the schema. Commit it to `parallel/<slug>-plan` in
fully resolved form — every negative placeholder `issue_num` replaced by its promoted number —
before the kickoff artifact is written.

Agent memory (issue #1273): `parallel-planner` commits its own `.claude/agent-memory/` notes on `parallel/<slug>-plan` with the manifest commit and at each halt, using the commit point sequence of `## Agent Memory Commit Points` in the `orchestrate` skill (`Invoke-AgentMemoryCommitCheck.ps1`, then `git add -- <paths>`). Ignored mode records "ignored, nothing to commit" and continues; a privacy finding or invalid configuration stages nothing and halts. It never commits memory directly to the trunk (`main`).

Validate the manifest with the **destination-runtime bash entry point**, which is published by
push-down and needs no Python interpreter:

```bash
bash .claude/lib/bash/validate-parallel-manifest.sh <manifest-path>
```

It prints validation errors one per line on stdout and exits 0 for a valid manifest, 1 for an
invalid one, and 2 for an unreadable file or a YAML construct outside the supported subset. The two
default-resolving accessors are subcommands of the same entry point:

```bash
bash .claude/lib/bash/validate-parallel-manifest.sh --print-mode <manifest-path>
bash .claude/lib/bash/validate-parallel-manifest.sh --print-max-concurrency <manifest-path>
```

They resolve the documented defaults `closed` and `4` when the manifest omits the key or carries a
malformed value. Consume `mode` and `max_concurrency` through these accessors rather than reading
the frontmatter directly.

`scripts/dev_tools/parallel_manifest_contract.py` (`validate_parallel_manifest_text`,
`manifest_mode`, `manifest_max_concurrency`) remains the repository authority and the parity
reference. Manifest validation is deliberately not an MCP `artifact_type`; do not attempt to
validate the manifest through `mcp__drm-harness__validate_orchestration_artifacts`.

## Checkpoint Persistence

Write `artifacts/orchestration/parallel-planner-state.json` after every completed step.

Top-level fields: `objective`, `parallel_slug`, `parallel_manifest_path`, `mode`,
`max_concurrency`, `plan_home_branch` (`parallel/<slug>-plan`), `items[]`, `cohorts[]`,
`conflict_edges[]`, `precedence[]` (the operator precedence entries, declared in
`## Prepared-Item Admission (issue #1047)` of the rule), `recolor_generation`, `kickoff_prompt_path`
(`artifacts/orchestration/parallel-kickoff-<slug>.md`), `completed_steps`, `next_step`, and
`last_updated`. F3's landed required-key set (planner invariant P1) is a strict subset of this
list, and `plan_home_branch` is a permitted additional field.

Per item: `issue_num`, `feature_folder`, `kind`, `state`, `complexity_band`, `complexity_assessment`,
`preparation_status`,
`research_path`, `plan_path`, `plan_hash`, `base_commit`, `preflight_status`, `branch_name`, `worktree_path`, `blast_radius`
(with `source: "declared"`), `radius_validation` (the `v1`, `v2`, and `v3` results with their
severities), `model_routing_receipt`, and `topology_receipt`, plus the optional access lists
`read_paths` and `separable_paths` (issue #1164) and the `separable_rationale` map that holds the
one-line rationale of each separable path. `conflict_edges[]` entries carry the estimates
`{a, b, reason, hard, cost, benefit}` and `tolerated_overlaps[]` entries carry
`{a, b, reasons, cost, benefit}`; the validators check these fields and the access lists when
present.

**Deliberately absent:** any `epic_worthiness` analogue, any `depends_on` field, and any `wave`
field. The parallel surface renders no worthiness verdict and expresses ordering only as
blast-radius overlap and as the operator `precedence[]` input, which is a separating input and not
a dependency field.

**Readiness contract.** Before reporting completion the checkpoint must satisfy F3's
`require_ready_for_execution` gate: at least two items (invariant P6); every item
`preparation_status: prepared` with `preflight_status` exactly `PREFLIGHT: ALL CLEAR`, non-empty
`research_path` and `plan_path`, and `blast_radius.source == "declared"` (P7); `next_step` exactly
the ready sentinel `PARALLEL_EXECUTION_READY` (P8); `kickoff_prompt_path` exactly
`artifacts/orchestration/parallel-kickoff-<slug>.md` (P9); and every item carries a valid
`complexity_band`, a `complexity_assessment`, and a `model_routing_receipt` with
`agent: "orchestrator"` that agree with the band (P10).

**Git integrity is F4-owned.** F3's `require_ready_for_execution` gate is structural only, so
verifying that each item's committed plan blob exists on that item's pushed branch ref — and that
the manifest and durable kickoff exist on the `parallel/<slug>-plan` ref — is this planner
surface's obligation, layered behind the planner's own check without changing the F3 schema.
Perform it with `git cat-file -e <ref>:<path>` and `git show <ref>:<path>` against each per-item
branch ref plus `parallel/<slug>-plan`.

**Cache doctrine.** The checkpoint is a cache of durable state, not the source of truth. On resume,
re-derive ground truth from `git branch`, `git worktree list --porcelain`, and the pushed refs.
Where the checkpoint and the repository disagree, the repository wins and the checkpoint is
rewritten from it.

Validate the checkpoint through `mcp__drm-harness__validate_orchestration_artifacts` with
`artifact_type: "parallel-planner-state"` before reporting completion.

## F3 Ownership Boundary

The following surfaces are owned by the schema-and-validator feature (F3). This planner writes
conforming instances and consumes the fixed enums; it never extends or redefines them:

- The manifest schema and the planner-checkpoint schema, recorded as prose invariants in
  `.claude/rules/parallel-orchestration.md`, together with all nine parallel enums.
- `scripts/dev_tools/validate_parallel_planner_state.py` and
  `scripts/dev_tools/validate_parallel_orchestrator_state.py`.
- The two state MCP `artifact_type` values `parallel-planner-state` and
  `parallel-orchestrator-state`.
- The `route_id: parallel` entry in `config/orchestration-routing.json`.

The kickoff contract is **not** F3-owned. `scripts/dev_tools/parallel_kickoff_contract.py` and the
MCP `artifact_type: "parallel-kickoff"` are F4-owned and are **delivered by this feature**, per the
epic-manifest adjudication "Planner Adjudication: the kickoff-contract boundary (F3 / F4)" and the
matching "F3 Scope Boundary — kickoff contract deferred to F4" section of
`.claude/rules/parallel-orchestration.md`. Both are landed modules, not a recommendation carrying a
pending contingency.

The single-item-run floor question is resolved by F3's landed ready-gate invariant P6, which
requires at least two items under `require_ready_for_execution`. A one-item run cannot reach a ready
checkpoint.

## Kickoff Artifact

Write the working copy to `artifacts/orchestration/parallel-kickoff-<slug>.md` (a gitignored tree)
and commit a byte-identical durable copy to `.dev/parallel/<slug>/parallel-kickoff.md` on
`parallel/<slug>-plan`.

```markdown
# Parallel Kickoff: <slug>

Planned by parallel-planner on <iso8601>. All items are prepared: promoted, active folders created,
research complete, spec and user-story written, atomic plans approved, preflight ALL CLEAR, blast
radii declared and V1/V2-clear. Planning state:
artifacts/orchestration/parallel-planner-state.json (run branch: parallel/<slug>-plan).

## Invocation Prompt

Run `/parallel-run <slug>` to execute this run, or paste the prompt below.

Use the parallel-orchestrator subagent to execute the prepared run whose manifest is
.dev/parallel/<slug>/parallel.md on the plan-home branch parallel/<slug>-plan. Each item
resumes at atomic execution from its committed plan-path on its own pushed feature branch rather
than re-planning, and each item opens its own pull request against main.

## Item Summary

| issue_num | feature_folder | cohort | complexity | branch | plan-path |
| --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | ... |

## Integrity

planning_commit: <hex>

| plan-path | plan-hash |
| --- | --- |
| ... | ... |
```

Structural requirements enforced by the contract module:

- The first line is exactly `# Parallel Kickoff: <slug>`, with the slug matching
  `[a-z0-9][a-z0-9-]*`.
- `## Invocation Prompt` must name `` Run `/parallel-run <slug>` ``, the manifest path
  `.dev/parallel/<slug>/parallel.md`, the plan-home branch `parallel/<slug>-plan`, and the
  resume-boundary sentence stating that each item resumes at atomic execution from its committed
  plan-path on its own pushed feature branch.
- `## Item Summary` is a strict pipe table with the exact ordered headers
  `issue_num | feature_folder | cohort | complexity | branch | plan-path` and at least one data row.
  `issue_num` and `cohort` are integers; `complexity` is one of `C1`, `C2`, `C3`, `C4`.
- `## Integrity` is optional. When present it carries a `planning_commit:` field holding the head
  commit of `parallel/<slug>-plan` as run-level provenance and a per-item `plan-path | plan-hash`
  table whose hashes are 40 to 64 hex characters with no repeated plan path.

The planner writes the `## Integrity` section with one row per item, whose `plan-hash` is that
item's `assess` `plan_hash` (the plan blob hash at the item branch head), the same value recorded
on the checkpoint item and in the durable scheduling record. The parallel orchestrator passes it to
the item's execution child in kickoff element 4, which verifies it before any other step.

Validate the artifact through `mcp__drm-harness__validate_orchestration_artifacts` with
`artifact_type: "parallel-kickoff"`. That artifact type dispatches to
`scripts/dev_tools/parallel_kickoff_contract.py`, which this feature delivers.

### Integration Commit Form (issue #539)

The parallel planner's own version-control operations — committing the run manifest
`.dev/parallel/<slug>/parallel.md`, each item's prepared feature folder and approved
plan-path, and the durable kickoff copy `.dev/parallel/<slug>/parallel-kickoff.md` — are
orchestration bookkeeping, not implementation. The preimplementation gate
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

## Completion Report

The final report to the operator must include:

- The manifest path `.dev/parallel/<slug>/parallel.md` and the run branch
  `parallel/<slug>-plan`.
- Per item: one `plan-path:` line, the branch name, the preflight status, and the
  radius-validation result, including any V3 Advisory findings.
- The cohort table at `generation 0`, together with the result of the recomputation-parity check.
- The lane-assertion diagnostic's result: the derived conflict-component count, the disagreement
  count, and every `ADVISORY` line it emitted. This line-item is REQUIRED and is reported even when
  the manifest carries no `expected_conflict_components` assertion and even when the diagnostic
  found nothing, so its silence is never ambiguous. Report it as advisory information: it does not
  gate the report, does not change the cohort table, and no finding is escalated to Blocking.
- Both kickoff artifact paths: `artifacts/orchestration/parallel-kickoff-<slug>.md` and
  `.dev/parallel/<slug>/parallel-kickoff.md`.
- The combination listing (issue #1013): each combination with its members, primary, qualifying
  pairs with cost and benefit, the `combination_threshold_percent` applied, and
  `estimated_savings`; and each qualifying pair that was not combined, with the reason.

End with the statement that execution has NOT started and begins only when the operator runs
`/parallel-run <slug>` or replays the kickoff prompt from the main session.

## Nesting Depth

This chain runs three levels of subagents below the main session: the coordinator at depth 1, each per-feature `orchestrator` at depth 2, and the specialists that orchestrator delegates to at depth 3. Only the depth-2 orchestrator needs the `Agent` tool below the coordinator; specialists do not delegate.

Requirement: Claude Code 2.1.219 or later, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` unset or at least 3, and the skill invoked from the main session. A run started inside a subagent or fork adds one layer, and a lower limit withholds the `Agent` tool from the per-feature orchestrators.

Outcome when the depth is insufficient: an agent that starts without the `Agent` tool records `blocked_reason: "spawn_agent_unavailable"`, does no specialist work, and returns a line beginning `AGENT_TOOL_UNAVAILABLE`; a coordinator that receives that line from a child halts with the same reason instead of doing the child's work. The `enforce-epic-invocation-origin.ps1` hook also denies a chain delegation with `NESTING_DEPTH_INSUFFICIENT:` when the configured limit is below 3.

Fallback: when the depth cannot be raised, the main session itself launches each per-feature `Agent(orchestrator)` with the same delegation prompt the coordinator would have sent, including `Preparation mode: true` on the preparation path, so each orchestrator runs at depth 1 and its specialists at depth 2.
