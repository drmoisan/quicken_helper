# Test Collection Baseline (Phase 0, AC-3, issue #26)

Timestamp: 2026-12-02T15-44
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --collect-only -q tests/controllers/test_qif_loader_protocol.py tests/legacy/test_qdx_probe.py tests/legacy/test_qfx_to_txn.py tests/legacy/test_qif_to_csv_unit.py tests/legacy/test_qif_writer.py tests/legacy/test_qif_writer_extra.py
EXIT_CODE: 0
Output Summary: 45 tests collected. Per-file collected counts (node IDs grouped by file):

| File | Collected |
|---|---|
| `tests/controllers/test_qif_loader_protocol.py` | 7 |
| `tests/legacy/test_qdx_probe.py` | 12 |
| `tests/legacy/test_qfx_to_txn.py` | 5 |
| `tests/legacy/test_qif_to_csv_unit.py` | 6 |
| `tests/legacy/test_qif_writer.py` | 8 |
| `tests/legacy/test_qif_writer_extra.py` | 7 |

Note: spec AC-3 names a direct `poetry run pytest --collect-only`; the test-execution hook denies direct runners, so collection runs through the launcher pytest suite (plan `## Execution Terms`).
