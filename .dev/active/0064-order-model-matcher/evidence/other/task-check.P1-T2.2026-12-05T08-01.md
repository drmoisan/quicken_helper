# Task Check P1-T2 (common.schema.json)

Timestamp: 2026-12-05T08-01
Command: poetry run python SCRATCH/issue-64-merge-schema.py (rebuild from git show :1:, :2:, :3: and assert); grep -cE conflict-marker pattern; npx prettier --check contracts/sidecar-protocol/v1/common.schema.json
EXIT_CODE: 0
Output Summary: file rebuilt as base plus the ours insertion (nine #64 `$defs`) followed by the theirs insertion (five #67 `$defs`) at the single shared insertion point after `storage_status`; both sides were verified as pure insertions at that point. json.loads succeeded; the merged `$defs` key set (40) equals the union of ours (35) and theirs (31). Conflict-marker lines: 0.

## Changed files

- contracts/sidecar-protocol/v1/common.schema.json

## Selection and rule

Deferred to P1-T10 (`### Task Checks During the Merge`): the tree does not import or type check while other files hold markers. Contract tests that read the path: `tests/sidecar/test_sidecar_contract.py`, `tests/desktop/contracts/protocol-v1.contract.test.ts`.

## Deviation (Prettier)

`npx prettier --check` on this file exits 1. The file is outside the `format:check` scope of `package.json` (which covers `desktop`, `tests/desktop`, and root config files only), and the pre-merge #64 version (`git show HEAD:`) also does not match Prettier output (197 lines differ), so the Prettier parenthetical of the acceptance cannot hold for either parent. The file was not reformatted, so its layout stays that of both parents; the substantive acceptance (no marker line, parses as JSON, key-set union) is met and recorded above.
