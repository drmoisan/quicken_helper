# Remediation Inputs: probe-view-grocery-baseline (#70), integration sync

Review-Verdict: REMEDIATION_REQUIRED
Remediation-Path: full
Remediation-Mode: proportionate

- Base: `origin/epic/all-in-one-helper-integration` at `337f4eb9` (moved past the merge base `31e0ea028d6401993e8132d82cf971756691e0bc`: children #65 and #68 merged).
- Feature head: `48ab203bb1d96b58bc09a2338afcdaf6a74c2624` (remediation cycle 1 complete, not yet re-audited).
- Trigger: the epic kickoff requires a `--no-ff` merge of the integration branch, keeping both sides, before the final review, with final QC on the merged head.

## Blocking Findings

### Finding 1: integration-sync-merge-conflict

- Severity: Blocker
- Files (conflicted in `git merge --no-ff --no-commit origin/epic/all-in-one-helper-integration`, captured before `git merge --abort`):
  - `.claude/agent-memory/feature-review/MEMORY.md`
  - `.claude/agent-memory/feature-review/project_all_in_one_epic_review_checks.md`
  - `contracts/sidecar-protocol/v1/examples/system.handshake.response.json`
  - `desktop/renderer/app.tsx`
  - `desktop/shared/protocol/v1-methods.ts`
  - `jest.config.cjs`
  - `quicken_helper/sidecar/context.py`
  - `quicken_helper/sidecar/dispatcher.py`
  - `quicken_helper/storage/catalog.py`
  - `tests/desktop/contracts/protocol-v1.contract.test.ts`
  - `tests/desktop/shared/ipc/channels.test.ts`
  - `tests/desktop/shared/protocol/v1-methods.test.ts`
  - `tests/sidecar/test_sidecar_context.py`
  - `tests/sidecar/test_sidecar_contract.py`
  - `tests/storage/test_storage_catalog.py`
- Description: the integration branch added the Amazon export adapter (#65: `orders.amazon.import`, `handlers_orders_amazon.py`, `AmazonImportPanel`) and the split builder and review view (#68: `quicken_helper/splits`, `review.*` methods, `handlers_review.py`, `payloads_review.py`, `v1-review.ts`, `ReviewView`). Both sides add registrations to the same method tables, the handshake method list, the sidecar context, the dispatcher, the storage catalog, the App view list, and the Jest per-file threshold map, so the merge stops on 15 files.
- Resolution: complete the merge with `git merge --no-ff` of `origin/epic/all-in-one-helper-integration`, keeping both sides in every conflicted file: every grocery registration of this branch and every Amazon and review registration of the integration branch, in the ordering rule each table already uses. Agent-memory files take the union of both sides. Then run the sync check (phase-gate form over the test selection of the paths the merge changed on either side since the merge base) and the full final QA loop on the merged head, with coverage compared with the `Phase 0 baseline`, and rewrite the self-review for the merged head. Keep the residual-risk note of Finding 4 of the first review: if #68 or #65 changed `OrdersView.tsx` or `app.tsx` start-up behavior, re-run `tests/desktop/renderer/app.startup-busy.test.tsx` on the merged head and record the result. A merged-interface conflict that changes no user-visible scope is resolved here; one that changes user-visible scope stops the cycle.
Remediability: autonomous
Remediability-Evidence: Both sides are committed and fetched; the conflicts are additive registrations in files of this branch's diff and of the integration branch, resolvable and verifiable locally with the existing toolchain.
Finding-Scope: contained

## Non-Blocking Notes

- Remediation cycle 1 (findings of `remediation-inputs.2026-12-06T00-08.md`) is complete at `48ab203`; its re-audit runs on the merged head after this cycle.
- Pending integration CI, non-blocking under `child_ci: integration_only`: `Privacy scan` (S-25), `Desktop packaging smoke`, and `Postgres integration (Linux)`.
