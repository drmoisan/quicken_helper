# phase-12-cross-reference-registry — Spec

- **Issue:** #38
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-03T02-00
- **Status:** Draft
- **Version:** 0.2
- **Work Mode:** full-feature
- **Research:** `.dev/active/0038-phase-12-cross-reference-registry/research/2026-12-03T02-00-phase-12-cross-reference-registry-research.md`

## Overview

The remediation roadmap (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.1, "Cross-reference registry", not started, with no design beyond its title. The research for this issue found that transaction pairings already have one authoritative store (`MatchSession._pairs_ix`), that a second, stale copy exists (`MatchSession._auto_pairs_cache`), that the one-to-one rule is hand-written twice (`MatchSession.manual_match` and `CategoryMatchSession.manual_match`) and is missing from `CategoryMatchSession.auto_match`, that reverse lookups scan every pair, and that no JSON-ready form of pairing state exists for the planned sidecar API.

This feature adds one generic, pure, in-memory one-to-one link store, `CrossReferenceRegistry`, in `quicken_helper/controllers/cross_reference_registry.py`, and makes it the only pairing store inside `MatchSession` (keyed by list position) and `CategoryMatchSession` (keyed by category name). It adds read-only, plain-data accessors to `MatchSession` for a future sidecar layer.

## Scope Revisions

The early draft in `issue.md` is revised as follows. Where this section and `issue.md` differ, this section governs.

| Draft item | Revision | Reason |
|---|---|---|
| Registry owned by the `DataSession` controller | Not delivered. Each matching session owns its own registry instance; `quicken_helper/controllers/data_session.py` is unchanged. | The sessions are the single source of truth for pairings. A registry on `DataSession` would be a second copy beside the session state, which the draft's own constraint forbids. `DataSession` does not create or own matching sessions; moving ownership requires editing `quicken_helper/gui_viewers/merge_tab.py`, a file-size baseline file that may not grow. |
| "Tabs and exporters read from it instead of recomputing pairings" | Not delivered. | No tab or exporter recomputes pairings; all consumers read `MatchSession.pairs`, which is derived from the session store on demand. The change would require a `merge_tab.py` edit. |
| "Reload of the same QIF file preserves registry links" | Deferred to a later issue. | Pairings are discarded today because `MergeTab._m_load` creates a new `MatchSession` on each load. Preservation needs a `merge_tab.py` change and a stable Excel key carried onto each transaction (the Excel group identifier `gid`, which `map_group_to_excel_txn` currently drops). |
| "Unit and property-based tests" | Property-based tests are replaced by parametrized operation-sequence tests that assert the registry invariant after every step. | `hypothesis` is not installed and no new dependency is permitted in this feature. |
| "Existing matching behavior unchanged" | Unchanged, with one accepted exception: `CategoryMatchSession.auto_match` no longer leaves two Excel categories mapped to the same QIF category (rule in `## Behavior`). The `mapping` attribute becomes a property with snapshot semantics. | A one-to-one store cannot represent the many-to-one state that the current `auto_match` can produce. The repository has no production caller of `CategoryMatchSession`, so the `mapping` change has no in-repository caller to update other than tests. |
| "Links by stable keys" between Quicken transactions, Excel rows, and category mappings | Keys are list positions for transactions and names for categories. | Value-equal `QTransaction` duplicates are legal, `apply_excel_splits` changes the hashed fields of matched transactions, and the Excel `gid` does not reach `ExcelTransaction`. List position is the only identity that is unique under duplicates and unaffected by `apply_excel_splits`. No per-transaction category link exists as a relation. |

## Behavior

### Registry semantics (`CrossReferenceRegistry[L, R]`)

The registry holds a set of pairs `(left, right)` under the invariant that each left value appears in at most one pair and each right value appears in at most one pair. It is generic over a hashable left type `L` and a hashable right type `R`. It keeps two internal dictionaries, right-by-left and left-by-right, which are exact inverses of each other after every public operation.

Public operations and their exact semantics:

| Operation | Semantics |
|---|---|
| `__init__()` | Creates an empty registry. |
| `link(left, right) -> None` | Creates the pair `(left, right)`. Any existing pair that holds `left` and any existing pair that holds `right` are removed first, so the result holds exactly one pair for each of the two values. Linking a pair that already exists is a no-op: contents and snapshot order are unchanged. Raises `ValueError` when `left` or `right` is `None`, with the registry unchanged. |
| `unlink_left(left) -> R \| None` | Removes the pair that holds `left` and returns its right value. When `left` is absent, returns `None` and changes nothing. |
| `unlink_right(right) -> L \| None` | Removes the pair that holds `right` and returns its left value. When `right` is absent, returns `None` and changes nothing. |
| `right_of(left) -> R \| None` | Returns the partner of `left`, or `None` when absent. Does not mutate. |
| `left_of(right) -> L \| None` | Returns the partner of `right`, or `None` when absent. Does not mutate. |
| `has_left(left) -> bool` / `has_right(right) -> bool` | Membership on each side. |
| `clear() -> None` | Removes every pair. |
| `replace_all(pairs: Iterable[tuple[L, R]]) -> None` | Reads the iterable once and validates the whole input before any change. When any left value occurs more than once, or any right value occurs more than once, or any value is `None`, raises `ValueError` and leaves the registry unchanged; this includes an input that repeats an identical pair. The error message contains the `repr` of the first offending value in input order. On success the contents equal the input pairs, in input order. |
| `snapshot() -> list[tuple[L, R]]` | Returns a new list of `(left, right)` tuples. Mutating the returned list does not change the registry, and later registry operations do not change a previously returned list. |
| `__len__() -> int` | Number of pairs. |

Snapshot ordering rule: the snapshot lists pairs in the insertion order of their left value. A `link` whose `left` already holds a pair keeps that left value's position and changes only its right value. A `link` whose `left` is new appends the pair at the end. A left value removed by `unlink_left`, `unlink_right`, `clear`, or eviction by `link`, and linked again later, is appended at the end. Two registries that receive the same operation sequence produce equal snapshots.

Snapshot form: the snapshot contains only the stored keys. When `L` and `R` are `int` or `str`, `json.dumps(registry.snapshot())` succeeds, and `json.loads` of the result is a list of two-element lists equal, element by element, to the snapshot.

The module is pure: it imports only from the Python standard library, and performs no file, network, GUI, or logging I/O.

### `MatchSession` (`quicken_helper/controllers/match_session.py`)

- The session holds a `CrossReferenceRegistry[int, int]` that maps a bank index (position in `bank_txns`) to an Excel index (position in `excel_txns`). It is the only instance attribute that holds pairing state. `_pairs_ix` and `_auto_pairs_cache` are removed. The local `used_excel` set in `auto_match` is replaced by a `has_right` check on the registry.
- `auto_match(min_score=None)` clears the registry, then applies the existing greedy rule unchanged (amount bucket, `compare_txn` scoring, `_sort_key_for_match` tie-break, threshold). It returns a new list equal to `pairs` after the call.
- `manual_match(bank_index, excel_index)` validates both indices as today and calls `link`. Observable result is unchanged: any pair holding either index is replaced.
- `manual_unmatch(bank_index=None, excel_index=None)` validates each supplied index as today and removes by bank index and by Excel index; both are honored when both are supplied; neither supplied is a no-op.
- `pairs`, `unmatched_bank`, `unmatched_excel`, and `nonmatch_reason` return the same values as today for the same operation sequence. `pairs` is sorted by bank index.
- New read-only accessors, none of which mutate session state:

| Accessor | Contract |
|---|---|
| `excel_index_for(bank_index: int) -> int \| None` | Returns the Excel index paired with `bank_index`, or `None` when unpaired. Raises `IndexError` with the message `bank_index out of range: <n>` when `bank_index` is outside `range(len(bank_txns))`. |
| `bank_index_for(excel_index: int) -> int \| None` | Returns the bank index paired with `excel_index`, or `None` when unpaired. Raises `IndexError` with the message `excel_index out of range: <n>` when `excel_index` is outside `range(len(excel_txns))`. |
| `pair_indices() -> list[tuple[int, int]]` | Returns a new list of `(bank_index, excel_index)` tuples sorted by bank index. |
| `pairing_snapshot() -> list[dict[str, int]]` | Returns a new list of dictionaries, each with exactly the keys `"bank_index"` and `"excel_index"` and `int` values, sorted by bank index. The value passes `json.dumps` and round-trips through `json.loads` to an equal value. |

### `CategoryMatchSession` (`quicken_helper/controllers/category_match_session.py`)

- The session holds a `CrossReferenceRegistry[str, str]` that maps an Excel category name (left) to a QIF category name (right). It is the only instance attribute that holds mapping state.
- `mapping` is a property. The getter returns a new `dict[str, str]` in registry snapshot order; mutating the returned dictionary does not change the session. The setter accepts a `Mapping[str, str]`, replaces the whole mapping through `replace_all`, and raises `ValueError` with the session unchanged when two keys map to the same value. The setter does not validate names against `excel_cats` or `qif_cats` (current behavior of attribute assignment).
- `manual_match(excel_name, qif_name)`: validation order and return values are unchanged (`(False, "Excel category not in list.")`, `(False, "QIF category not in list.")`, `(True, "Matched.")`); a successful call uses `link`.
- `manual_unmatch(excel_name)` returns `True` when a mapping existed and was removed, otherwise `False`.
- `unmatched()` returns the same lists as today.
- `apply_to_excel(...)` maps each cell key to `right_of(key)` when that is not `None`, otherwise to the key itself. Behavior for the `""` key (missing or NaN cells) is unchanged.
- Accepted behavior change in `auto_match(threshold=0.84)`: the mapping is not cleared first (unchanged). For each `(qif_name, excel_name, score)` pair returned by `fuzzy_autopairs`, in returned order, the session calls `link(excel_name, qif_name)`. Consequently, any existing entry for `excel_name` is replaced (unchanged), and any existing entry `E -> qif_name` with `E != excel_name` is removed (new). After `auto_match`, no two Excel names map to the same QIF name. Example: with `mapping == {"E1": "Q"}` and `fuzzy_autopairs` returning `[("Q", "E2", 0.9)]`, the result is `{"E2": "Q"}`; before this change it was `{"E1": "Q", "E2": "Q"}`.

## Inputs / Outputs

- Inputs: none new. No CLI flag, file, environment variable, or configuration key is added.
- Outputs: no new artifact or log destination. Existing `MatchSession` log messages are kept; the auto-match completion count is read from the registry.
- Versioning or backward-compatibility constraints: `CategoryMatchSession.mapping` changes from a mutable attribute to a property with snapshot semantics. Item assignment through the returned dictionary no longer changes session state. Whole-dictionary assignment keeps working for one-to-one input. No production code in the repository uses `CategoryMatchSession`.

## API / CLI Surface

- New module `quicken_helper/controllers/cross_reference_registry.py` with class `CrossReferenceRegistry`, as specified in `## Behavior`.
- New `MatchSession` methods: `excel_index_for`, `bank_index_for`, `pair_indices`, `pairing_snapshot`.
- Changed `CategoryMatchSession.mapping`: attribute to property with setter.
- Generic syntax: the project floor is Python 3.12 (`requires-python = ">=3.12"`, Pyright `pythonVersion = "3.12"`), so PEP 695 type-parameter syntax is permitted. The plan chooses between PEP 695 syntax and `TypeVar`; either choice must pass Pyright strict with zero errors.

Example:

```python
registry: CrossReferenceRegistry[int, int] = CrossReferenceRegistry()
registry.link(0, 2)
registry.link(1, 2)          # evicts (0, 2)
registry.snapshot()          # [(1, 2)]
registry.left_of(2)          # 1
registry.unlink_left(0)      # None, no change
```

## Data & State

- Invariant: the registry's two internal dictionaries are exact inverses after every public operation; `len(registry)` equals the size of each.
- Caching: `MatchSession._auto_pairs_cache` is removed. No cache of pairing state remains.
- Persistence: none. Pairing state is in memory only and is discarded with the session, as today.
- Migration or backfill: none.

## Constraints & Risks

- Production files: the design adds `quicken_helper/controllers/cross_reference_registry.py` and changes `quicken_helper/controllers/match_session.py` and `quicken_helper/controllers/category_match_session.py`. This spec states no count or complete set of changed production files: the research record's numeric derivation evidence does not declare an exhaustive repository search scope, so a production-file count assertion is omitted. The plan derives the production-file set for topology selection.
- Files that are not edited: `quicken_helper/gui_viewers/merge_tab.py`, `tests/gui_viewers/test_merge_tab.py`, `scaling.py`, `app.py`, `convert_tab.py`, `pyproject.toml`, `poetry.lock`, `config/file-size-baseline.json`, and every file under `.github/`.
- No new dependency, coverage exclusion, `# pragma: no cover`, `# noqa`, `# type: ignore`, or `# pyright:` suppression. No temporary files in tests (`tmp_path`, `tmp_path_factory`, `tempfile`).
- Risk: `match_session.py` branch coverage could fall if a registry-backed branch is untested. Mitigated by AC-22 and AC-23.
- Risk: the `mapping` property change could be read as an unannounced public API change. Mitigated by `## Scope Revisions` and a statement in the pull request body (AC-26).

## Implementation Strategy

- New: `quicken_helper/controllers/cross_reference_registry.py` (`CrossReferenceRegistry`), with class and method docstrings and intent comments per `.claude/rules/self-explanatory-code-commenting.md`.
- Modified: `quicken_helper/controllers/match_session.py` and `quicken_helper/controllers/category_match_session.py` as specified in `## Behavior`.
- Tests:
  - new `tests/controllers/test_cross_reference_registry.py`
  - new `tests/controllers/test_match_session_registry.py`
  - edited `tests/controllers/test_category_match_session.py`
- Dependency changes: none.
- Logging: no new log statements are required; existing `MatchSession` messages are retained.
- Rollout: none; the change is internal to the controllers package.

## Acceptance Criteria

Evidence paths are relative to `.dev/active/0038-phase-12-cross-reference-registry/` and use only `evidence/baseline/`, `evidence/regression-testing/`, `evidence/qa-gates/`, and `evidence/other/`.

### Registry

- [x] AC-1: `quicken_helper/controllers/cross_reference_registry.py` defines `CrossReferenceRegistry`, generic over `L` and `R`, with the public operations `link`, `unlink_left`, `unlink_right`, `right_of`, `left_of`, `has_left`, `has_right`, `clear`, `replace_all`, `snapshot`, and `__len__` with the signatures in `## Behavior`. Verification: code review of the module, and unit tests in `tests/controllers/test_cross_reference_registry.py` that call each operation.
- [x] AC-2: `link` and both-direction lookup: after `link(l, r)`, `right_of(l) == r`, `left_of(r) == l`, `has_left(l)` and `has_right(r)` are true, and absent values return `None` and `False`. Verification: unit tests.
- [x] AC-3: `link` eviction: tests cover eviction of the prior partner on the left only, on the right only, and on both sides at once (the result holds exactly `(l, r)` and both former partners are absent from their sides), and relinking an existing pair leaves contents and snapshot order unchanged. Verification: unit tests.
- [x] AC-4: `link` with `None` as either argument raises `ValueError` and leaves the registry unchanged. Verification: unit tests with `pytest.raises` and a snapshot comparison.
- [x] AC-5: `unlink_left` and `unlink_right` return the removed partner when present and return `None` with no change when absent. Verification: unit tests of each operation with the value present and with the value absent.
- [x] AC-6: `clear` empties the registry (`len == 0`, empty snapshot, every former value absent on both sides). Verification: unit test.
- [x] AC-7: `replace_all` with a valid input replaces the contents with the input pairs in input order, and accepts a single-pass iterator (generator). Verification: unit tests.
- [x] AC-8: `replace_all` raises `ValueError` and leaves the registry unchanged for each of: a repeated left value, a repeated right value, an identical pair repeated, and a `None` value; the message contains the `repr` of the first offending value. Verification: parametrized unit test with `pytest.raises(..., match=...)` and a snapshot comparison against the pre-call snapshot.
- [x] AC-9: `snapshot` returns a new list in the ordering rule of `## Behavior` (existing left keeps its position, new or re-added left appends), is isolated from later registry mutation and from mutation of the returned list, and, for `int` and `str` keys, round-trips through `json.dumps` and `json.loads` as specified. Verification: unit tests.
- [x] AC-10: Operation-sequence tests: a parametrized table of operation sequences that covers `link` with each eviction case, `unlink_left`, `unlink_right`, `clear`, and `replace_all` asserts after every step that each snapshot pair satisfies `right_of(left) == right` and `left_of(right) == left`, that no left or right value repeats in the snapshot, and that `len` equals the snapshot length. Verification: the parametrized test passes in the task check and in the final QA run.
- [x] AC-11: The registry module imports only from the Python standard library and contains no file, network, GUI, or logging call. Verification: code review of the import block and a Grep of the module for `open(`, `logging`, `tkinter`, and `pandas` returning no match.

### MatchSession

- [x] AC-12: `MatchSession` stores pairings only in a `CrossReferenceRegistry[int, int]`; a Grep of `quicken_helper/` for `_pairs_ix|_auto_pairs_cache|used_excel` returns no match. Verification: Grep output recorded in `evidence/qa-gates/`, and code review of `__init__`.
- [x] AC-13: Existing matching behavior is unchanged: no existing file under `tests/` other than `tests/controllers/test_category_match_session.py` is modified or deleted on the branch, and every existing test passes in the final QA run (this includes the `MatchSession` tests named in research section 6). Verification: final QA pytest run in `evidence/qa-gates/`, and `git diff --name-status <base>...HEAD -- tests/` showing only added files and `tests/controllers/test_category_match_session.py`.
- [x] AC-14: Session scenario tests in `tests/controllers/test_match_session_registry.py` show that a match, unmatch, and re-match sequence keeps `pairs`, `unmatched_bank`, `unmatched_excel`, `excel_index_for`, and `bank_index_for` mutually consistent; that `auto_match` after manual matches discards them; that the `auto_match` return value equals `pairs`; and that two value-equal bank transactions stay distinct by index. Verification: unit tests.
- [x] AC-15: `excel_index_for` and `bank_index_for` return the partner index or `None`, and raise `IndexError` with the messages in `## Behavior` for an index below zero and for an index equal to the list length. Verification: parametrized unit tests.
- [x] AC-16: `pair_indices` returns a new list of `(bank_index, excel_index)` tuples sorted by bank index, and `pairing_snapshot` returns a new list of dictionaries with exactly the keys `bank_index` and `excel_index`, sorted by bank index, that round-trips through `json.dumps` and `json.loads` to an equal value; mutating either returned list does not change session state. Verification: unit tests.

### CategoryMatchSession

- [x] AC-17: `CategoryMatchSession` stores the mapping only in a `CrossReferenceRegistry[str, str]`; `mapping` is a property whose getter returns a new `dict[str, str]`, and mutating the returned dictionary does not change `mapping` on the next read. Verification: code review and a unit test of snapshot isolation.
- [x] AC-18: The `mapping` setter replaces the whole mapping for one-to-one input, and raises `ValueError` with the session unchanged when two keys map to the same value. Verification: unit tests.
- [x] AC-19: `auto_match` eviction rule: with `mapping == {"E1": "Q"}` and a monkeypatched `fuzzy_autopairs` returning `[("Q", "E2", 0.9)]`, `auto_match` leaves `mapping == {"E2": "Q"}`. The test is recorded failing against the unmodified `category_match_session.py` before the change and passing after it. Verification: failing-run record in `evidence/regression-testing/` and passing run in the task check and final QA.
- [x] AC-20: Each existing item assignment into `mapping` in `tests/controllers/test_category_match_session.py` is rewritten as a whole-dictionary assignment with the same one-to-one content, and these rewrites are the only changes to existing tests in that file; every other existing test in the file passes without modification. Verification: review of `git diff <base>...HEAD -- tests/controllers/test_category_match_session.py`, and the final QA pytest run. These rewrites are intentional test updates caused by the `mapping` snapshot semantics.
- [x] AC-21: `manual_match`, `manual_unmatch`, `unmatched`, and `apply_to_excel` keep their current return values and messages, including the `""` key case of `apply_to_excel`. Verification: the existing tests of these methods pass (AC-20), plus a unit test of an unmapped `""` key unless an existing test already asserts it (the plan records which).

### Quality gates

- [x] AC-22: Per-file coverage in the final QA coverage run (`artifacts/python/coverage.json`) is at least 85% line and at least 75% branch for every production file added or modified on the branch (including `quicken_helper/controllers/cross_reference_registry.py`, `quicken_helper/controllers/match_session.py`, and `quicken_helper/controllers/category_match_session.py`), and the line and branch percentages of each modified production file are not below their Phase 0 baseline figures in `evidence/baseline/`. Verification: per-file figures recorded in `evidence/qa-gates/` with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`.
- [x] AC-23: Repository totals in the final QA coverage run are at least 85% line and at least 75% branch, and no executable line added or modified in any production file changed on the branch appears in `missing_lines` of `coverage.json`. Verification: totals and the changed-line check recorded in `evidence/qa-gates/`.
- [x] AC-24: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` (strict, 0 errors) each exit 0 in a single clean toolchain pass on the final tree. Verification: command outputs recorded in `evidence/qa-gates/`.
- [x] AC-25: Every file added or modified on the branch is at most 800 logical lines, `config/file-size-baseline.json` is unchanged, and the branch diff adds no `# noqa`, `# type: ignore`, `# pyright:`, `# pragma: no cover`, coverage `omit` or `exclude` entry, dependency, `tmp_path`, `tmp_path_factory`, or `tempfile` use. Verification: line counts and a Grep of the added diff lines recorded in `evidence/qa-gates/`.
- [x] AC-26: The branch diff changes no file listed under "Files that are not edited" in `## Constraints & Risks`; the pull request body states the `mapping` property change and the `auto_match` behavior change. Verification: `git diff --name-status <base>...HEAD` recorded in `evidence/qa-gates/`, and review of the pull request body.
- [x] AC-27: Workflow `CI` reports `success` for `Workflow lint`, `quality-checks7 / Python 3.13 static`, `quality-checks7 / Code Quality & Tests (3.13)`, `CI full run`, and `CI Required Gate` on the pull request head SHA. CI-dependent: checked off by the orchestrator at S9 after the CI green gate records `success` for the final head SHA. Verification: CI run identifier, head SHA, and conclusion recorded in `evidence/qa-gates/`.

## Follow-ups (recorded by the orchestrator; not fixed here)

- `merge_tab.py` recovers a transaction's position with `list.index`, which uses value equality; with two value-equal QIF transactions, selecting the second acts on the first. Found by reading; not reproduced by a run. The new `MatchSession` index accessors give a replacement path.
- `map_group_to_excel_txn` drops the Excel group identifier `gid`, contrary to its docstring; the tab's `Excel[...]` labels render an empty identifier. A fix is the prerequisite for reload-stable links.
- Whether QIF parse order is stable for identical file content is unverified.
- `CategoryMatchSession` has no production consumer.
- Reload preservation of links (deferred from the draft).

## Definition of Done

- [x] Every acceptance criterion AC-1 to AC-27 is checked off with its recorded verification.
- [x] Toolchain pass completed (format, lint, type check, test) in a single clean pass.
- [x] Follow-ups recorded by the orchestrator.
