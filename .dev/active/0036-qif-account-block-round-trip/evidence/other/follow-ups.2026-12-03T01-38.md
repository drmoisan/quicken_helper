# Follow-ups and Declined Items (Issue #36, [P4-T6])

Timestamp: 2026-12-03T01-38
Command: none (record transcribed from spec `## Declined Items and Follow-ups`, plus one preflight observation requested by the orchestrator)
EXIT_CODE: 0
Output Summary: Nine entries from the spec (two declined, seven follow-ups), each with its decision and reason, plus one additional follow-up from preflight. This issue changes none of them.

## Entries from spec `## Declined Items and Follow-ups`

1. **Item (d), the `$` line in `!Type:Invst` read as `transfer_amount`.** Decision: declined ("not changed; matches format"). Reason: the mapping matches the emitter (`QTransaction.emit_qif` writes `$<transfer_amount>` for a security), so the model round-trips consistently, and no repository input shows an investment split. That `$` in an investment record is the transferred amount is general knowledge, not verified in the repository.
2. **CSV Tag and Labels columns written empty** (`quicken_helper/gui_viewers/csv_profiles.py`; `write_csv_quicken_windows` in `quicken_helper/legacy/qif_writer.py`). Decision: declined. Reason: populating them is a CSV-format decision in a fourth production file, outside the three-file scope.
3. **CSV date form.** Decision: follow-up. Reason: the CSV writers in `csv_profiles.py` write `date` verbatim (ISO from `to_dict`); this change normalizes only the QIF writer.
4. **Dict section overwrite in `break_into_sections`.** Decision: follow-up (needs a failing test). Reason: `break_into_sections` returns a dict, so a section key that recurs non-consecutively keeps only its last slice; a file that interleaves another section between transaction blocks would lose the earlier blocks.
5. **Two-`/` unpacking error.** Decision: follow-up (needs a failing test). Reason: `[rec["category"], rec["tag"]] = value.split("/")` raises an unpacking `ValueError` for an `L` or `S` value with two `/` characters, failing the whole parse.
6. **`!` inside a transaction body.** Decision: follow-up (needs a failing test). Reason: the transaction pattern body `([^!]*)` ends a group at the first `!` in any line, for example a payee containing `!`.
7. **`QuickenFile.emit_qif` header arguments.** Decision: follow-up. Reason: with the transactions flag, `emit_qif` calls `emit_section`, which passes `with_header` positionally into `with_account` and never sets `with_type`, so that output lacks `!Type:` headers.
8. **`transfer_amount` not written by `legacy_write`.** Decision: follow-up. Reason: `legacy_write` does not write the `transfer_amount` key that `to_dict` emits for securities.
9. **Unknown account record codes.** Decision: follow-up. Reason: account record codes outside `N, D, T, L, /, $` raise `ValueError` outside the `try` in `parse_account_entry`, failing the whole parse.

## Additional follow-up from preflight

10. **`QTransaction.emit_category` writes `L--Split--` for a transaction with splits.** Decision: follow-up (outside the three-file scope of the planned change; needs a failing test). Observation: for a transaction that holds splits, `emit_category` writes `L--Split--` (or `L--Split--/<tag>`) in place of the transaction's real category. A categorized split transaction therefore does not round-trip unchanged: a parsed transaction with `LFood/Trip` and splits re-parses with category `--Split--`. The [P1-T2] round-trip fixture uses `L--Split--/Trip` as input for this reason (preflight fix 1 in `FEATURE/evidence/other/preflight-fixes.2026-12-03T01-08.md`).
