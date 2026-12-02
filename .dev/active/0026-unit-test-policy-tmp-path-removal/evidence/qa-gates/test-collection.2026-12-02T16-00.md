# Test Collection: Final vs Phase 0 (AC-3, issue #26)

Timestamp: 2026-12-02T16-00
Command: env -u VIRTUAL_ENV sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest --collect-only -q tests/controllers/test_qif_loader_protocol.py tests/legacy/test_qdx_probe.py tests/legacy/test_qfx_to_txn.py tests/legacy/test_qif_to_csv_unit.py tests/legacy/test_qif_writer.py tests/legacy/test_qif_writer_extra.py
EXIT_CODE: 0
Output Summary: 57 tests collected (Phase 0: 45). Every per-file count is at least its Phase 0 count (`evidence/baseline/test-collection-baseline.2026-12-02T15-45.md`).

| File | Phase 0 | Final |
|---|---|---|
| `tests/controllers/test_qif_loader_protocol.py` | 7 | 7 |
| `tests/legacy/test_qdx_probe.py` | 12 | 20 |
| `tests/legacy/test_qfx_to_txn.py` | 5 | 9 |
| `tests/legacy/test_qif_to_csv_unit.py` | 6 | 6 |
| `tests/legacy/test_qif_writer.py` | 8 | 8 |
| `tests/legacy/test_qif_writer_extra.py` | 7 | 7 |
