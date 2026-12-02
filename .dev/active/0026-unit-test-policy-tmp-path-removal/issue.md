# unit-test-policy-tmp-path-removal (Issue #26)

- Date captured: 2026-12-02
- Author: repository owner
- Status: Promoted -> .dev/active/0026-unit-test-policy-tmp-path-removal/ (Issue #26)

- Issue: #26
- Issue URL: https://github.com/drmoisan/quicken_helper/issues/26
- Last Updated: 2026-12-02
- Work Mode: full-feature

## Problem / Why

`.claude/rules/general-unit-test.md` prohibits the creation and use of temporary files in tests. Six non-GUI test files still write through the pytest `tmp_path` fixture (counts from the issue #22 research, Q7):

- `tests/controllers/test_qif_loader_protocol.py` (2 uses)
- `tests/legacy/test_qdx_probe.py` (17 uses)
- `tests/legacy/test_qfx_to_txn.py` (4 uses)
- `tests/legacy/test_qif_to_csv_unit.py` (2 uses)
- `tests/legacy/test_qif_writer.py` (8 uses)
- `tests/legacy/test_qif_writer_extra.py` (6 uses)

The legacy tracking documents for this work (`docs/agent-f-work.agent.md` to `docs/agent-i-work.agent.md` and `docs/UNIT_TEST_POLICY_VIOLATIONS.md`) were archived by issue #22, so this entry is the open record.

`tests/gui_viewers/test_merge_tab.py` (3 uses) is deferred: the owner has decided to replace the Tk interface, so the file is not reworked now. When it is next modified, it must end at 800 logical lines or fewer (it is above the 800-line hard limit today).

## Proposed Behavior

- Replace filesystem I/O in the six test files with in-memory content passed through injected seams (for example `io.StringIO` or `io.BytesIO` readers and writers, or a path-free loader entry point).
- Where production code under test accepts only a path, add the smallest seam that accepts a text or stream source, without changing existing callers.
- Keep each test's assertions equivalent; do not weaken them.

## Acceptance Criteria (early draft)

- [ ] A search of the six files for `tmp_path`, `tmpdir`, and `tempfile` returns no match.
- [ ] The pytest launcher suite (`sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest`) exits 0, and no per-file coverage figure under `quicken_helper/` drops against the pre-change run.
- [ ] Any production seam added for the tests has its own unit tests and meets the coverage thresholds stated in `CLAUDE.md`.
- [ ] `tests/gui_viewers/test_merge_tab.py` is not modified by this work.

## Constraints & Risks

- Production seams must stay backward compatible with existing callers.
- The legacy QIF writer tests compare line endings; in-memory buffers must preserve the CRLF behavior those tests assert.
- `tests/gui_viewers/test_merge_tab.py` is out of scope until the Tk replacement decision is carried out.

## Test Conditions to Consider

- [ ] Unit coverage of each new in-memory seam (valid input, empty input, malformed input).
- [ ] Parity of written output between the path-based and stream-based entry points.
- [ ] Full launcher run under `-n auto` with no failures.

## Next Step

- [ ] Promote to GitHub issue (feature request template)
- [ ] Create `.dev/active/unit-test-policy-tmp-path-removal/` folder from the template
