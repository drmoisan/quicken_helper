# Regression Record: Value-Equal Rows (Issue #49, S-1, U-1)

Timestamp: 2026-12-03T11-09
Command: sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh jest tests/desktop/renderer/merge/valueEqualRows.test.tsx --verbose
EXIT_CODE: 0
Output Summary: 1 suite, 3 tests passed.

Fixture: the list result holds two unmatched bank rows at indices 0 and 1 with identical date, amount, and payee (their `nonmatch_reason` values differ), and one Excel row at index 0. The pair test asserts that the two rendered rows have equal cell text.

| Test node | Asserted parameters |
|---|---|
| `tests/desktop/renderer/merge/valueEqualRows.test.tsx::value-equal unmatched rows pair sends bank_index 1 for the second value-equal row` | `match.transactions.pair` params exactly `{ bank_index: 1, excel_index: 0 }` |
| `tests/desktop/renderer/merge/valueEqualRows.test.tsx::value-equal unmatched rows unpair sends bank_index 1 after the pair is reported` | `match.transactions.unpair` params exactly `{ bank_index: 1 }` |
| `tests/desktop/renderer/merge/valueEqualRows.test.tsx::value-equal unmatched rows why not matched sends explain_bank_index 1` | `match.transactions.list` params `{ include_reasons: true }`; the status region shows `reason for index 1` |

Reconciliation: the merged protocol has no `explain_bank_index` parameter (see `evidence/baseline/upstream-contracts.2026-12-03T10-38.md` and `evidence/other/deviation-upstream-reconciliation.2026-12-03T10-38.md`). "Why not matched?" requests the list with reasons and reads `nonmatch_reason` from the bank row whose `index` equals the stored index 1. The test therefore asserts the request parameters and that the displayed reason is the one for index 1, not index 0. No field is `ABSENT`, so the disabled-button fallback does not apply.
