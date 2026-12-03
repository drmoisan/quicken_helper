# Intentional Test Updates (Issue #36, [P4-T5])

Timestamp: 2026-12-03T01-38
Command: git diff BASE -- tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py tests/data_model/q_wrapper/test_qif_transaction_ordering.py tests/data_model/q_wrapper/test_qif_transaction_regressions.py tests/legacy/test_qif_to_csv_unit.py
EXIT_CODE: 0
Output Summary: Four intentional updates to existing tests ([P1-T1], [P2-T2], [P2-T3], [P3-T2]). Each reflects a behavior change of this issue, and each has a fail-before artifact. The diff of the four files shows no other changed assertion. The only other change in these files is the new test of [P2-T1] (an addition, not an update). No assertion was removed or weakened outside the listed updates.

`BASE` = `git merge-base origin/main HEAD`.

## Updates

### 1. [P1-T1] `tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py::test_investment_security_survives_emit_and_reparse`

- Old: re-parsed `_header("Brokerage", "Invst") + first.emit_qif() + "\n"` (the transaction lines under the input header, without the emitted account block); asserted one transaction and equal securities.
- New: re-parses `first.emit_qif(with_account=True, with_type=True) + "\n"`; asserts one transaction, `reparsed[0] == first` (added), and equal securities (unchanged). The docstring sentence about the issue #34 deviation is removed, and the module docstring states that one test parses emitted text.
- Behavior change: the parser now classifies a single account block with a `D` line as part of the transaction section (AC-1). The reduced form had avoided the parser defect. The update strengthens the test (one assertion added, none removed).
- Fail-before: `FEATURE/evidence/regression-testing/fail-before.parser-ac1.2026-12-03T01-13.md`.

### 2. [P2-T2] `tests/data_model/q_wrapper/test_qif_transaction_ordering.py`

- `test_is_valid_reports_required_fields[overrides2-True]` and `[overrides3-True]`: old expectation `False` for `{"amount": Decimal(0)}` and `{"category": ""}`; new expectation `True`. The docstring now states the date-only rule. The sentinel-date row still expects `False`.
- `test_to_dict_rejects_invalid_transaction`: old arrangement `make_txn(category="")` with `match="Invalid Transaction"`; new arrangement `make_txn(txn_date=date(1900, 1, 1))` with `match="Must have a date"`. The docstring names the sentinel date. The test still asserts that `to_dict` raises `ValueError` for an invalid transaction.
- Behavior change: `is_valid` requires only a non-sentinel date, and the `to_dict` message names the date (AC-10). Amount and category are data, not validity.
- Fail-before: `FEATURE/evidence/regression-testing/fail-before.is-valid.2026-12-03T01-28.md` (`[P2-T2] run` section).

### 3. [P2-T3] `tests/data_model/q_wrapper/test_qif_transaction_regressions.py::test_is_valid_accepts_blank_category_with_splits`

- Rows `[blank-category-without-splits]` and `[zero-amount]`: old expectation `False`; new expectation `True`. `[missing-date]` stays `False`; `[blank-category-with-split]` stays `True`. The docstring states the date-only rule.
- Behavior change: same as update 2 (AC-10).
- Fail-before: `FEATURE/evidence/regression-testing/fail-before.is-valid.2026-12-03T01-28.md` (`[P2-T3] run` section).

### 4. [P3-T2] `tests/legacy/test_qif_to_csv_unit.py::test_write_qif_basic_bank_record_in_memory`

- Old: `assert "D2025-01-02" in text  # dates are written as strings directly`.
- New: `assert "D01/02/2025" in text  # dates are written as MM/DD/YYYY`.
- Behavior change: `legacy_write` normalizes parseable dates to `MM/DD/YYYY` (AC-8).
- Fail-before: `FEATURE/evidence/regression-testing/fail-before.writer.2026-12-03T01-32.md` (`[P3-T2] run` section).

## Diff of the four files from BASE

```diff
diff --git a/tests/data_model/q_wrapper/test_qif_transaction_ordering.py b/tests/data_model/q_wrapper/test_qif_transaction_ordering.py
@@ -70,14 +70,14 @@ def make_txn(
     [
         ({}, True),
         ({"txn_date": date(1900, 1, 1)}, False),
-        ({"amount": Decimal(0)}, False),
-        ({"category": ""}, False),
+        ({"amount": Decimal(0)}, True),
+        ({"category": ""}, True),
     ],
 )
 def test_is_valid_reports_required_fields(
     overrides: dict[str, object], expected: bool
 ) -> None:
-    """``is_valid`` requires a real date, a non-zero amount, and a category."""
+    """``is_valid`` requires only a real date; amount and category are data, not validity."""
@@ -261,10 +261,10 @@ def test_to_dict_with_default_account_serializes_fields() -> None:
 def test_to_dict_rejects_invalid_transaction() -> None:
-    """``to_dict`` raises ``ValueError`` for a transaction without a category."""
+    """``to_dict`` raises ``ValueError`` for a transaction with the sentinel date 1900-01-01."""
     # Arrange
-    txn = make_txn(category="")
+    txn = make_txn(txn_date=date(1900, 1, 1))
 
     # Act / Assert
-    with pytest.raises(ValueError, match="Invalid Transaction"):
+    with pytest.raises(ValueError, match="Must have a date"):
         txn.to_dict()
diff --git a/tests/data_model/q_wrapper/test_qif_transaction_regressions.py b/tests/data_model/q_wrapper/test_qif_transaction_regressions.py
@@ -91,9 +91,9 @@ def test_emit_qif_writes_cleared_status_value(
     ("txn_date", "amount", "with_split", "expected"),
     [
         (date(2025, 1, 2), Decimal("-5"), True, True),
-        (date(2025, 1, 2), Decimal("-5"), False, False),
+        (date(2025, 1, 2), Decimal("-5"), False, True),
         (date(1900, 1, 1), Decimal("-5"), True, False),
-        (date(2025, 1, 2), Decimal("0"), True, False),
+        (date(2025, 1, 2), Decimal("0"), True, True),
     ],
@@ -105,7 +105,7 @@ def test_emit_qif_writes_cleared_status_value(
-    """A blank category is valid with splits; no splits, no date, or zero amount stays invalid."""
+    """Only the date decides validity: a blank category or zero amount is valid, the sentinel date is not."""
@@ -115,3 +115,16 @@ def test_is_valid_accepts_blank_category_with_splits(
     # Assert
     assert result is expected
+
+
+def test_to_dict_accepts_uncategorized_zero_amount() -> None:
+    """``to_dict`` of a dated transaction with no category and a zero amount does not raise."""
+    # Arrange
+    txn = QTransaction(date=date(2025, 1, 2))
+
+    # Act
+    record = txn.to_dict()
+
+    # Assert
+    assert record["category"] == "", "the blank category must be written as is"
+    assert record["amount"] == "0", "the zero amount must be written as is"
diff --git a/tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py b/tests/data_model/qif_parsers_emitters/test_qif_file_parser_emitter_transactions.py
@@ -1,8 +1,9 @@
 Each test builds an in-memory QIF string with the account header form
-``!Account / N<name> / T<type> / ^ / !Type:<type>`` and parses it; no file is
-read or written.
+``!Account / N<name> / T<type> / ^ / !Type:<type>`` and parses it; one test
+also parses the text that ``QTransaction.emit_qif`` emits. No file is read or
+written.
@@ -120,24 +121,24 @@ def test_parse_investment_transaction_accepts_security_fields() -> None:
 def test_investment_security_survives_emit_and_reparse() -> None:
-    """A parsed security is emitted with the transaction and parsed back unchanged.
+    """A parsed transaction emitted with its account block parses back unchanged.
 
-    The emitted transaction lines are re-parsed under the same account header as
-    the input. The account block written by ``emit_qif(with_account=True)``
-    carries a ``D`` line that the parser's account-list heuristic does not accept
-    (recorded as a deviation for issue #34, outside F3).
+    The transaction is emitted with ``emit_qif(with_account=True,
+    with_type=True)``, so the output carries its own ``!Account`` block (with
+    the ``D`` line that ``QAccount.qif_entry`` writes) and ``!Type:`` header,
+    and the re-parse must yield one transaction equal to the first.
     """
     # Arrange
-    header = _header("Brokerage", "Invst")
-    text = header + "D01/02/2024\nT-30\nYACME\nI10\nQ3\nO1\n^\n"
+    text = _header("Brokerage", "Invst") + "D01/02/2024\nT-30\nYACME\nI10\nQ3\nO1\n^\n"
     first = _parse_transactions(text)[0]
-    emitted = header + first.emit_qif() + "\n"
+    emitted = first.emit_qif(with_account=True, with_type=True) + "\n"
 
     # Act
     reparsed = _parse_transactions(emitted)
 
     # Assert
     assert len(reparsed) == 1, "the emitted transaction must parse again"
+    assert reparsed[0] == first, "the re-parsed transaction must equal the first"
diff --git a/tests/legacy/test_qif_to_csv_unit.py b/tests/legacy/test_qif_to_csv_unit.py
@@ -154,7 +154,7 @@ def test_write_qif_basic_bank_record_in_memory(memfs: object) -> None:
-    assert "D2025-01-02" in text  # dates are written as strings directly
+    assert "D01/02/2025" in text  # dates are written as MM/DD/YYYY
```
