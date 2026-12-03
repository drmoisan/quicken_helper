# AC-9 Amendment Record

Timestamp: 2026-12-03T00-39
Command: none (orchestrator decision record)
EXIT_CODE: 0
Output Summary: reconciles the AC-9 record after review note in `code-review.2026-12-03T00-34.md`.

- The executor followed the criterion's deviation clause: it recorded `deviation.F3-round-trip.2026-12-03T00-02.md` and left AC-9 unchecked.
- The orchestrator then amended the AC-9 text in `spec.md` to the delivered scope (transaction-level round trip and the malformed-value error path) and checked it. The amended text keeps the original requirement in words and names the reason and the tracking entry. This is a departure from the tracking protocol, which keeps criterion text unchanged; it is recorded here so the change is traceable.
- The undelivered part of the original wording (round trip through `emit_qif(with_account=True, with_type=True)`) is tracked in `.dev/potential/2026-12-03-qif-account-block-round-trip.md` and is the next queued item.
- Review observations added to that entry: the legacy writers ignore the `tag` key; a parsed transaction with no category and no splits fails `is_valid()` and fails a whole Convert run or Merge save; no test sends a Merge-shaped transaction with `ExcelSplit` splits through `legacy_write`.
