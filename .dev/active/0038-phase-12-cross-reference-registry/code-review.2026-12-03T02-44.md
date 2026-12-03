# Code Review: Phase 12 Cross-Reference Registry (#38)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0038-phase-12-cross-reference-registry`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 38.
**Base Branch:** `origin/main` (merge base `16dd9810c0768d9f4d04a3a058e3e9c8af28fc7c`)
**Head Branch:** `feature/phase-12-cross-reference-registry-38` (reviewed head `7525ac394ceb2a26731509282275df4c86916490`, pull request #39)
**Review Type:** First review

---

## Executive Summary

The branch adds `CrossReferenceRegistry[L, R]` and makes it the only pairing store of `MatchSession` and `CategoryMatchSession`. Evidence reviewed: the full diff from `16dd981` to `7525ac3`; the complete new module; the base and head of both session modules; every in-repository consumer of `MatchSession` (`quicken_helper/gui_viewers/merge_tab.py`, `quicken_helper/controllers/match_excel.py`, `quicken_helper/gui_viewers/category_popout.py`) and every reference to `CategoryMatchSession`; the three test files; the fail-before, pass-after, intentional-update, scope, coverage, static, self-review, and CI records; `artifacts/python/coverage.json` of the final run; the PR body file and the live body of pull request #39; and CI run 47021712811 (API, check rollup, run log).

**What changed:**
- `cross_reference_registry.py` (new, 242 lines): two dictionaries `_right_by_left` and `_left_by_right`; `link` rejects `None`, returns early for an identical existing pair, evicts the prior partner of `left` from the right index (keeping the left key in place for order), evicts the pair that holds `right`, then records the pair; `unlink_left`, `unlink_right`, lookups, membership, `clear`, `replace_all` (materializes the iterable, validates fully, then clears and fills), `snapshot` (`list(self._right_by_left.items())`), `__len__`.
- `match_session.py`: `_pairs_ix` and `_auto_pairs_cache` replaced by `_links: CrossReferenceRegistry[int, int]`; `used_excel` replaced by `has_right`; `pairs` derived from `pair_indices()`; four accessors added; `_assert_index` takes `Literal["bank", "excel"]` and builds the message from `side`.
- `category_match_session.py`: `_links: CrossReferenceRegistry[str, str]`; `mapping` getter and setter; `auto_match`, `manual_match`, `manual_unmatch`, `unmatched`, and `_map_cell` use the registry; docstrings added throughout.

**Top 3 risks:**
1. `CategoryMatchSession.mapping` item assignment is now a silent no-op for any caller that still writes into the returned dictionary. No production caller exists, and the change is specified and disclosed.
2. The PR body states that CI has not run and AC-27 is open; this is now inaccurate.
3. Several feature records (CI evidence, AC-26 and AC-27 check-offs, Definition of Done, user-story check-offs, follow-up draft) are uncommitted at the reviewed head.

**PR readiness recommendation:** **Ready** — no blocking finding; CI is green at the reviewed head. The items below are records housekeeping and optional follow-ups.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Minor | `artifacts/pr_body_38.md`; pull request #39 body | `## Verification`, "Not verified in this PR" | The body states "Workflow `CI` has not run on this pull request yet, so no CI result is claimed (spec AC-27 remains open)." CI run 47021712811 at head `7525ac3` completed with all five checks `success`. | Replace the line with the run identifier, head SHA, and conclusion. | Accuracy of the merge record. | `gh pr view 39 --json body` (line 81); `gh api .../actions/runs/47021712811` |
| Info | `quicken_helper/controllers/category_match_session.py` | `mapping` property (lines 60-82) | The getter returns a new mutable `dict`; `s.mapping["x"] = "X"` or `s.mapping.update(...)` changes nothing and raises nothing. This is the specified behavior (spec AC-17) and is stated in the PR body. A read-only return type (`Mapping[str, str]` or `types.MappingProxyType`) would turn the silent no-op into a type error or runtime error. | Optional follow-up when `CategoryMatchSession` gains a production consumer. | Prevents a silent loss of writes; no current caller is affected. | Diff; reviewer Grep for `CategoryMatchSession` (only a commented-out import in `controllers/__init__.py`) |
| Info | `quicken_helper/controllers/match_session.py` | `_assert_index` (lines 447-464) | The runtime `ValueError("Unknown side: ...")` branch is removed; `side` is now constrained only statically by `Literal["bank", "excel"]`. A non-literal value at runtime would validate against `excel_txns` and produce a message with that value as prefix. All six call sites pass a literal, Pyright strict enforces the type, and the PR body discloses the change. | None required. | Private helper; the previous branch was unreachable from typed callers. | Diff; reviewer Grep for `_assert_index` |
| Info | `tests/controllers/test_match_session_registry.py` | section comments at lines 85 and 205 | The separators `failing before the change` and `pass-before controls (current behavior)` describe the development sequence; after merge they no longer describe the code. | Optional rewording in a later change (for example `accessor tests` and `behavior controls`). | Comment accuracy over time. | File read |
| Info | `tests/controllers/test_cross_reference_registry.py` | `assert_invariant` (lines 42-61) | The helper checks the invariant from the snapshot outward; an orphan entry in `_left_by_right` that is absent from the snapshot would not be detected by it. The individual tests cover this direction separately (`has_right("a") is False` after `unlink_left`, `has_left(2) is False` after `unlink_right`, `has_right` checks after `clear` and `replace_all`), and the reviewer traced every mutation path of `link` and found no path that leaves an orphan. | Optional: add `has_right` and `has_left` checks for removed values to the sequence table. | Test strength; no defect found. | File read; reviewer trace of `link` |
| Info | `.dev/active/0038-phase-12-cross-reference-registry/` | working tree | `evidence/qa-gates/ci-run.2026-12-03T02-43.md` and `evidence/other/follow-up-entry-draft.2026-12-03T02-43.md` are untracked; AC-26, AC-27, and the Definition of Done in `spec.md` and the matching items in `user-story.md` are checked only in the working tree. The follow-up entry `.dev/potential/2026-12-03-merge-tab-value-based-transaction-lookup.md` named in the delegation was not present when the review ran. | Commit the records with these review artifacts and confirm CI on the resulting head. | CI-dependent check-off protocol. | `git status --porcelain`; `git diff HEAD -- spec.md` |

No Blocker, Major, or Warning finding. No covered file in the branch diff is at or above 700 logical lines (largest: `tests/controllers/test_cross_reference_registry.py` 486, `match_session.py` 464).

---

## Implementation Audit

### Python implementation audit (if applicable)

#### What changed well

- Registry invariant. The reviewer traced each case of `link(l, r)`: (a) identical pair present: early return, no change; (b) `l` linked to `r0 != r`, `r` free: `r0` removed from the right index, `l` reassigned in place; (c) `l` free, `r` linked to `l0`: `l0` removed from the left index, `l` appended; (d) `l` linked to `r0` and `r` linked to `l0 != l`: both evictions, `l` keeps its position; (e) both free: append. In every case both dictionaries are exact inverses afterwards. Because `None` is rejected on entry, the `is not None` tests on `old_right`, `old_left`, and the `pop` results in the unlink methods are exact presence tests.
- `replace_all` atomicity. `list(pairs)` reads the iterable once; all `None`, repeated-left, and repeated-right checks run before `clear()`. An unhashable value would raise `TypeError` inside the validation loop, also before any mutation. On success the registry is filled in input order with no eviction possible. The error message carries the `repr` of the first offending value in input order, left before right within a pair.
- Snapshot. `snapshot()` returns a new list of tuples, ordered by the insertion order of left keys; the reassignment in case (b) keeps a key's position because `dict` assignment to an existing key does not move it, and a removed and re-added key is appended. For `int` and `str` keys the snapshot is JSON-serializable (tested).
- Typing. PEP 695 syntax with `Hashable` bounds; Pyright strict reports 0 errors. Tests instantiate `CrossReferenceRegistry[int | None, str | None]` to exercise the `None` rejection without a suppression.
- `MatchSession` equivalence with the `_pairs_ix` implementation:
  - `pairs`: base `sorted(self._pairs_ix.items())`; head `sorted(self._links.snapshot())`. Bank indices are unique, so both sort by bank index and produce equal lists.
  - `auto_match`: base cleared `_pairs_ix` and filtered candidates by a local `used_excel` set that grew with each accepted pair; head clears the registry and filters by `has_right`, which holds exactly the accepted Excel indices because only `link` calls within the loop populate it after the clear. Scoring, tie-break, and threshold lines are unchanged. Return value: base `list(self._auto_pairs_cache)` built in bank order; head `self.pairs`; equal. The completion log count is equal.
  - `manual_match`: base deleted every pair with `ei == excel_index and bi != bank_index`, then set `_pairs_ix[bank_index]`; head `link`, which performs the same two evictions. Index validation order is unchanged.
  - `manual_unmatch`: base popped the bank key and deleted every pair holding the Excel index; under the one-to-one invariant that is at most one pair, so `unlink_right` is equivalent. Both, one, or neither index behave as before (tested).
  - `unmatched_bank`, `unmatched_excel`, `nonmatch_reason`: set membership replaced by `has_left` / `has_right`; same values and order.
  - Consumers: `merge_tab.py` uses `auto_match`, `pairs` (indexed and sorted), `unmatched_bank`, `unmatched_excel`, `manual_match`, `manual_unmatch` (bank and Excel keyword forms), `bank_txns`, `excel_txns`, and `nonmatch_reason`; `match_excel.py` uses `auto_match`, `pairs`, `unmatched_bank`, `unmatched_excel`, and `bank_txns`; `category_popout.py` passes the session to `build_matched_only_txns`. Every one of these members keeps its signature and observable result; `merge_tab.py` is not in the diff, and `tests/gui_viewers/test_merge_tab.py` passes unmodified in the final run and in CI.
- Single source of truth. In each session the registry `_links` is the only instance attribute that holds pairing state; reviewer Grep of `quicken_helper/` for `_pairs_ix|_auto_pairs_cache|used_excel` returns no match; every view (`pairs`, `pair_indices`, `pairing_snapshot`, `unmatched_*`, `mapping`) is computed on demand.
- `CategoryMatchSession`: the getter is `dict(self._links.snapshot())`, a new dictionary per read; the setter calls `replace_all(value.items())`, so a many-to-one mapping raises `ValueError` with the session unchanged and names are not validated against the category lists (as before). `auto_match` links each returned pair in order without clearing: a pair for an already-mapped Excel name replaces it (unchanged), and an existing entry that maps a different Excel name to the same QIF name is removed (the accepted change). `manual_match` validation order and messages are unchanged; `manual_unmatch` returns `True` only when an entry existed; `unmatched` keeps input order; `_map_cell` uses `right_of(key)` with the key as fallback, equivalent to `mapping.get(key, key)` because stored values are never `None`, and the `""` key case is unchanged (existing test `test_apply_to_excel_maps_missing_and_numeric_cells` passes).

#### Typing and API notes

- New public API: `CrossReferenceRegistry`; `MatchSession.excel_index_for`, `bank_index_for`, `pair_indices`, `pairing_snapshot`.
- Changed public API: `CategoryMatchSession.mapping` attribute to property; disclosed in the PR body under "Behavior and API Changes" (AC-26).
- The getter is typed `dict[str, str]` and the setter accepts `Mapping[str, str]`; Pyright strict accepts the asymmetric property types.

#### Error handling and logging

- `ValueError` and `IndexError` are raised before any state change; messages include the offending value or index. No handler or log call is added; the existing `MatchSession` log messages are kept.

#### Scope revisions

The reviewer checked the factual basis of each revision in spec `## Scope Revisions` against the code at the head: `DataSession` (`controllers/data_session.py`) neither creates nor holds a `MatchSession` (Grep); `MergeTab._m_load` creates the session (`merge_tab.py` line 429), and `merge_tab.py` is a file-size baseline file; no tab or exporter recomputes pairings (all read `pairs` or `unmatched_*`); `hypothesis` is not in `pyproject.toml`; `CategoryMatchSession` has no production caller; `ExcelTxnGroup.gid` exists while `map_group_to_excel_txn` is the named follow-up. The revisions are consistent with the issue's own constraint that the registry must not become a second source of truth, and each deferred item is recorded as a follow-up.

---

## Test Quality Audit

The new tests assert exact snapshots after each operation, exact error messages, exact accessor results at both index boundaries, and exact mappings after `auto_match`. The operation-sequence table covers `link` with each eviction case, the relink no-op, `unlink_left`, `unlink_right` (present and absent), `clear`, and `replace_all`, and asserts the invariant after every step. Fail-before records show 9 `AttributeError` failures for the `MatchSession` accessors and 4 failures for the `CategoryMatchSession` changes against the unmodified modules, with the labeled controls passing.

Intentional test updates: the reviewer diff of `tests/controllers/test_category_match_session.py` shows exactly two changed existing lines (`s.mapping["a"] = "A"` and `s.mapping["x"] = "A"` rewritten as whole-dictionary assignments with the same content); every other change in the file is an added test. No assertion is removed or loosened. The four pre-existing `# type: ignore` comments in that file are unchanged.

### Reviewed test and QA artifacts

- `tests/controllers/test_cross_reference_registry.py` (486 lines) — operations, eviction, `None`, `replace_all` validation, snapshot order and isolation, JSON, operation sequences.
- `tests/controllers/test_match_session_registry.py` (266 lines) — view consistency, value-equal transactions, accessors, controls.
- `tests/controllers/test_category_match_session.py` (469 lines) — two rewrites plus seven new tests.
- `evidence/regression-testing/fail-before.match-session.2026-12-03T02-26.md`, `fail-before.category.2026-12-03T02-29.md`, `pass-after.category.2026-12-03T02-30.md`.
- `evidence/qa-gates/final-qc-python-static.2026-12-03T02-36.md`, `final-qc-pytest.2026-12-03T02-36.md`, `coverage-per-file.2026-12-03T02-36.md`, `scope-check.2026-12-03T02-36.md`, `self-review.2026-12-03T02-36.md`, `ci-run.2026-12-03T02-43.md`.

### Quality assessment prompts

- **Determinism:** fixed dates and literal values; no clock, randomness, or file access.
- **Isolation:** no shared state; one function-scoped `monkeypatch` of `fuzzy_autopairs`.
- **Speed:** 941 tests in 11.21 s in CI.
- **Diagnostics:** assertion messages name the value or index; parametrize ids name the case.
- **Location:** all test files are under `tests/controllers/`; none is colocated with production code.

---

## Security / Correctness Checks

| Check | Status | Evidence |
|---|---|---|
| No secrets in code | ✅ PASS | No credentials or tokens in the diff. |
| No unsafe subprocess or command construction | ✅ PASS | No subprocess use added. |
| Input validation at boundaries | ✅ PASS | `None` rejected by the registry; indices validated by `_assert_index` before every registry call in `MatchSession`; category names validated in `manual_match` as before. |
| Error handling remains explicit | ✅ PASS | No broad handler added; validation precedes mutation. |
| Configuration / path handling is safe | ✅ PASS | `pyproject.toml`, `poetry.lock`, and `config/file-size-baseline.json` unchanged; no coverage `omit` or `exclude`; added-line scan finds no `noqa`, `type: ignore`, `pyright:`, or `pragma`. |
| CI workflow change | N/A | `.github/` unchanged. |
| Documentation accuracy and tone | ✅ PASS | Docstrings match the traced behavior; records are factual and neutral. The PR body verification line is stale (Minor finding). |

---

## Research Log

No external research was required. The reviewer read the new module and both session modules at base and head, Grep-searched every consumer of `MatchSession` and every reference to `CategoryMatchSession`, `_assert_index`, `_pairs_ix`, `_auto_pairs_cache`, `used_excel`, and `hypothesis`, cross-read the totals and per-file summaries of `artifacts/python/coverage.json`, re-counted logical lines of every changed Python file, scanned the added lines for suppression and temporary-file tokens, and confirmed the PR head, check rollup, CI log lines, and PR body with `gh`.

---

## Verdict

The registry keeps both indices exact inverses after every operation, rejects invalid input before mutation, and produces an isolated, ordered, JSON-ready snapshot. `MatchSession` is observably equivalent to the `_pairs_ix` implementation for every member used by `merge_tab.py`, `match_excel.py`, and `category_popout.py`, and both sessions hold pairing state in exactly one place. `CategoryMatchSession` implements the specified getter, setter, and eviction rule, and the two behavior changes are stated in the PR body. Every new and modified production file is at 100% line coverage, no suppression, pragma, or exclusion is added, and CI is green at `7525ac394ceb2a26731509282275df4c86916490`. No blocking finding.
