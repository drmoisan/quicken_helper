# Deviation: F3 Round Trip (AC-9)

Timestamp: 2026-12-03T00-02
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-34-roundtrip-probe.py
EXIT_CODE: 0
Output Summary: after the F3 fix, a transaction parsed from `!Type:Invst` text and emitted with `emit_qif(with_account=True, with_type=True)` is not returned by `QifFileParserEmitter.parse`. The cause is outside F3, so `## Stop Conditions` (AC-9 round-trip exception) applies: AC-9 stays unchecked and execution continues.

## Observation

- Emitted text (after the F3 fix): `!Account / NBrokerage / TInvst / D / ^ / !Type:Invst / D1/2'24 / YACME / I10 / Q3 / O1 / U-30 / T-30 / L / ^`.
- `parse()` of that text returns no transaction. The same body under a header without the `D` line (`!Account / NBrokerage / TInvst / ^ / !Type:Invst`) parses into one transaction with `security == QSecurity(name="ACME", price=10, quantity=3, commission=1)`.
- `parse_transactions()` of the emitted lines returns the transaction, and the `m/d'yy` date form `1/2'24` parses to 2024-01-02, so the date form is not the cause.

## Cause (outside F3)

- `QAccount.qif_entry(with_header=True)` writes a `D<description>` line in the account block, even when the description is empty.
- `QifFileParserEmitter._is_account_list` classifies a `!Account` header as a transaction section only when the line four positions after it starts with `!Type:`. With the `D` line, `!Type:` is five positions after `!Account`, so the block is classified as an account list and its transactions are not parsed.
- Neither the account-block emission nor the section heuristic is part of F3 (the security field map and the `security` record key), and neither is in the planned change set for this item.

## Handling

- AC-9 is left unchecked for the orchestrator.
- `test_investment_security_survives_emit_and_reparse` keeps the F3 assertions: the security survives emit and re-parse, equals the first parse's security, and `security_exists()` is True after the re-parse. It re-parses the emitted transaction lines (`emit_qif()`) under the same `_header("Brokerage", "Invst")` block used for the input, instead of the `with_account=True, with_type=True` account block. The test's docstring records the reason.
- The fail-before run in `fail-before.F3.*.md` used the `with_account=True` form and failed with AssertionError (re-parse count 0). The revised form also fails before the fix: the first parse yields the default security, so no `Y`/`I`/`Q`/`O` lines are emitted and the re-parsed security does not equal `QSecurity(name="ACME", ...)`.
- The malformed-value part of AC-9 (`Iabc` reaches "Error constructing ISecurity" and raises `ValueError`) passes.

## Follow-up for the orchestrator

Record a follow-up: align `QAccount.qif_entry` account-block output with the parser's account-list heuristic (or make `_is_account_list` tolerate optional `D`, `L`, `/`, `$` account lines), then restore the `with_account=True, with_type=True` round trip.
