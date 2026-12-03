---
name: qif-round-trip-pitfalls
description: QIF round-trip test fixtures that look valid but cannot pass; check these at preflight of parser or writer plans
metadata:
  type: project
---

Found at issue #36 preflight (2026-12-03):

- `QTransaction.emit_category` writes `L--Split--[/tag]` whenever splits exist, so a parsed `LFood/Trip` transaction with splits re-parses with category `--Split--`; a full-equality round trip needs `L--Split--/<tag>` in the input.
- The parser finds transactions only after an `!Account ... ^ / !Type:` block; text written by `legacy_write` without an `account` key parses to zero transactions.
- A split without a `$` line raises `ValueError` ("Error constructing ISplit"), not an assertion failure.
- A test that indexes `break_into_sections(...)["Account"]` raises `KeyError` when the key is absent; plans that state `AssertionError` need an `"Account" in sections` assert first.

**Why:** each one makes a planned fail-before or pass-after outcome wrong while the plan text reads correctly.
**How to apply:** at preflight, trace each round-trip fixture through `emit_qif`/`legacy_write` and back through the parser before accepting the stated outcome.
