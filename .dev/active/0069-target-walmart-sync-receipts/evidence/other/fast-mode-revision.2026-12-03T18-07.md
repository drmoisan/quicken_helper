Timestamp: 2026-12-03T18-07
Plan: .dev/active/0069-target-walmart-sync-receipts/plan.2026-12-03T12-09.md
Spec: .dev/active/0069-target-walmart-sync-receipts/spec.md

Reason: the epic is planned in fast mode (`fast_mode: true`, `child_ci: integration_only`). This child opens no pull request and has no per-child CI run. The edits below change wording only. No task was added, removed, or reordered: the plan holds 38 tasks before and after, in the same order. The existing `PREFLIGHT: ALL CLEAR` (round 2, `evidence/other/preflight-clearance.2026-12-03T18-00.md`) is kept.

Tier evidence: `evidence/baseline/test-cadence-tier.2026-12-03T18-05.md` (resolve with `-ChildCi integration_only` and `-FastMode`; exit 3, TIER_CONFIG_MISSING). `Runtime tiers: pytest=CURRENT jest=CURRENT`, unchanged from the earlier resolution.

Validation: `mcp__drm-copilot__validate_orchestration_artifacts` with artifact_type `plan` returned `ok: true` after the edits.

## Plan edits

1. Preamble `Inputs`: the tier evidence reference names `test-cadence-tier.2026-12-03T18-05.md` and its resolve options in place of the 17-10 file.
2. `## Execution Terms`, `Runtime tiers` bullet: the tier statement reads `pytest=CURRENT jest=CURRENT` in the form of the `Runtime tiers:` line and names the fast-mode child state. The list of full-suite tasks is unchanged.
3. `## Execution Terms`, `Route` bullet: the sentence on orchestrator collection of CI evidence on the pull request head in a `ci-run` artifact is replaced by a statement that the child opens no pull request, has no per-child CI run, and that the named CI evidence is `(pending integration CI)`.
4. [P1-T4] acceptance: the `Desktop packaging smoke` sentence names the epic integration pull request, is marked `(pending integration CI)`, and is stated to be outside the task's acceptance. The local conditions (`poetry check --lock`, the diff and status check, the four recorded facts) are unchanged.
5. [P6-T5] task text: the `pr-statements` artifact is addressed to the author of the epic integration pull request; the CI checks are listed as `(pending integration CI)` and read on the integration pull request; the session-link rule names the integration pull request body. The artifact, its entries, and its acceptance are unchanged.
6. [P6-T6] acceptance: the rows for the CI-dependent Definition of Done items are marked `(pending integration CI)` and stay unchecked, in place of naming a `ci-run` artifact.
7. `Runtime tier rule` paragraph: restates the tier line as `Runtime tiers: pytest=CURRENT jest=CURRENT`.
8. `## Acceptance Traceability`, closing sentence: the two CI-dependent Definition of Done items are `(pending integration CI)` and are not checked off by this child.
9. `## Pre-Mortem`, `CI-only behavior` bullet: the `Desktop packaging smoke` observation is marked `(pending integration CI)` on the integration pull request.
10. `## Test Plan`, `Integration` bullet: names the `CI` run on the epic integration pull request, `(pending integration CI)`.
11. `## Open Questions / Notes`: owner questions are carried to the epic integration pull request.

## Spec edits

1. `## Definition of Done`, `Desktop packaging smoke` item: the suffix `(CI-dependent)` is replaced by `(pending integration CI)`.
2. `## Definition of Done`, `Privacy scan` item: the suffix `(CI-dependent)` is replaced by `(pending integration CI)`.

## Not changed

- No criterion under `## Acceptance Criteria` of `spec.md` or of `user-story.md` depends on CI; each is verified by a local unit or contract test.
- The Definition of Done items of `spec.md` that name the pull request body (the `pypdf` statement and risk K1) depend on a pull request body and not on a CI result; their text is unchanged. Under fast mode they apply to the epic integration pull request, for which [P6-T5] records the statements.
