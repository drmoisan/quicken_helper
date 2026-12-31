---
name: feature-promotion-lifecycle
description: Deterministic promotion workflow from potential feature/bug entry to issue, branch, active feature folder, and downstream spec/research handoffs. Agent sessions must use the drm-harness MCP tool surface and record raw promotion receipts under the canonical checkpoint namespace.
---

# Feature Promotion Lifecycle

Canonical variable model and MCP-only command sequence for promoting potential feature/bug entries and initializing active feature delivery.

## When to Use This Skill

Use this skill when:
- A large-scope change requires feature/bug promotion workflow.
- A short-path workflow still requires promotion/folder initialization before delegated implementation.
- An orchestrator must create potential docs, promote to issue, branch, and active feature folder.
- Downstream research/spec agents depend on deterministic paths and identifiers.

## MCP Tool Availability Preflight

Before any promotion step starts, verify that the required `drm-harness` MCP tools are available in the current agent session.

Required MCP tool set:
- feature potential entry: `mcp__drm-harness__new_potential_entry` with `short_name=${short-name}`
- bug potential entry: `mcp__drm-harness__new_potential_bug_entry` with `short_name=${short-name}`
- potential-to-issue promotion: `mcp__drm-harness__potential_to_issue` with `potential_path=${relativeFile}`, `promotion_type=${promotion-type}`, `work_mode=${work-mode}`
- active feature folder creation: `mcp__drm-harness__new_active_feature_folder` with `feature_name=${long-name}`, `type=${promotion-type}`, `issue_number=${issue-num}`, `work_mode=${work-mode}`

If the required MCP tools are unavailable, stop before potential-entry creation, issue promotion, or active-folder creation begins. Restore MCP connectivity first. Agent sessions do not have an approved non-MCP execution branch for promotion work.

## Agent-Session Promotion Execution Rule

Execute MCP-backed lifecycle operations only through the MCP tool forms listed
above. The MCP path is the sole authoritative execution path for potential
entry creation, issue promotion, and active feature folder creation in agent
sessions.

After each successful promotion operation, persist the raw MCP receipt payload under the matching checkpoint key in `artifacts/orchestration/orchestrator-state.json`:
- `delegation_receipts.promotion.potential_entry`
- `delegation_receipts.promotion.issue`
- `delegation_receipts.promotion.feature_folder`

Each `delegation_receipts.promotion.*` field stores the raw MCP receipt payload returned by the corresponding promotion operation without lossy normalization.

Branch creation and branch rename are required lifecycle sequencing evidence,
but they are not `surface: "mcp"` lifecycle operations unless a future MCP tool
exists for those branch operations. Record branch creation and branch rename as
branch/checkpoint evidence in `artifacts/orchestration/orchestrator-state.json`.

Note: VS Code command-palette commands may exist for interactive extension use, but this note is non-authoritative for agent sessions.

## Pre-Existing Issue Path

When the GitHub issue already exists (it was transferred, filed before orchestration, or created by epic decomposition), do not call `potential_to_issue`: that tool creates a new issue and would duplicate the existing one. Instead:

1. Verify the issue read-only with `gh issue view`, a `gh api` GET request, or a GitHub MCP issue read, and use its number as `${issue-num}`.
2. Record a top-level `issue_adoption` object in the orchestrator checkpoint (`issue_num`, `issue_url`, `origin`, `verified_via`, `verified_at`, `evidence`, `waived_tools`, and, when a promotion-entry tool is waived, `potential_record`). For that waiver `potential_record` is required when `origin` is `epic_decomposition`, optional when `origin` is `transferred` or `filed_before_orchestration`, and validated whenever it is present. A valid record waives the `potential_to_issue` receipt requirement at completion.
3. `delegation_receipts.promotion.issue` may be omitted, because no promotion receipt exists for an adopted issue.
4. When the item's feature folder was already created and committed before this run, do not call `new_active_feature_folder` a second time. Confirm the folder read-only (`git cat-file -t HEAD:<feature-folder>` prints `tree`), list `new_active_feature_folder` in `waived_tools`, and record `issue_adoption.feature_folder_record` with `path` equal to the checkpoint `feature-folder`, `verified_via` (`git_cat_file_head` or `git_ls_tree_head`), `verified_at`, and `evidence`. The Claude stop hook re-checks that `HEAD` holds the folder.

The field rules, the closed set of waivable tools, and the fail-closed behavior are defined in `.agents/skills/orchestrator-state/SKILL.md` under `## Invariants (issue_adoption object)`.

## Canonical Variables

- `${promotion-type}`: `feature` or `bug`
- `${short-name}`: lowercase slug, hyphen-separated
- `${relativeFile}`: workspace-relative path to created potential entry markdown
- `${long-name}`: `${relativeFile}` filename without `.md`
- `${issue-num}`: promoted GitHub issue number
- `${feature-folder}`: active feature folder path
- `${plan-path}`: single canonical plan file path reused across planning and preflight revisions
- `${work-mode}`: `minor-audit`, `full-feature`, or `full-bug` (legacy `full` is accepted only as an alias for `full-feature`)
- `${short-path-flag}`: `--work-mode minor-audit` (mandatory for short-path promotion/folder creation)
- `${pre-issue-branch}`: `${promotion-type}/${short-name}`, created or verified before issue creation
- `${final-branch}`: `${promotion-type}/${short-name}-${issue-num}`, created by branch rename after promotion returns a numeric issue number

`${relativeFile}` MUST resolve to a real potential markdown path before promotion begins. If the path is missing, invalid, or non-markdown, stop. Do not infer or synthesize the missing value.

`${issue-num}` MUST be numeric after promotion and before branch or folder creation. If promotion does not return a numeric issue number, stop. Do not infer or synthesize the missing value.

When orchestrator routing selects short path, promotion/folder initialization still occurs and MUST use `minor-audit` mode.

Lifecycle guardrails:
- `${relativeFile}` MUST resolve to a real potential markdown path before promotion.
- `${issue-num}` MUST be numeric after promotion and before branch or folder creation.
- Do not infer or synthesize the missing value.
- If `${relativeFile}` or `${issue-num}` is missing, placeholder text, or unverified, stop before final branch rename, active-folder creation, or active-folder authoring.

1) Use the same MCP tool-availability preflight described above and continue only when the required promotion tools are available.

2) Verify route metadata readiness in `artifacts/orchestration/orchestrator-state.json`, including selected `route_id`, required route metadata, and `${work-mode}`.

3) Create or verify the pre-issue branch:
- `${pre-issue-branch}`

4) Create the potential entry through `mcp__drm-harness__new_potential_entry` or `mcp__drm-harness__new_potential_bug_entry`.

5) Promote the potential document through `mcp__drm-harness__potential_to_issue` with the selected `${work-mode}` and capture the numeric `${issue-num}`. When the issue already exists, do not call `potential_to_issue`; verify the issue read-only and record `issue_adoption` with the existing number as `${issue-num}`. When the feature folder for that issue was also created and committed before this run, do not call `new_active_feature_folder` again in step 7; waive it in `issue_adoption.waived_tools` and record `issue_adoption.feature_folder_record` (`path` equal to `${feature-folder}`, `verified_via`, `verified_at`, `evidence`) after confirming the folder is in `HEAD`.

6) Rename the branch to the final branch:
- `${final-branch}`

7) Create the active feature folder through `mcp__drm-harness__new_active_feature_folder` with the selected `${work-mode}`.

7a) Verify minor-audit folder integrity before proceeding:
- `${feature-folder}/issue.md` exists and contains `- Work Mode: minor-audit`
- `${feature-folder}/issue.md` contains an explicit `## Acceptance Criteria` section
- `${feature-folder}/spec.md` does not exist
- `${feature-folder}/user-story.md` does not exist
- if any check fails, stop and remediate before planning

8) Delegate minimal-audit plan creation to `atomic_planner` with directive:
- `DIRECTIVE: MINIMAL-AUDIT PLAN REQUIRED`

8a) Resolve and persist `${plan-path}` before delegation:
- enumerate `${feature-folder}/plan*.md` files in deterministic filename order
- reuse the first existing `plan*.md` in `${feature-folder}` when present
- otherwise create exactly one canonical plan file path using the repository's
  feature-folder plan naming convention and reuse it for all revisions
- never default to `${feature-folder}/plan.md` when a timestamped scaffolded
  plan already exists
- if checkpoint state already contains a different `${plan-path}`, correct the
  checkpoint before planner delegation instead of creating another plan file

9) Require preflight validation via `atomic_executor` until:
- `PREFLIGHT: ALL CLEAR`

10) Execute plan Phase 0 only via executor and checkpoint evidence.

11) Branch:
- manual bootstrap: save state and stop ONLY when the initial user request explicitly opted into manual orchestration from the beginning,
- non-bootstrap: continue with constrained small-path development.

Automation rule:
- do not introduce manual bootstrap, human-operator validation, or any other manual handoff later in orchestration unless that initial explicit opt-in exists
- if automation cannot proceed, record blocked automated state instead of asking for manual intervention

12) Validate delivery via executor against `issue.md`, then run reduced audit/remediation loop until ready-to-merge.

## Committing Promotion Records

The promotion tools write records and run no git. An agent commits, pushes, and merges those records through the records route (issue #1296) without an orchestration checkpoint and without the owner running a command. The route admits only records: intake records under `.dev/potential/` (R1), new promoted folders under `.dev/active/` whose name carries an issue number and that are absent from `origin/main` (R2), `.md`, `.txt`, `.log`, `.json`, or `.xml` follow-ups in a finished folder, with `evidence/` files added only (R3), paths below `.claude/agent-memory/` (R4), and added or modified `.md` notes under `.dev/research/` or `docs/research/` (R5). A folder is finished when it is on `refs/remotes/origin/main` or under `completed/` and no live worktree checkpoint holds it open. `spec.md` and plan files of a finished folder are not records.

1. Create a branch named `records/<yyyy-MM-dd>-<slug>` in its own worktree from `origin/main`: `git worktree add -b records/<yyyy-MM-dd>-<slug> <abs> origin/main`. Write no orchestration checkpoint in it.
2. Stage with `git -C <abs> add -- <files or directories>`; a directory operand such as `.dev/potential` or `.dev/active/<folder>` (no trailing slash) is expanded and every file it adds must be a record.
3. Commit with `git -C <abs> commit -F <file>`, `-m <message>`, `--message`, `--file`, or `--trailer`, either pathless over a records-only staged index or path-limited with `-- <paths>`. Use `-F <file>` for a message that would name a promotion tool, because those names in command text trip the promotion hook.
4. Push with `git -C <abs> push -u origin <branch>`.
5. Open the pull request through `pr-author` with the prompt lines `branch: <branch>` and `base: main`, each exactly once; see `## Checkpoint-Free Records Delegation (issue #1296)` in the pr-author skill.
6. After CI passes, merge with `gh pr merge <N> --merge --match-head-commit <sha>`. The hook accepts the merge without the head pin, but this policy requires `--match-head-commit`; `--admin` is refused.

A gate that declines the route names one `RECORDS_ONLY_*` code (or `RECORDS_ONLY_DELEGATION_*` for the pr-author delegation) after its existing deny text. A just-merged folder reads as unfinished while `origin/main` is stale; run `git fetch origin main`, then retry.

## Required Outputs for Downstream Handoffs

Before delegating research/spec/planning, provide:
- `${feature-folder}/issue.md`
- `${feature-folder}/spec.md` (or expected target path)
- `${feature-folder}/user-story.md` (or explicit `NONE`)
- latest research artifact path(s)
- constraints/APIs/invariants to preserve

Mode-aware expectations:
- For `minor-audit`, the explicit `## Acceptance Criteria` section in `issue.md` is the primary acceptance-criteria source and `spec.md`/`user-story.md` may be intentionally absent by design.
- For `minor-audit`, do not infer acceptance criteria from other `issue.md` sections such as verification notes, next steps, or severity checklists.
- For `minor-audit`, `spec.md`/`user-story.md` must be treated as integrity failures when they appear unexpectedly in the active folder.
- For `full-feature`, `spec.md` and `user-story.md` are expected alongside `issue.md`.
- For `full-bug`, `spec.md` is expected alongside `issue.md`; `user-story.md` should be absent unless the requirements explicitly justify it.

Selected-mode persistence requirements:
- Producer outputs MUST persist exactly one marker in `issue.md` metadata above the first `##` heading:
	- `- Work Mode: minor-audit`
	- `- Work Mode: full-feature`
	- `- Work Mode: full-bug`
- Persisted marker MUST represent selected mode after eligibility checks, not requested mode.
- If a legacy requested `full` path is accepted, tooling MUST normalize it to `full-feature` before persistence.
- If a requested `minor-audit` path is rejected by eligibility checks, tooling MUST fail closed to `full-feature`, emit the downgrade reason, and persist `- Work Mode: full-feature`.
