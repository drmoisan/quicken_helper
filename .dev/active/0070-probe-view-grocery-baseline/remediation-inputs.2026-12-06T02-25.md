# Remediation Inputs: probe-view-grocery-baseline (#70), fast-mode merge conflict

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: proportionate

- Base: `origin/epic/all-in-one-helper-integration` at `ed1222128dbf7eddd84ddfe135d66a0e1b672bc3` (moved past the merge base `337f4ebd77681bc6b1e7e9e1abd90e5378ebdb0c`: the tip now carries #65, #68, and #69).
- Feature head: `334ac09720c9b2dcd90abd7a1d6fde7488d0ee80` (review PASS at `548cc8f`; later commits change only feature-folder files).
- Trigger: the epic orchestrator's fast-mode direct merge of the reviewed head into the integration branch does not apply cleanly. Fan-In merge-conflict handling applies: merge the integration tip into the feature branch, keep both sides, run final QA on the merged head, and re-establish the concurrent review at the merged head.

## Blocking Findings

### Finding 1: fast-mode-merge-conflict

- Severity: Blocker
- Files (conflicted in `git merge --no-ff --no-commit origin/epic/all-in-one-helper-integration`, captured before `git merge --abort`):
  - `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md`
  - `desktop/shared/protocol/v1-methods.ts`
  - `quicken_helper/sidecar/dispatcher.py`
  - `quicken_helper/storage/catalog.py`
  - `tests/desktop/contracts/protocol-v1.contract.test.ts`
  - `tests/desktop/renderer/app.test.tsx`
  - `tests/desktop/shared/ipc/channels.test.ts`
  - `tests/sidecar/sidecar_harness.py`
  - `tests/sidecar/test_sidecar_context.py`
  - `tests/sidecar/test_sidecar_contract.py`
  - `tests/sidecar/test_sidecar_main.py`
  - `tests/storage/test_storage_catalog.py`
- Description: the integration branch added the Target and Walmart order sync (#69) after the previous sync merge. Both sides add registrations to the protocol method table, the sidecar dispatcher, the storage catalog, the method-count pins of the contract and channel tests, the sidecar test harness and tests, and the App tests, so the merge stops on 12 files. Auto-merged files (`jest.config.cjs`, `quicken_helper/sidecar/context.py`, `tests/desktop/shared/protocol/v1-methods.test.ts`, `tests/storage/test_storage_selection.py`, `tests/storage/test_storage_postgres_integration.py`, agent-memory files) must also be checked for a correct union.
- Resolution: complete the merge with `git merge --no-ff` of `origin/epic/all-in-one-helper-integration`, keeping both sides in every conflicted file. The method registrations, dispatcher entries, catalog entries, method counts, and tests of #65, #68, #69, and #70 all remain, in the ordering rule each table already uses; method-count pins equal the union count. Merged code of other features changes only as far as the union requires. The agent-memory file keeps both sides. Then run the sync check (phase-gate form over the test selection of the paths the merge changed on either side since the merge base), the full final QA loop on the merged head with coverage compared with the `Phase 0 baseline`, the file-size check of `desktop/shared/protocol/v1-methods.ts` (at most 800 lines; split type-only content into a sibling module if needed), and rewrite the self-review for the merged head. A merged-interface conflict that changes no user-visible scope is resolved here; one that changes user-visible scope stops the cycle.
Remediability: autonomous
Remediability-Evidence: Both sides are committed and fetched; the conflicts are additive registrations in files of this branch's diff and of the integration branch, resolvable and verifiable locally with the existing toolchain.
Finding-Scope: contained

## Non-Blocking Notes

- Pending integration CI, non-blocking under `child_ci: integration_only`: `Privacy scan` (S-25), `Desktop packaging smoke`, and `Postgres integration (Linux)`.
- New commit messages carry no `Claude-Session:` line and no session URL (OD-29); they end with the Co-Authored-By line only.
