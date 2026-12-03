# Code Review: Post-Epic Cleanup (#58)

---

**Review Date:** 2026-12-03
**Reviewer:** feature-review agent
**Feature Folder:** `.dev/active/0058-post-epic-cleanup`
**Feature Folder Selection Rule:** The folder named in the delegation and matching the branch issue number 58.
**Base Branch:** `origin/main` (merge base `a5ae25e3a8d30cdc744ed8b5644f3babcd138dbe`)
**Head Branch:** `feature/post-epic-cleanup-58` (reviewed head `04bfc2c4d50ad1d3dac611eaaf6e37df5f27e802`; pull request 59, open)
**Review Type:** Initial review of the full branch diff

---

## Executive Summary

The review covers the full diff `a5ae25e..04bfc2c` (78 paths: 10 production code files, 2 contract files, `ci.yml`, `docs/developer-tooling.md`, 14 test files, and the feature-folder documents and evidence). All seven checks of workflow `CI` passed on pull request 59 at the reviewed head (`gh pr checks 59`, reviewer run).

**What changed:**
- Transfer guard: `is_transfer_category` and `holds_transfer` in the new `quicken_helper/controllers/transfer_guard.py`; `apply_excel_splits` skips and counts a pair whose Excel side has splits and whose bank transaction holds a transfer, and returns `int`; `CategoryMatchSession.auto_match` offers only non-transfer QIF names to `fuzzy_autopairs`.
- Payload: `SidecarServices.apply_excel_splits` returns the count; `session.save` returns `transfers_skipped` (integer for `merged_qif`, `null` for `normalized_excel`); the schema declares it required with `["integer", "null"]` and `minimum: 0`; the example includes `0`; the renderer status line appends the skipped count when it is a number greater than 0. Protocol version `1.0` unchanged.
- Follow-ups: digit-only QIF date text written unchanged; CSV Tag and Labels columns filled from `tag`; `except Exception` narrowed to `ValueError`; `PipelineStep` role validated; docstrings added.
- CI: cancellation wording, the threshold step reads only the `## Coverage Thresholds` section, and `poetry check --lock` runs before `Install dependencies`. The dependency-review job is deferred on a recorded HTTP 404.

**Transfer guard correctness (reviewed in detail):**
- `is_transfer_category` strips the text, requires a leading `[`, and searches for `]` from index 2. Verified by reading: `[Savings]` True; ` [Savings] ` True (outer whitespace stripped); `[Savings]/Class` and `[Savings]:Sub` True; `[]` False (the only `]` is at index 1); `[Savings` False; `Savings` False; `Food:[x]` False (bracket not at the start, so bracketed text inside a longer category is not a transfer); empty string False. `[ ]` (whitespace-only name) is True; see the Low note.
- `holds_transfer` checks the transaction category first and then `any` split-line category; both fields are typed `str` in `ITransaction` and `ISplit`, and no production assignment of `None` to a category exists (Grep), so `.strip()` cannot fail on a `None` value under the declared types.
- `apply_excel_splits` keeps the no-splits check first, so a transfer paired with an Excel side without splits is neither changed nor counted (spec B1). A skipped transfer keeps its split list object, its category, and every other field (`test_apply_keeps_every_field_of_skipped_transfer` compares `to_dict()`), stays matched, and is written with its `L[Savings]` line by the matched-only export.
- Non-transfer pairs follow the unchanged code path; `test_apply_changes_non_transfer_pair_as_before` covers both `clear_top_category` values in a session that also holds a transfer. Bracketed categories on the Excel side are copied as before (B1 last bullet, `test_apply_copies_bracketed_excel_split_category`).
- Auto-match: the filter applies only to the candidate list; `qif_cats`, `unmatched()`, and `manual_match` keep transfer names (tests for each). A zero threshold does not pair a transfer name.

**`transfers_skipped` across layers:** Python handler (both branches emit the key), schema (`required`, `additionalProperties: false` kept), example, Python contract test (`test_sidecar_save_transfers.py`: declaration, accept `0`, `3`, `null`, reject `-1`, `"1"`, `1.5`, required), TypeScript contract test (accept `0` and `null`, reject `-1` and `"1"`, missing key), renderer (`typeof` narrowing), and the view test. `PROTOCOL_VERSION` and `v1-methods.ts` are not in the diff; the packaging smoke handshake requiring `1.0` passed in CI.

**Top 3 risks:**
1. Transfer detection depends on bracket syntax only; malformed forms such as `[Savings` (no closing bracket) are not protected (Info; matches the spec rule).
2. The missing-heading branch of the CI threshold step is verified by a scratch extraction of the step script, not by a CI run (Info; CI exercised the success path).
3. The dependency-review job remains deferred until the owner enables the dependency graph (Info; recorded follow-up).

**PR readiness recommendation:** **Ready** — commit the AC check-off and the CI evidence, then confirm the run on the final head at S9.

---

## Findings Table

| Severity | File | Location | Finding | Recommendation | Rationale | Evidence |
|---|---|---|---|---|---|---|
| Low | `quicken_helper/controllers/transfer_guard.py` | `is_transfer_category`, `stripped.find("]", 2)` | A whitespace-only name between brackets (`[ ]`) is classified as a transfer, because the character after `[` may be a space. No test states this case. The result is the protective direction (the transaction is left unchanged) and matches the spec wording "after at least one character". | Optional: add a parametrized case for `[ ]` that states the intended result, so a later change to the rule is a visible decision. | Records the behavior of an edge the spec does not name explicitly. | Code read; `tests/controllers/test_transfer_guard.py` parameter list |
| Low | `desktop/renderer/merge/rowFormat.ts` | `saveStatusLine` | The suffix reads `Skipped 1 transfer transactions (left unchanged).` for a count of 1. The text is the exact wording required by spec B3 and AC9. | Optional follow-up: singular form for a count of 1, with the spec and tests updated together. | User-facing text quality; not a defect against the spec. | `rowFormat.test.ts` case `"1"`; spec B3 |
| Info | `quicken_helper/controllers/transfer_guard.py` | module | Detection is by bracket syntax only; `[Savings` without a closing bracket, or a transfer that a source file writes in another form, is not detected. | None for this feature. | Matches spec B1; QIF transfers use the `[Account]` form. | Spec B1; pull request body `## Risks and Mitigations` |
| Info | `.github/workflows/ci.yml` | `Enforce Python coverage thresholds` | The CI run exercised only the success path. The missing-heading, out-of-section, decoy-section, and low-total paths were verified by running the extracted step script against `CLAUDE.md` variants. `Path.read_text` uses universal newlines, so the `[ \t]*$` heading anchor also matches on a Windows checkout with CRLF line endings. | None. | Explains the verification route for paths CI does not take. | `evidence/qa-gates/threshold-step-check.2026-12-03T14-09.md` (5 of 5 cases) |
| Info | `.github/workflows/ci.yml` | dependency-review job (B6 conditional item) | Deferred: `gh api .../dependency-graph/sbom` returns HTTP 404. The reviewer re-ran the call and observed the same 404. No job, `needs:` entry, or documentation row was added. The issue text states that the graph is available because the repository is public; the API result shows it is not enabled. | Owner enables the dependency graph; then add the job as specified in B6 with the recorded `v5.0.1` SHA. | Follow-up recorded with the check output. | `evidence/other/dependency-review-precheck.2026-12-03T14-10.md`; `follow-ups.2026-12-03T14-13.md` item 13 |
| Info | `tests/sidecar/test_sidecar_context.py` | `case_apply_splits` | The recorder double returns `["txn"]` for a callable now typed to return `int`; the case asserts pass-through of the return value, not its type. Pyright passes because the recorder is typed loosely. | Optional: return an integer such as `3` from the recorder in this case. | Keeps the double aligned with the new return type. | Diff hunk at line 114 |
| Info | `.dev/active/0058-post-epic-cleanup/evidence/` | `qa-gates/ci-run.2026-12-03T14-22.md`, `other/pr-body.2026-12-03T14-22.md` | Both records are untracked in the working tree at review time. | Commit them with the AC check-off. | AC19, AC20, and AC26 cite the CI record as evidence. | `git status` |

---

## Detailed Review Notes

### Contract change and protocol version

- The schema change adds a required property to `finished_result`. A renderer built before this change ignores the extra key (`TaskResult` is an untyped record); a renderer built after it treats an absent key as no suffix. Both ship in one package (D4), so keeping `1.0` is consistent with the stated decision.
- `test_save_schema_declares_transfers_skipped` pins the exact declaration, and both contract tests validate against the files under `contracts/sidecar-protocol/v1/`.

### QIF and CSV follow-ups

- `_qif_date_text` checks `isascii()` and `isdigit()` on the stripped text, so non-ASCII digit characters still go to `to_date`; padded digit text is written with its padding (`D 20250102 `), as tested. ISO, `MM/DD/YYYY`, `M/D'YY`, and `date` inputs keep the existing parametrized test unchanged.
- `float()` raises `ValueError` for unparseable text and `TypeError` only for non-string input; the argument is always `str(...)`, so narrowing to `ValueError` does not change behavior.

### Pipeline step

- The role check uses a `str` copy compared against a `frozenset`; the message lists the sorted allowed roles and the `repr` of the rejected value. The name check runs first, as documented and tested.

### Test policy

- No temporary files, real waits, wall-clock reads, or network calls in the added or changed tests (Grep of added lines; matches occur only in Markdown). Python test basenames are unique. The TSX view test uses fake timers.

### Privacy (owner rule)

- No personal name, e-mail address, host user name, absolute host path, session link, or real financial data in any changed file. Test data is synthetic. The public repository URL in `issue.md` follows the form used by every earlier `issue.md` on `main`.

---

## File Size Advisory

No changed covered file is at or above 700 logical lines. The largest production file is `quicken_helper/legacy/qif_writer.py` at 641 lines, then `match_excel.py` at 576 and `pipeline.py` at 514; the largest test file is `tests/sidecar/sidecar_harness.py` at 493. No Warning row applies. `config/file-size-baseline.json` is not in the diff. `qif_file_parser_emitter.py` is not touched.

---

## Verdict

No blocking finding. Two Low and five Info notes are non-blocking. Recommendation: commit the AC check-off and the CI evidence records, and confirm the run on the final head at S9.
