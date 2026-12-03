# Phase 12.1 Cross-Reference Registry — Research (Issue #38)

- Issue: #38
- Branch: feature/phase-12-cross-reference-registry-38
- Research stamp: 2026-12-03T02-00 (supplied by the orchestrator; the researcher has no clock)
- Evidence legend: **[V]** verified by reading the cited file and lines; **[A]** assumption not verified by a tool call.

## 1. Prior Statements of Intent

Search scope: every file in the repository except `.claude/`, `.agents/`, `.codex/`, `.github/`, `extensions/`, `.venv/`, and `node_modules/`, for `cross[- ]?ref` and `registry` (case-insensitive); `docs/` for `phase 12`, `registry`, `cross`, `stable key`, `pairing`; `quicken_helper/` for `TODO`, `FIXME`, `XXX`.

Findings:

- `docs/archive/code-remediation-phase-5-12.archive.md:141-145` lists Phase 12 as "Future Enhancements (Optional / Later)" with item 1 "**Cross-reference registry**", status not started, and no further text. **[V]**
- `docs/archive/agent-d-work.agent.archive.md:748` says only "Propose next steps (Phase 12 or other improvements)". **[V]**
- `docs/archive/phase-5-12-integration.archive.md` and `docs/archive/code-remediation-phase-0-4.archive.md` contain no match for the registry, cross-reference, or stable-key terms. **[V]**
- `quicken_helper/` contains no `TODO`, `FIXME`, or `XXX` marker. **[V]**
- The other matches are the issue #22 records that created the potential entry (`.dev/active/0022-harness-baseline-integration/...`) and the #38 feature folder itself. None of them gives a design. **[V]**

Conclusion: no design for the registry exists in the repository. The issue text in `.dev/active/0038-phase-12-cross-reference-registry/issue.md` is the only statement of intent, and it was written in issue #22 from the roadmap title alone. **[V]**

## 2. Current State

### 2.1 Transaction pairing (`MatchSession`)

- Storage: `MatchSession._pairs_ix: dict[int, int]` maps a bank index to an Excel index (`quicken_helper/controllers/match_session.py:184`). It is the only authoritative store of transaction pairings in the package. **[V]**
- A second copy exists: `_auto_pairs_cache` (`match_session.py:186-187`), documented as "non-authoritative". `auto_match` fills it (`:247`, `:279-281`) and returns a copy of it (`:284`). No other code reads it, and no test references it (grep of `tests/` for `_auto_pairs_cache` returned no match). It goes stale after any manual match or unmatch. **[V]**
- Writers:
  - `auto_match` clears the store and rebuilds it greedily (`:246`, `:275`). It tracks used Excel indices in a local set (`:254`, `:276`). **[V]**
  - `manual_match` scans every pair to remove the bank entry that holds the target Excel index, then overwrites the bank entry (`:298-303`). **[V]**
  - `manual_unmatch` removes by bank index (`:322`) and, separately, scans every pair to remove by Excel index (`:326-328`). **[V]**
- Readers: `pairs` (`:203-208`, sorted by bank index), `unmatched_bank` (`:211-213`), `unmatched_excel` (`:216-218`), and `nonmatch_reason` (`:348`). **[V]**
- Identity: positions in `_bank_txns` and `_excel_txns`, which are coerced once at construction (`:175-176`). The two lists are returned by reference from the `bank_txns` and `excel_txns` properties (`:194-200`). **[V]**
- Ownership: `MergeTab._m_load` creates a new `MatchSession` on every Load click (`quicken_helper/gui_viewers/merge_tab.py:429`) and holds it as `MergeTab._merge_session` (`:68`, `:432`). `DataSession` does not create, own, or reference a `MatchSession` (`quicken_helper/controllers/data_session.py:38-96`). **[V]**

### 2.2 Consumers of transaction pairings

- `merge_tab.py`:
  - auto-match: `:466`
  - manual match: `:488`
  - unmatch: `:505`, `:513`, `:520`
  - apply and save: `:544-549`
  - list refresh: `:675`, `:713`, `:744`
  - "why not": `:890`
  
  The tab uses only the public API. It recovers indices by scanning with `list.index` (`:504`, `:680`, `:684`, `:715`, `:746`). **[V]**
- `match_excel.build_matched_only_txns` builds a set of object identities (`id`) from `session.pairs` and filters `bank_txns` (`quicken_helper/controllers/match_excel.py:471-474`). **[V]**
- `match_excel.apply_excel_splits` iterates `session.pairs` and overwrites the bank transaction's `splits` and `category` (`match_excel.py:499-511`). **[V]**
- `match_excel.run_excel_qif_merge` returns `pairs`, `unmatched_bank`, and `unmatched_excel` (`match_excel.py:143-146`). **[V]**
- `category_popout.compute_category_sets` calls `build_matched_only_txns` (`quicken_helper/gui_viewers/category_popout.py:65`). **[V]**
- No production code reads `_pairs_ix` outside `MatchSession`. A grep of `quicken_helper/` outside `controllers/` returned no match. **[V]**

### 2.3 Category mapping (`CategoryMatchSession`)

- Storage: the public mutable attribute `mapping: dict[str, str]`, which maps an Excel category name to a QIF category name (`quicken_helper/controllers/category_match_session.py:25`). **[V]**
- Writers:
  - `auto_match` adds each fuzzy pair (`:27-30`). It does not clear the mapping first, and it does not enforce one-to-one against entries already present. If an earlier entry `E1 -> Q` exists and the fuzzy result contains `E2 -> Q`, the mapping becomes many-to-one. **[V]** (No existing test covers this case; see the test list in section 6.)
  - `manual_match` validates both names, removes other Excel keys that map to the same QIF name, and then sets the entry (`:32-42`).
  - `manual_unmatch` pops the entry (`:44-45`).
- Readers: `unmatched` (`:47-52`) and `apply_to_excel` (`:80`). **[V]**
- Production use: none. The only production reference is a commented-out import (`quicken_helper/controllers/__init__.py:2`). `merge_tab.py` does not import it. The only users are `tests/controllers/test_category_match_session.py` and a stub in `tests/gui_viewers/test_merge_tab.py:417-445`. **[V]**
- Tests use `mapping` as a public dict:
  - whole-dict assignment at `test_category_match_session.py:192`, `:263`, and `:302`
  - item assignment at `:136` and `:148`
  
  **[V]**

### 2.4 Identity and stability across reload

- `QTransaction` defines value equality and a value hash over account, type, date, payee, amount, memo, category, tag, and sorted splits (`quicken_helper/data_model/q_wrapper/q_transaction.py:101-130`). It has no identifier field (`:56-72`). **[V]**
- `ExcelTransaction` adds only `rationale` and its own `__hash__`. As a `@dataclass` subclass without its own `__eq__`, it gets a generated field-wise `__eq__` (`quicken_helper/data_model/excel/excel_transaction.py:94-113`). **[V]** (The generated `__eq__` follows standard `dataclasses` behavior.)
- The Excel group key `ExcelTxnGroup.gid` (the `TxnID` column) is stable (`quicken_helper/data_model/excel/excel_txn_group.py:17`; grouping at `match_excel.py:236-253`). However, `map_group_to_excel_txn` does not copy `gid` to the transaction, although its docstring says "id ← group.gid" (`excel_transaction.py:132` against `:143-149`, `:158-187`, and `:223-257`). The tab's `Excel[{getattr(e, 'id', '')}]` labels therefore always render an empty identifier (`merge_tab.py:694`, `:753`). **[V]**
- `DataSession.load_excel` builds `excel_groups` and `excel_txns` as parallel lists in the same order (`data_session.py:80-85`). When loading through the session, Excel index `j` corresponds to `excel_groups[j].gid`. In the tab's fallback path, the groups are discarded (`merge_tab.py:400-402`). **[V]**
- Excel order is deterministic: groups are sorted by `(date, gid)` (`match_excel.py:253`). **[V]** QIF order is the parse order of `QifFileParserEmitter`. Whether that order is deterministic for the same file content was not verified line by line. **[A]**
- Reload: `DataSession.load_qif` returns the cached objects when the path is unchanged (`data_session.py:60`). In either case, `MergeTab._m_load` discards the previous `MatchSession` and its pairings (`merge_tab.py:429-432`). Pairings therefore do not survive a reload today. The issue's "reload preserves links" condition would be new behavior that needs a `merge_tab.py` change. **[V]**
- Mutation: `apply_excel_splits` assigns `splits` and `category` on matched bank transactions (`match_excel.py:506-511`), which changes their value hash. Any store keyed by `QTransaction` objects through `__hash__` would lose entries after apply and save. **[V]** (Inferred from `q_transaction.py:116-130`.)

### 2.5 Defects found during tracing (outside this issue's scope)

1. `merge_tab.py` maps a transaction back to its index with `list.index`, which uses value equality (`:504`, `:680`, `:684`, `:715`, `:746`). With two value-equal QIF transactions (for example, two identical purchases on one day), both resolve to the first index. Selecting the second one then matches or unmatches the first. The refresh is also O(n²). Fixing it requires a `merge_tab.py` edit, which this feature does not make. **[V]** (code path; not reproduced by a run)
2. `map_group_to_excel_txn` drops `gid` contrary to its docstring (section 2.4). **[V]**
3. `CategoryMatchSession.auto_match` can produce a many-to-one mapping (section 2.3). **[V]**

## 3. Does the Registry Solve a Present Problem?

Evidence against a separate registry:

- Transaction pairings already have one authoritative store (`_pairs_ix`). A registry owned by `DataSession` beside it would be a second copy, which the issue itself forbids (`issue.md:31`). **[V]**
- No "tab or exporter recomputes pairings". `pairs` is derived on demand from the store. The only exporter path (`apply_excel_splits`, `build_matched_only_txns`) reads `session.pairs`. **[V]**
- No consumer reaches into session internals. **[V]**
- The "link between a Quicken transaction, its Excel row, and its category mapping" does not exist as a relation. Category mapping is name-to-name and has no per-transaction link. `CategoryMatchSession` has no production consumer. **[V]**
- `DataSession` does not own matching sessions. Moving ownership there requires editing `merge_tab.py`, a baseline file that is not to grow. **[V]**

Evidence for a narrow change:

- The one-to-one invariant is implemented twice, in `MatchSession.manual_match` (`match_session.py:297-303`) and `CategoryMatchSession.manual_match` (`category_match_session.py:37-41`). It is missing in `CategoryMatchSession.auto_match` (defect 3). **[V]**
- Reverse lookups scan every pair (`match_session.py:298`, `:326`). **[V]**
- `_auto_pairs_cache` is a redundant, stale copy of pairing state. **[V]**
- No serializable form of pairing state exists. The sidecar direction needs one, and `pairs` returns live domain objects. **[V]**

Plain statement: the feature as drafted (a `DataSession`-owned registry that tabs read, with links preserved across reload) has little present value and conflicts with the single-source-of-truth constraint. The value that remains is modest:

- one enforced one-to-one store in place of two hand-written ones
- removal of a stale cache
- direct reverse lookup
- a JSON-ready snapshot for the sidecar

## 4. Design Options

### Recommended: Option (a), narrowed — a pure one-to-one link store that replaces the sessions' internal stores

Scope: one generic, pure in-memory store becomes the single store inside each matching session. It replaces `MatchSession._pairs_ix` and `_auto_pairs_cache`, and `CategoryMatchSession.mapping`'s backing dict. There is no `DataSession` ownership, no `merge_tab.py` change, and no reload persistence.

Module: `quicken_helper/controllers/cross_reference_registry.py`. Its test is `tests/controllers/test_cross_reference_registry.py`. It sits beside its only two users and keeps the issue's name.

Public API (the project targets py312, `pyproject.toml:4`, `:48`, `:98`, so PEP 695 type parameters are available):

```python
class CrossReferenceRegistry[L: Hashable, R: Hashable]:
    def __init__(self) -> None
    def link(self, left: L, right: R) -> None          # one-to-one: evicts any pair holding `left` or `right`
    def unlink_left(self, left: L) -> R | None         # returns removed partner, or None when absent
    def unlink_right(self, right: R) -> L | None
    def right_of(self, left: L) -> R | None
    def left_of(self, right: R) -> L | None
    def has_left(self, left: L) -> bool
    def has_right(self, right: R) -> bool
    def clear(self) -> None
    def replace_all(self, pairs: Iterable[tuple[L, R]]) -> None   # ValueError on a repeated left or right; store unchanged on error
    def snapshot(self) -> list[tuple[L, R]]            # copy, insertion order of the left key
    def __len__(self) -> int
```

State model: two dicts, `_right_by_left` and `_left_by_right`. Invariant: each is the exact inverse of the other. `link` removes the existing partner of `left` from `_left_by_right` and the existing partner of `right` from `_right_by_left` before setting both. Insertion order: assigning an existing left key keeps its dict position. The order is therefore deterministic for a given operation sequence. Sessions that need sorted order sort it themselves.

Key design:

- `MatchSession` keys are `int` positions in `bank_txns` and `excel_txns`. These positions are the only identity that is unique under duplicates and unaffected by `apply_excel_splits`. **[V]**, sections 2.4 and 2.5
- A content-derived key for `QTransaction` is not feasible as the primary key, for three reasons:
  - value-equal duplicates are legal
  - `apply_excel_splits` changes the hashed fields
  - a `(content, occurrence ordinal)` key breaks whenever the file is edited
- An Excel stable key exists (`gid`) but does not reach `ExcelTransaction` (defect 2). Carrying it is a data-model change and is out of scope here.
- `CategoryMatchSession` keys are category names (`str`): left is the Excel name, right is the QIF name.

Session changes in `MatchSession` (`match_session.py`):

- `self._links: CrossReferenceRegistry[int, int]` replaces `_pairs_ix`.
- `_auto_pairs_cache` is removed. `auto_match` returns `self.pairs`, which is the same list (bank index order) that the cache produced.
- `auto_match`: `clear()`, then `link(bi, best_j)`. `has_right(j)` replaces the local `used_excel` set.
- `manual_match`: `link(bank_index, excel_index)`. The semantics are identical to `:297-303`.
- `manual_unmatch`: `unlink_left` and `unlink_right`. Index validation and the "both honored" rule are unchanged.
- `pairs` is built from `sorted(self._links.snapshot())`. `unmatched_bank`, `unmatched_excel`, and `nonmatch_reason` use `has_left` and `has_right`.
- New read-only accessors for a future sidecar or React layer, which also give a replacement for the `list.index` scans:
  - `excel_index_for(bank_index) -> int | None`
  - `bank_index_for(excel_index) -> int | None`
  - `pair_indices() -> list[tuple[int, int]]` (sorted by bank index)
  - `pairing_snapshot() -> list[dict[str, int]]` (`[{"bank_index": 0, "excel_index": 2}, ...]`, sorted by bank index; JSON-native)

Session changes in `CategoryMatchSession` (`category_match_session.py`):

- `self._links: CrossReferenceRegistry[str, str]` (Excel name to QIF name).
- `mapping` becomes a property that returns a new `dict[str, str]` snapshot. This keeps the existing `==`, `in`, and `.get` uses working. A setter calls `replace_all`, which keeps whole-dict assignment working and rejects a many-to-one dict with `ValueError`.
- `manual_match`: validation and messages are unchanged, then `link`. `manual_unmatch` returns `unlink_left(...) is not None`. `unmatched` uses `has_left` and `has_right`. `apply_to_excel` uses `right_of(key) or key`. The `""` key case (`test_category_match_session.py:302`) needs `right_of` with `None` handling, not `or`, because a mapped value is never `""` but this should be stated explicitly in the code.
- `auto_match` uses `link`. Behavior change: when an existing entry targets the same QIF name, it is now evicted (fixing defect 3). Under the "existing matching behavior unchanged" acceptance criterion, this is an owner decision. The alternative is to keep `auto_match` many-to-one, which a one-to-one store cannot represent. Recommendation: accept the fix and record it in the spec.
- Required test edits: item assignment through the snapshot (`test_category_match_session.py:136`, `:148`) no longer mutates state. Those two lines change to whole-dict assignment (`s.mapping = {"a": "A"}`, `s.mapping = {"x": "A"}`). The three whole-dict assignments (`:192`, `:263`, `:302`) are one-to-one and keep working through the setter.
- Public API note: `mapping` changes from a mutable attribute to a property with snapshot semantics. The repository has no production caller (section 2.3), so no other caller needs an update.

Serializable snapshot for the sidecar: `MatchSession.pairing_snapshot()` (index dicts, above) and `CategoryMatchSession.mapping` (a `dict[str, str]`) are both JSON-native. Restoring from a snapshot (`replace_all`) is available on the store, but a session-level restore is not proposed. A sidecar needs that only together with stable Excel keys (defect 2), which is a later issue.

Ownership: each session owns its store. `DataSession` is unchanged.

### Rejected alternatives

- Option (a) as drafted, with a `DataSession`-owned registry: it creates a second store beside `_pairs_ix` or requires `merge_tab.py` changes, and `DataSession` does not own sessions (section 2.1).
- Option (b), a read-only view derived from session state: it adds no invariant and no lookup that `pairs` and the proposed accessors do not already give. It is also a second object to keep in step.
- Option (c), no change: acceptable on evidence (section 3), but it leaves defect 3, the duplicated invariant, the stale cache, and the lack of a serializable form. It is the fallback if the owner declines the narrowed option.

## 5. Constraints

Coverage per touched file, from `.dev/active/0036-qif-account-block-round-trip/evidence/qa-gates/final-qc-pytest.2026-12-03T01-35.md:24-29` (line covered/total, branch covered/total) and line counts from reading:

| File | Line | Branch | Lines in file | Flags |
|---|---|---|---|---|
| `quicken_helper/controllers/match_session.py` | 160/161 (99.4%) | 59/62 (95.2%) | 387 | none |
| `quicken_helper/controllers/category_match_session.py` | 54/54 (100%) | 18/18 (100%) | 87 | none |
| `quicken_helper/controllers/cross_reference_registry.py` (new) | n/a | n/a | estimated 120-180 **[A]** | judged against 85% / 75% |

Not touched and listed for context:

| File | Line | Branch | Lines in file | Flags |
|---|---|---|---|---|
| `quicken_helper/controllers/data_session.py` | 52/52 | 4/4 | 97 | none |
| `quicken_helper/controllers/match_excel.py` | 155/157 | 54/56 | 512 | at or above the 500-line guidance tier |
| `quicken_helper/gui_viewers/merge_tab.py` | 436/490 | 95/118 | 993 | baseline file (`config/file-size-baseline.json:5`); not touched |

No touched file is below threshold or at or above 700 lines.

Other constraints:

- `merge_tab.py` and `tests/gui_viewers/test_merge_tab.py` need no change. `test_merge_tab.py` replaces `MatchSession` and `CategoryMatchSession` with stubs (`:368`, `:417`, `:710-781`), and `tests/gui_viewers/test_merge_tab_actions.py` uses `MatchSessionStub` (`:40`, `:101`). Neither depends on session internals. **[V]**
- No new dependency is needed. The issue's "property-based tests" acceptance criterion cannot be met without `hypothesis`, so it should be replaced by parametrized operation-sequence tests that assert the inverse-map invariant after each step.
- No temporary files are needed: the registry and the sessions are pure, and the existing `apply_to_excel` tests already patch pandas I/O (`test_category_match_session.py:179`, `:186`).

## 6. Production Files and Tests

Expected production-file count: 3 (one new, two modified). See the Numeric Derivation Evidence section. This is within the direct-mode Python batch budget of three files.

Tests to add:

- `tests/controllers/test_cross_reference_registry.py` (new):
  - `link` and lookup in both directions
  - `link` evicting the prior partner on the left, on the right, and on both
  - relinking the same pair as a no-op
  - `unlink_left` and `unlink_right` when present and when absent
  - `has_left` and `has_right`
  - `clear`
  - `replace_all` success, plus `ValueError` on a duplicate left and on a duplicate right with the store left unchanged
  - `snapshot` returning a copy in insertion order, unaffected by later mutation
  - `__len__`
  - a parametrized operation-sequence table that asserts the two maps stay exact inverses after each step
- `tests/controllers/test_match_session_registry.py` (new; mirrors `match_session.py` like the existing `test_match_session_*.py` files):
  - match, unmatch, and re-match keep `pairs`, `unmatched_bank`, `unmatched_excel`, `excel_index_for`, and `bank_index_for` consistent
  - `auto_match` after manual matches resets the store
  - `auto_match` return value equals `pairs`
  - `pair_indices` and `pairing_snapshot` order and shape
  - duplicate value-equal transactions stay distinct by index
- `tests/controllers/test_category_match_session.py` (edit):
  - convert `:136` and `:148` to whole-dict assignment
  - add a `mapping` snapshot-isolation test
  - add a setter `ValueError` on a many-to-one dict
  - add an `auto_match` test that evicts a conflicting existing entry (subject to the owner decision in section 4)
  - add an `apply_to_excel` test for an unmapped `""` key, if it is not already covered by `:273-310`

Existing tests that pin current behavior and must pass unchanged:

- `tests/controllers/test_match_session.py` (8 tests)
- `tests/controllers/test_match_session_unit_methods.py` (5)
- `tests/controllers/test_match_session_internals.py` (5 functions, one parametrized over 5 cases)
- `tests/controllers/test_match_session_apply_updates_unit.py` (2)
- the `MatchSession` cases in `tests/controllers/test_match_excel.py` (`:246-384`) and `tests/controllers/test_match_excel_workflows.py` (`:248`, `:274`)
- `tests/gui_viewers/test_category_popout.py` (uses a fake session)
- the remaining tests of `test_category_match_session.py`

No test references `_pairs_ix` or `_auto_pairs_cache` (grep of `tests/`). **[V]**

Spec revisions to propose:

- drop `DataSession` ownership
- drop "tabs and exporters read from it"
- drop "reload preserves links", or defer it with the `gid` carry-through
- replace property-based tests with operation-sequence tests
- record the `CategoryMatchSession.auto_match` eviction decision and the `mapping` property change

## Numeric Derivation Evidence

### Claim N1: production files changed = 3

- Complete Family: production Python files under `quicken_helper/` that hold a pairing store to be replaced, plus new modules.
- Exhaustive Search Scope: `quicken_helper/**/*.py`.
- Inclusion Rules: a file that assigns or mutates `_pairs_ix`, `_auto_pairs_cache`, or the `mapping` attribute of a matching session; a new module created by the design.
- Exclusion Rules: files that only read through public properties (`merge_tab.py`, `category_popout.py`, `match_excel.py`), and test files.
- Primary Search Strategy or Query Expression: Grep `_pairs_ix|_auto_pairs_cache|self\.mapping` over `quicken_helper/`, plus the design's new-module list.
- Primary Member Set: {`quicken_helper/controllers/match_session.py`, `quicken_helper/controllers/category_match_session.py`, `quicken_helper/controllers/cross_reference_registry.py` (new)}.
- Primary Count: 3.
- Cross-check Search Strategy or Query Expression: Grep `class (Category)?MatchSession` class definitions (`match_session.py:147`, `category_match_session.py:14`) to enumerate the session owners, plus the module list in section 4.
- Cross-check Member Set: {`match_session.py`, `category_match_session.py`, `cross_reference_registry.py`}.
- Cross-check Count: 3.
- Member-set Comparison: identical sets.

### Claim N2: test write sites to `CategoryMatchSession.mapping` = 5 (2 must change)

- Complete Family: statements in `tests/` that assign to `<session>.mapping` or to an item of it.
- Exhaustive Search Scope: `tests/**/*.py`.
- Inclusion Rules: whole-dict assignment or item assignment on a `CategoryMatchSession` instance.
- Exclusion Rules: comparisons (`==`), membership tests, and the stub's own `self.mapping` in `tests/gui_viewers/test_merge_tab.py:426-442`.
- Primary Search Strategy or Query Expression: Grep `s\.mapping(\[[^\]]*\])?\s*=[^=]` over `tests/`.
- Primary Member Set: {`test_category_match_session.py:136`, `:148`, `:192`, `:263`, `:302`}.
- Primary Count: 5.
- Cross-check Search Strategy or Query Expression: Grep `mapping` over `tests/controllers/`, then manual filtering of every match line to assignments.
- Cross-check Member Set: {`:136`, `:148`, `:192`, `:263`, `:302`}.
- Cross-check Count: 5.
- Member-set Comparison: identical sets. Item assignments `:136` and `:148` must change; whole-dict assignments `:192`, `:263`, and `:302` stay.

### Claim N3: `_pairs_ix` code references in `match_session.py` = 15

- Complete Family: references to `_pairs_ix` in `match_session.py` code (not docstrings).
- Exhaustive Search Scope: `quicken_helper/` and `tests/`.
- Inclusion Rules: executable references.
- Exclusion Rules: the docstring mention at `:232`.
- Primary Search Strategy or Query Expression: Grep `_pairs_ix` over `quicken_helper/` (16 matches; minus `:232`).
- Primary Member Set: {184, 206, 212, 217, 246, 275, 279, 280, 298, 300, 303, 322, 326, 328, 348}.
- Primary Count: 15.
- Cross-check Search Strategy or Query Expression: per-method enumeration from a full read of `match_session.py`: `__init__` 1, `pairs` 1, `unmatched_bank` 1, `unmatched_excel` 1, `auto_match` 4, `manual_match` 3, `manual_unmatch` 3, `nonmatch_reason` 1.
- Cross-check Member Set: the same 15 lines.
- Cross-check Count: 15.
- Member-set Comparison: identical sets. Grep of `tests/` for `_pairs_ix` returned no match.

## Automation Feasibility

Fully automatable. The store and both sessions are pure Python with no GUI, file, or network dependency. Every acceptance condition is checked by pytest unit tests through the repository launcher and by Black, Ruff, and Pyright. No manual or visual step is required, and `merge_tab.py` is not exercised beyond its existing stubbed tests.

## Pre-Mortem

- Review checklists: a reviewer may flag the following.
  - The `mapping` attribute-to-property change as an unannounced public API change. Mitigation: state it in the spec and the PR body, citing the absence of production callers (section 2.3).
  - The `auto_match` eviction as a behavior change against the "unchanged" acceptance criterion. Mitigation: obtain the owner decision before planning and record it in the spec.
  - Missing docstrings or loop and branch intent comments. Mitigation: the plan cites `.claude/rules/self-explanatory-code-commenting.md` for the new module.
- Coverage: the new module could miss the 75% branch floor if eviction branches (left-only, right-only, both, same pair) are untested, and `match_session.py` could lose its 59/62 branch figure if the removed `used_excel` logic leaves an uncovered `has_right` branch. Mitigation: the plan's per-file coverage task reads the three files from the JSON report and compares `match_session.py` and `category_match_session.py` with the Phase 0 baseline.
- Mirror parity: not applicable. The change touches no file under `.claude/`, `.agents/`, `.codex/`, `.github/`, or `extensions/`, and no fact stated in the execution-environment brief.
- File size: no touched file approaches a tier. The figures are 387 and 87 lines today, and an estimated 120-180 lines for the new module **[A]**. `merge_tab.py` (993, baseline) is untouched. Mitigation: the plan forbids edits to `merge_tab.py` and `tests/gui_viewers/test_merge_tab.py`.
- Test isolation: the registry tests are pure. The `CategoryMatchSession` tests already patch `pandas.read_excel` and `DataFrame.to_excel` through `monkeypatch` and create no files. Mitigation: new tests use no `tmp_path` and no module-level mutable state.
- CI-only behavior: the Windows test job and the Linux static job run the same Pyright configuration (`pythonPlatform = "Windows"`, `pyproject.toml:102`). PEP 695 syntax needs Python 3.12 or later, and the 3.11 compatibility job described in the brief belongs to the source harness, not this repository **[A]**. Mitigation: the plan confirms the CI Python matrix in `.github/workflows/ci.yml` before choosing PEP 695 over `TypeVar`.
- Evidence: per-file coverage claims could be read from the wrong report. Mitigation: per-file figures come from the gate run's `artifacts/python/coverage.json` and are recorded under `.dev/active/0038-phase-12-cross-reference-registry/evidence/qa-gates/` with `Timestamp`, `Command`, `EXIT_CODE`, and `Output Summary`.
