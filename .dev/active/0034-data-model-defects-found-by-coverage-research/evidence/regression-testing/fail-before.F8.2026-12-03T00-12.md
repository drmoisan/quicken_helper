# Fail-Before: F8 ([P4-T1])

Timestamp: 2026-12-03T00-12
Command: sh SCRATCH/issue-34-f8-failbefore.sh — places the committed `quicken_helper/gui_viewers/helpers.py` (`git show HEAD:...`) in the working tree, runs env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest tests/gui_viewers/test_helpers.py -rA, then restores the fixed file from a SCRATCH copy
EXIT_CODE: 1
ExpectedExitCode: 1
Output Summary: 1 failed, 35 passed against the pre-fix `helpers.py`. `test_apply_multi_payee_filters_calls_filter_once_per_query` fails with AssertionError: the stub recorded `['coffee', 'coffee', 'coffee', 'tea', 'tea', 'tea']` (one call per input transaction per query) instead of `['coffee', 'tea']`. After the run, `git diff --stat` shows the fixed `helpers.py` restored (19 insertions, 8 deletions).

Note: [P4-T1] is a single task that adds the test and the fix; the test was written and this run was taken against the committed production file so that fail-before evidence exists for F8.

## Failing tests

| Node ID | Exception | Observed |
|---|---|---|
| tests/gui_viewers/test_helpers.py::test_apply_multi_payee_filters_calls_filter_once_per_query | AssertionError | `assert ['coffee', 'c... 'tea', 'tea'] == ['coffee', 'tea']`; left contains 4 more items |
