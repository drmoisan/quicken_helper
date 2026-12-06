# Coverage per File ([P6-T3], after pass 4)

Timestamp: 2026-12-06T00-18
Command: sh SCRATCH/issue-69-cov-run.sh (runs python SCRATCH/issue-69-coverage.py --files <every production file this feature added or modified, minus the type-only modules>; --compare phase0 quicken_helper/sidecar/dispatcher.py quicken_helper/sidecar/context.py quicken_helper/storage/catalog.py; --compare phase0-jest <the modified TypeScript files>) over the reports of `final-qc-pytest.2026-12-06T00-18.md` and `final-qc-jest.2026-12-06T00-18.md`
EXIT_CODE: 0
Output Summary:
- Re-run after the pass-4 gates; the production file set is unchanged since `coverage-per-file.2026-12-06T00-06.md` (pass 4 changed tests only), and every per-file figure in that artifact's table is reproduced by this run. This artifact supersedes it as the current record.
- File set: `git diff --name-status BASE HEAD -- quicken_helper desktop` (BASE = 31e0ea0) plus `git status --porcelain` (the new `quicken_helper/orders/adapters/shape_errors.py`): 66 production files; 4 type-only (`desktop/main/ports.ts`, `desktop/shared/ipc/bridge-api.ts`, `desktop/shared/protocol/v1-order-sync.ts`, `desktop/shared/protocol/v1-categorize.ts`; no runtime statement, no coverage entry); 62 measured.
- `--files`: 62 PASS, 0 FAIL (85% line, 75% branch). 60 files at 100% line and 100% branch; `quicken_helper/orders/adapters/receipts/parser.py` line 100.00%, branch 97.50%; `quicken_helper/orders/adapters/receipts/reconcile.py` line 98.80%, branch 89.71%.
- `--compare phase0`: no FAIL line; `dispatcher.py`, `context.py`, `catalog.py` each 100/100 -> 100/100.
- `--compare phase0-jest`: no FAIL line; `v1-methods.ts`, `channels.ts`, `create-bridge.ts`, `ipc-handlers.ts`, `index.ts`, `json-rpc-client.ts`, `sources.ts`, `notification-forwarder.ts`, `useSidecarTask.ts` each 100/100 -> 100/100.
- Repo-wide: Python line 99.68% (Phase 0 99.59%), branch 98.48% (Phase 0 98.44%); Jest 100/100 (Phase 0 100/100).
