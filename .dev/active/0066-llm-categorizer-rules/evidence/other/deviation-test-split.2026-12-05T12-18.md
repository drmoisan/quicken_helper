# Deviation: Test-Support Split ([P4-T3] size contingency)

Timestamp: 2026-12-05T12-18

Command: `git status --short contracts tests desktop quicken_helper`

EXIT_CODE: 0

Output Summary: the size contingency of [P4-T3] was applied to three files. The list below states each split and its reason.

## Splits

- `tests/sidecar/sidecar_harness.py` (above 500 logical lines before this change): the six `categorize.*` names are not written into the file. `D3_METHODS` is built from the existing list plus `CATEGORIZE_METHODS` and sorted. The file grows by three lines (one import, one list element, one sort call) and stays in the 500-line guidance tier.
- `CATEGORIZE_METHODS` is defined in `tests/sidecar/categorize_methods.py` and re-exported by `tests/sidecar/categorize_harness.py`. The plan names `categorize_harness.py` as the defining module; that module imports `sidecar_harness`, so defining the list there and importing it from `sidecar_harness.py` would create an import cycle.
- `tests/sidecar/test_sidecar_contract.py` (471 lines before this change): the service construction and the six drive steps are in `ContractCategorizer` of `tests/sidecar/categorize_harness.py`. The contract test gains the import, the `LONG_RUNNING` entry, two `Session` attributes, the `categorization` service field, and one drive call, and stays below 500 lines.
- `tests/desktop/contracts/protocol-v1.contract.test.ts` (645 lines before this change): the six typed fixtures are in `tests/desktop/contracts/categorize-fixtures.ts` and are spread into `methodFixtures`. The contract test gains one import and one spread line and stays below the 700-line advisory tier.

## Related split recorded in the [P4-T2] task check

- `quicken_helper/categorization/matched_items.py` holds the pure join of orders and matches to item references, with its test `tests/categorization/test_matched_items.py`, so that `handlers_categorize.py` stays below 500 logical lines and the sidecar module count stays at the [P0-T1] value plus two.
