# Self-Review: Phase 12 Configurable Pipelines (#42)

Timestamp: 2026-12-03T05-40
Command: walk of the policy-audit, code-review, and feature-audit checklists staged under `SCRATCH/templates/` against `git diff BASE` plus the working-tree changes of `quicken_helper/`, `tests/`, `pyproject.toml`, `poetry.lock`, and `.gitignore`. Supporting scans: `SCRATCH/issue-42-docscan.py` (docstrings), `SCRATCH/issue-42-commentscan.py` (loop and comprehension intent comments), and `SCRATCH/issue-42-scope.sh` (scope, suppressions, determinism)
EXIT_CODE: 0
Output Summary: 0 FAIL rows; every checklist item is PASS or N/A. `.dev/templates/policy_audit/` does not exist in this repository, so the templates staged by the orchestrator were used. `BASE` = `5d3556497d5d8f0f99818ed6a211a2f968269ecc`.

Reviewed scope:
- Production (new): `quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`.
- Tests (new):
  - `tests/controllers/test_pipeline.py`
  - `tests/controllers/test_pipeline_properties.py`
  - `tests/controllers/test_conversion_pipeline.py`
  - `tests/controllers/test_conversion_pipeline_run.py`
  - `tests/controllers/test_conversion_pipeline_properties.py`
  - `tests/gui_viewers/test_convert_tab_pipeline_parity.py`
- Modified: `tests/gui_viewers/headless_tk.py`, `pyproject.toml`, `poetry.lock`, `.gitignore`.

## Policy Audit Checklist

### 1. General Unit Test Policy

| Item | Status | Evidence |
|---|---|---|
| Independence | PASS | No test shares mutable state. The module-level registries and records are frozen or rebuilt per test (`PLAIN` holds frozen steps; `FakeIO` copies `RECORDS`). Every patch goes through `monkeypatch`. The suite passes under `pytest -n auto` (`final-qc-pytest.2026-12-03T05-37.md`). |
| Isolation | PASS | Each test targets one behavior: construction rules, run semantics, loader, writer dispatch, each step, the run function, the task runner, and parity per matrix case. |
| Fast execution | PASS | The full suite of 1177 tests ran in 7.63 s (10 s wall time); the new modules' selections run in under 5 s. |
| Determinism | PASS | No sleep, thread, wall-clock read, or temporary file; the determinism Grep has 0 matches (`scope-check.2026-12-03T05-38.md`). Hypothesis uses `derandomize=True, database=None, deadline=None` on all 9 `@given` tests. |
| Readability | PASS | Descriptive test names, a docstring on every test, and Arrange/Act/Assert comments. |
| Baseline coverage documented | PASS | `evidence/baseline/pytest-coverage-baseline.2026-12-03T04-55.md`: 94.51% line, 91.58% branch. |
| No coverage regression | PASS | `coverage-per-file.2026-12-03T05-38.md`: totals reached 95.36% line and 92.85% branch; 0 `FAIL` lines across 81 files. |
| Changed files meet thresholds | PASS | `pipeline.py` and `conversion_pipeline.py` each have 100% line and 100% branch coverage. |
| New code coverage | PASS | New code is at 100% (189/189 lines, 42/42 branches). |
| Comprehensive coverage | PASS | Every public class and function of both modules is exercised (no missing line or branch). |
| Positive flows | PASS | Valid construction, every ordered selection, allowed request values, both loaders, all 10 writer routes, the filter steps with options, successful runs, and the 11 parity cases. |
| Negative flows | PASS | 11 construction-rule inputs through both entry points, invalid request values (4 parametrized cases and a property), empty names, and duplicate registry names. |
| Edge cases | PASS | An empty selection (source and sink only), all 24 source and sink placements, empty options, cancellation after the last step, and mixed-case suffixes (`BANK.OFX`, `bank.txt`). |
| Error handling | PASS | Step error wrapping, reporter errors (`start`, `advance`, `finish`) not wrapped, `BaseException` not wrapped, parse-error statistics, a writer failure through `TaskRunner`, and a cancellation from the parser. |
| Concurrency | PASS | The `TaskRunner` path is tested over `InlineExecutor` (succeeded, cancelled, failed). The pipeline holds no shared state, and no thread is started in tests by policy. |
| State transitions | PASS | Cancellation before each step k (k = 0 to 3), cancellation after the last step, and the reporter lifecycle (`start` / `advance` / `finish` asserted as whole event lists). |
| Clear failure messages | PASS | Whole-list equality assertions and identity checks name the mismatch; the parity assertion prints the message-box calls on failure. |
| Arrange-Act-Assert | PASS | Every test carries `# Arrange`, `# Act`, and `# Assert`, or the combined forms where a phase is empty. |
| Document intent | PASS | Each test has a docstring; each property docstring states its property. |
| Avoid external dependencies | PASS | No network, process, database, or file; all input and output go through monkeypatched seams with in-memory streams. |
| Use mocks/stubs | PASS | Recorders replace the writers, the filter helpers, the loader functions, and the `open_for_read` and `_open_for_write` seams; a stub `ofxparse` module forces the SGML fallback; the headless Tk stubs stand in for the toolkit. |
| Environment stability | PASS | No global configuration, conftest, or environment change. The Hypothesis tool cache is ignored through `/.hypothesis/`, and no `.hypothesis` path appears in `git status`. |
| Pre-submission review | PASS | This artifact. |

### 2. General Code Change Policy

| Item | Status | Evidence |
|---|---|---|
| Clarify the objective | PASS | Issue #42 spec and user story under `FEATURE`. |
| Read existing change plans | PASS | Plan `plan.2026-12-02T23-07.md`, executed task by task. |
| Document the plan | PASS | The plan file, with every task checked off and evidence written per task. |
| Simplicity first | PASS | One frozen step dataclass, one `Pipeline` class, and pure functions for the rules and filter steps; no framework. |
| Reusability | PASS | The conversion pipeline reuses `helpers` filters, the existing loaders and writers, and the #40 progress contract. |
| Extensibility | PASS | Steps are selected by name through `step_registry` and `build_pipeline`; the loader and writer are injectable; the parameters of the public functions are keyword-only. |
| Separation of concerns | PASS | Pure filter steps; I/O only in the injected loader and writer; no Tk state in the controller. |
| Cohesive modules | PASS | `pipeline.py` holds the generic pipeline; `conversion_pipeline.py` holds the conversion specialization. |
| File size (at or below 800; below 500 per AC-29) | PASS | The largest files are 499 lines (`test_pipeline.py` and `test_conversion_pipeline_run.py`) and 496 lines (`pipeline.py`); none is at or above 700. |
| Public vs internal | PASS | Helpers have a `_` prefix (`_first_repeated_name`, the `_check_*` functions, `_run_step`, `_transaction_record`, `_QFX_SUFFIXES`). |
| No circular dependencies | PASS | `pipeline.py` imports only the standard library and `utilities.progress`. `conversion_pipeline.py` imports `pipeline.py` and the existing modules, and none of those imports it back. |
| Descriptive names | PASS | For example `MissingRequiredStepError`, `conversion_step_registry`, and `run_conversion_pipeline`. |
| Docs/docstrings | PASS | `issue-42-docscan.py` reports 0 definitions without a docstring across the 9 new or modified files (227 definitions). |
| Comment why | PASS | Decision comments on the dispatch order, rule order, suffix branch, and cancellation ordering. |
| Formatting | PASS | `black --check .`: 174 files unchanged. |
| Linting | PASS | `ruff check --no-fix`: All checks passed! |
| Type checking | PASS | `pyright`: 0 errors. |
| Testing | PASS | 1177 passed. |
| Full toolchain loop | PASS | [P4-T1] and [P4-T2] ran in one clean pass with no restart. |
| Explicit reporting | PASS | `final-qc-python-static.2026-12-03T05-36.md`, `final-qc-pytest.2026-12-03T05-37.md`. |
| Summarize changes / design choices / next steps | PASS | `follow-ups.2026-12-03T05-39.md` and the deviation record `deviation-conversion-tests.2026-12-03T05-28.md`. |
| Update supporting documents | N/A | No README or runbook covers the controllers; the spec and user-story check-offs are updated. |

### 3A. Python Code Change Policy

| Item | Status | Evidence |
|---|---|---|
| Black / Ruff / Pyright / Pytest | PASS | See section 2. |
| Strong typing | PASS | PEP 695 generics under Pyright strict. `Any` appears only in `TxnDict = dict[str, Any]`, with a comment stating that the record values have no common static type. |
| Dataclasses for value objects | PASS | `PipelineStep`, `ConversionRequest`, and `ConversionContext` are frozen dataclasses. |
| Protocols/ABCs | N/A | The design has one implementation per concept; steps are plain callables typed by `StepFunction`. |
| Avoid utility classes | PASS | Module-level functions; no static-only classes. |
| Specific exceptions | PASS | Four `PipelineConfigurationError` subclasses and `PipelineStepError`. The only broad handler is `_run_step`'s `except Exception`, which re-raises as `PipelineStepError` with the cause. |
| Logging over print | PASS | No `print`; the modules do not configure logging. |
| Invariants at construction | PASS | `PipelineStep.__post_init__` and `ConversionRequest.__post_init__`; `Pipeline.__init__` applies rules 2 to 4. |

### 4A. Python Unit Test Policy

| Item | Status | Evidence |
|---|---|---|
| Use Pytest | PASS | Pytest with `monkeypatch`; Hypothesis for properties; no other runner. |
| Coverage expectation | PASS | 100% for the new code; repository 95.36% line and 92.85% branch, read from the final QC artifact. The CI result of `Enforce Python coverage thresholds` belongs to AC-31 and is left to the orchestrator. |
| Focused unit tests / mocking sparingly / organization | PASS | Real pure code paths are used where possible: the real parser, the real filters, and the real `ConvertTab` in the parity test. Tests mirror `quicken_helper/controllers/` under `tests/controllers/`. |
| Naming / docstrings | PASS | `test_<unit>_<behavior>` names with docstrings. |
| No alternative runners | PASS | Pytest only, through the launcher. |

## Code Review Checklist

| Item | Status | Evidence |
|---|---|---|
| Findings: Blocker or Major | PASS | None found. |
| Findings: Warning (file at or above 700 lines) | N/A | No file reaches 700 lines. |
| Python implementation quality | PASS | Construction rules are applied in the stated order; run semantics match the `Pipeline.run` docstring and are tested event by event. |
| Error handling and logging | PASS | See 3A. |
| Test quality: determinism, isolation, speed, diagnostics | PASS | See section 1. |
| No secrets in code | PASS | None present. |
| No unsafe subprocess or command construction | N/A | No subprocess in the reviewed scope. |
| Input validation at boundaries | PASS | `ConversionRequest` validates the four option fields, including untyped input; the property test covers arbitrary text. |
| Error handling remains explicit | PASS | Cancellation is unwrapped; step errors are wrapped with the step name and cause. |
| Configuration / path handling is safe | PASS | Paths are passed through unchanged; the caller decides the overwrite policy; no path is built from untrusted text. |
| Research log | N/A | No external research was required beyond the feature research artifact. |

## Feature Audit Checklist

| Item | Status | Evidence |
|---|---|---|
| AC sources resolved from `issue.md` work mode (`full-feature`) | PASS | `spec.md` (AC-1 to AC-34) and `user-story.md`. |
| Every in-scope AC evaluated with evidence | PASS | `FEATURE/evidence/other/ac-verification.2026-12-03T05-40.md` has one row per AC-1 to AC-29 and AC-32 to AC-34. |
| AC-30 and AC-31 left for the orchestrator | PASS | Both are unchecked in `spec.md`. |

## Required Specific Rows

| Item | Status | Evidence |
|---|---|---|
| AC-22: module docstrings state that steps other than the source and sink perform no I/O | PASS | `pipeline.py` "Purity and I/O"; `conversion_pipeline.py` "Responsibilities and boundaries", first bullet. |
| AC-22: I/O occurs only in the injected loader and writer | PASS | Same sections of both module docstrings. |
| AC-22: no production caller until the sidecar exists | PASS | `pipeline.py` "Callers"; `conversion_pipeline.py` third bullet. |
| AC-22: `ConvertTab.run_conversion` keeps a duplicate until the Tk interface is retired | PASS | `pipeline.py` "Callers"; `conversion_pipeline.py` fourth bullet. |
| AC-22: the `Pipeline.run` docstring states the progress, cancellation, and error-wrapping semantics | PASS | The `Pipeline.run` docstring sections "Progress", "Cancellation", and "Errors". |
| Commenting rule: docstrings on every class and function | PASS | `issue-42-docscan.py`: `TOTAL_MISSING=0`. |
| Commenting rule: intent comments on loops and non-trivial comprehensions; decision comments on branches | PASS | `issue-42-commentscan.py` flagged non-trivial comprehensions without a comment directly above. Comments were added before [P4-T1] in `pipeline.py` (4), `test_pipeline.py` (1, moved), `test_pipeline_properties.py` (3), `test_conversion_pipeline.py` (1), `test_conversion_pipeline_run.py` (1), and `test_conversion_pipeline_properties.py` (1). The remaining unflagged items are single-predicate `all(...)` or `sum(...)` expressions inside assertions or counters. Branches carry decision comments, for example the dispatch order in `write_conversion_output`, the suffix branch in `load_conversion_transactions`, and the pipeline default in `run_conversion_pipeline`. |
| AC-33: `test_property_composition_runs_each_step_once_in_order` states its property | PASS | Its docstring states the left fold, the call log equal to `step_names`, and the event list. |
| AC-33: `test_property_construction_matches_rule_oracle` states its property | PASS | Its docstring states success exactly when the oracle reports no violation, otherwise the oracle's first violated rule and `step_name`, and that no step function is called. |
| AC-33: `test_property_build_pipeline_reports_first_unknown_name` states its property | PASS | Its docstring states the first unregistered name, otherwise the same outcome as `Pipeline`. |
| AC-33: `test_property_step_registry_maps_unique_names_in_order` states its property | PASS | Its docstring states that the keys are in input order and each value is the given step by identity. |
| AC-33: `test_property_step_registry_rejects_repeated_names` states its property | PASS | Its docstring states `DuplicateStepError` naming the first repeated name. |
| AC-33: `test_property_request_validation_names_first_undocumented_field` states its property | PASS | Its docstring states success exactly when all values are documented, otherwise `ValueError` naming the first undocumented field in declaration order. |
| AC-33: `test_property_filter_step_equals_helper_and_keeps_input` states its property | PASS | Its docstring states the tuple equal to the `helpers` result, identity of the records, and an input equal to the deep copy. |
| AC-33: `test_property_filter_step_with_empty_options_keeps_records` states its property | PASS | Its docstring states that records equal the input in order. |
| AC-33: `test_property_filter_steps_commute` states its property | PASS | Its docstring states the same record objects in the same order for both orders. |
