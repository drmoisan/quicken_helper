# Research: Phase 12.3 Configurable Pipelines (Issue #42)

- Timestamp: 2026-12-03T04-10 (UTC, supplied by the orchestrator; the researcher has no clock)
- Branch: `feature/phase-12-configurable-pipelines-42`
- Inputs read: `.dev/active/0042-phase-12-configurable-pipelines/issue.md`, `spec.md` (template), `plan.2026-12-02T23-07.md` (template); `docs/archive/code-remediation-phase-5-12.archive.md` (lines 141-145: title only); `CLAUDE.md`; `.claude/skills/execution-environment/SKILL.md`; `.dev/active/0038-phase-12-cross-reference-registry/spec.md`; `.dev/active/0040-phase-12-background-tasks-progress-hooks/spec.md` and `evidence/other/follow-ups.2026-12-03T03-47.md`; the production and test files cited below; `artifacts/python/lcov.info` and `artifacts/python/coverage.json` (post-#40 run: both list `quicken_helper/utilities/progress.py` and `quicken_helper/controllers/task_runner.py`).
- Researcher limits: no Bash, `git`, or `gh`. Facts that need them are marked for the orchestrator.

## Summary

- The QIF-to-CSV and QIF-to-QIF conversion flow exists only inside the Tk method `ConvertTab.run_conversion` (`quicken_helper/gui_viewers/convert_tab.py` lines 359-445). Every operation it calls (loaders, filters, writers) is toolkit-independent and callable without modification, but the sequence, the load-branch selection, the dictionary conversion, and the five-way writer dispatch are Tk-embedded. The planned sidecar cannot call this flow today.
- The merge flow (load, match, manual edits, apply, save) is interactive and stateful (`MatchSession`, mutating `apply_excel_splits`), so it is not a batch pipeline. It is excluded.
- The draft's declarative, versioned configuration format has no consumer: no saved configuration, no file format, no UI, and no sidecar exist. It is speculative and is rejected.
- Recommendation: option (a), a minimal typed `Pipeline` of named steps over a frozen context, with a step registry and construction-time validation, plus one default conversion pipeline proven output-identical to `ConvertTab.run_conversion` by a differential test. Option (c), extracting the conversion flow into a controller, is the core of (a) and is planned as its first phase, so the orchestrator can stop after that phase if it prefers strict minimal scope (decision D1).
- Production footprint: two new files under `quicken_helper/controllers/`, no modified production file. Route: direct (three or fewer production files).

## 1. Current State

### 1.1 Flow locations

| Flow | Location | Pure controller or utility code | Tk-embedded code |
|---|---|---|---|
| QIF load (conversion) | `ConvertTab._load_qif_transactions_with_stats`, `convert_tab.py` 285-332 | `qif_loader.load_transactions_with_stats` (`controllers/qif_loader.py` 95-160); `qfx_to_txns.parse_qfx` (`legacy/qfx_to_txns.py` 46) | Branch selection: `DataSession` cache hit (291-299), `.qfx`/`.ofx` (301-310), loader via `getattr` guard (312-323), dead fallback through `parse_qif_unified_protocol` (325-332, unreachable because `load_transactions_with_stats` always exists). Conversion to dictionaries through the module-private `_txn_to_dict` (24-34). |
| QIF load (merge) | `MergeTab._load_qif_transactions`, `merge_tab.py` 327-378; `_load_excel_transactions` 380-402 | `DataSession.load_qif` / `load_excel` (`controllers/data_session.py` 77-124, 126-178); `match_excel.load_excel_rows` (156), `group_excel_rows` (261) | Session-or-direct selection and the broad `except` fallback (369-376). |
| QIF to CSV / QIF conversion | `ConvertTab.run_conversion`, `convert_tab.py` 359-445 | Filters `filter_date_range` and `apply_multi_payee_filters` (`gui_viewers/helpers.py` 75-96, 142-194; no `tkinter` import); writers `io_service.write_qif` / `write_csv` (`controllers/io_service.py` 83-113, 116-161), `qif_writer.write_csv_flat` / `write_csv_exploded` (`legacy/qif_writer.py` 198-246, 249-295) | Path validation call (363-368; `validate_conversion_paths` 55-80 is already pure), overwrite prompt (374-379), option reads from Tk variables (381-389), payee text parsing `_parse_payee_filters` (256-265), filter sequencing (401-418), writer dispatch (421-439), message boxes and log widget. |
| Excel and QIF matching | `MergeTab._m_load` 405-457, `_m_auto_match` 459-474, manual match/unmatch 476-525 | `MatchSession` (`controllers/match_session.py`), `match_excel.run_excel_qif_merge` (126-153, load plus auto-match, no write), `build_session_from_paths` (78-123), `make_session` (310) | Session construction and publication, list refresh. |
| Apply and save | `MergeTab._m_apply_and_save`, `merge_tab.py` 527-561 | `match_excel.apply_excel_splits` (519-553, mutates bank transactions), `build_matched_only_txns` (491-516), `io_service.write_qif` | Overwrite prompt, matched-only toggle, sequencing. |
| QIF writing | `io_service.write_qif` → `qif_writer.write_qif` (395-459) → `legacy_write` (533-631) | All pure except `_open_for_write` (167-192). | None. |

### 1.2 Functions wrappable as steps without modification

- `controllers/qif_loader.py`: `load_transactions_with_stats(path, encoding="utf-8", *, progress, cancellation)` returns `(list[ITransaction], ParseStats)` and converts parse errors into `ParseStats` errors; `parse_qif_unified_protocol`; `load_transactions_protocol`.
- `controllers/io_service.py`: `write_qif(transactions, path, *, encoding, newline)`; `write_csv(transactions, path, profile, *, encoding)` (profiles `quicken-windows` and `quicken-mac` only; delegates to `gui_viewers/csv_profiles.py`, which opens through `out_path.open`).
- `controllers/match_excel.py`: `load_excel_rows`, `group_excel_rows`, `groups_to_excel_transactions`, `run_excel_qif_merge`, `build_matched_only_txns`; `apply_excel_splits` (wrappable but mutating).
- `controllers/match_session.py`: `MatchSession.auto_match` (stateful).
- `legacy/qfx_to_txns.py`: `parse_qfx(path)` returns `list[dict[str, Any]]`.
- `legacy/qif_writer.py`: `write_csv_flat`, `write_csv_exploded`, `write_qif` (all through the module-global `_open_for_write`); `filter_by_payee`, `filter_by_payees`, `filter_by_date_range`.
- `gui_viewers/helpers.py`: `filter_date_range`, `apply_multi_payee_filters` (toolkit-independent; `quicken_helper/gui_viewers/__init__.py` imports no `tkinter` and re-exports both).

Not wrappable without modification: `ConvertTab._load_qif_transactions_with_stats` and `run_conversion` (Tk methods), `convert_tab._txn_to_dict` (module-private; importing it from another module is a Pyright strict `reportPrivateUsage` error), `MergeTab._m_apply_and_save`.

### 1.3 Semantics that constrain equivalence

- The conversion flow operates on `dict[str, Any]` records, not on `ITransaction`: QIF results pass through `_txn_to_dict` (`to_dict()` with `str` keys), QFX results are already dictionaries. The draft's "steps over the in-memory data model (`quicken_helper/data_model/`)" does not describe the existing flow.
- The legacy filters are not equivalent to the helpers the flow uses. `qif_writer.filter_by_payees` (81-100) keeps input order for `combine="any"`; `helpers.apply_multi_payee_filters` (179-189) returns matches grouped by query and de-duplicated by `id()`. `qif_writer.filter_by_date_range` (106-128) parses with `to_date`; `helpers.filter_date_range` parses with `parse_date_maybe` and three fixed formats. The pipeline must call the `helpers` functions.
- `filter_date_range` with both bounds empty and `apply_multi_payee_filters` with no queries each return `list(txns)`, so running a filter step unconditionally produces the same records as the conditional calls in `run_conversion` (401-418).
- Writer dispatch (421-439): `emit == "data_model"` writes QIF through `io_service.write_qif`; otherwise `csv_profile` `quicken-windows` and `quicken-mac` go through `io_service.write_csv`; any other profile value uses `write_csv_exploded` when `explode` is set, else `write_csv_flat`. `explode` is ignored for named profiles and for QIF output.
- Layering precedent: `controllers/io_service.py` already imports `gui_viewers.csv_profiles` (lines 17-20), so a controller importing `gui_viewers.helpers` follows existing practice without pulling in `tkinter`.

## 2. Value Assessment and Candidate Approaches

### 2.1 What a pipeline gives the planned sidecar

- Concrete: a toolkit-independent entry point for conversion (today the sidecar has none), a typed request object that a JSON handler can populate, and one callable to submit through `TaskRunner` (#40).
- Moderate: named steps give the sidecar step-level progress ("step 2 of 4: filter_payees") and a cancellation check between steps through the #40 contract; a step failure carries the step name.
- Speculative: user reordering, skipping, and adding steps "without code changes". Reordering the two filters has no effect (both preserve identity and relative order, so the composition is order-independent in content and order); skipping a filter is already expressed by empty options; adding a step such as category remapping needs code for the step itself. No saved configuration and no configuration UI exist, so a versioned configuration format has no reader other than tests.

### 2.2 Options

| Option | Description | Advantages | Limitations |
|---|---|---|---|
| (a) Minimal typed pipeline | `Pipeline[C]` of named `PipelineStep[C]` over a frozen context; registry; construction-time validation; one default conversion pipeline proven output-identical. | Delivers the sidecar entry point, step-level progress and cancellation, the construction-time validation criterion, and the roadmap item in minimal form. Two new files, no modified production file. | One consumer, so the generic layer is an abstraction over a single use. Duplicates the conversion sequence while `ConvertTab` keeps its own copy (unavoidable: `convert_tab.py` may not be edited). |
| (b) (a) plus mapping configuration with a version field | `pipeline_from_config({"version": 1, "steps": [...]})`. | Prepares for saved configurations. | No consumer; locks a format before the React UI defines its needs; adds a version-migration contract and tests with no caller. |
| (c) Extract only | A controller function `convert(request, ...)` with the same load, filter, and write logic; no pipeline type. | Smallest change; one new file; delivers all value that has a consumer today. | Does not deliver the roadmap item; the construction-time validation criterion has no subject. |

### 2.3 Recommendation

Option (a), planned so that its first phase is option (c): Phase 1 adds the conversion request, the loader, the filter functions, and the writer dispatch as plain functions in `conversion_pipeline.py`; Phase 2 adds `pipeline.py` and expresses the default conversion pipeline over the Phase 1 functions. Reasons:

1. The incremental cost of (a) over (c) is one module under 300 lines and its tests; it is the smallest form that addresses the issue title and the construction-time validation criterion.
2. Step-level progress and cancellation are real sidecar inputs and follow the #40 reporter contract without new mechanisms.
3. Structural validation (exactly one source step first, exactly one sink step last) enforces the draft's "I/O at the boundaries" rule at construction time, which a plain function cannot express for callers that assemble steps.

A narrower scope is acceptable: if the orchestrator applies strict minimal scope, option (c) alone (Phase 1) is the smallest useful deliverable, and the spec records the pipeline abstraction as deferred until a second consumer exists (decision D1).

Rejected alternatives:
- (b): no consumer for a configuration format or its version field; a later issue can add a loader on top of `build_pipeline(step_names, registry)` without changing it.
- A pipeline spanning the merge flow: the flow is interactive (manual match and unmatch between auto-match and save) and `apply_excel_splits` mutates session state; a batch pipeline would need the copy design recorded as #40 follow-up 4.
- A pipeline over `ITransaction` instead of dictionaries: the existing filters and writers take dictionaries, so equivalence would require new adapters and could not be proven against the current flow.

## 3. Design for the Recommendation

### 3.1 Module locations

- `quicken_helper/controllers/pipeline.py` (new, generic; imports only the standard library and `quicken_helper/utilities/progress.py`).
- `quicken_helper/controllers/conversion_pipeline.py` (new; imports `pipeline`, `qif_loader`, `io_service`, `legacy.qfx_to_txns`, `legacy.qif_writer`, `gui_viewers.helpers`).
- No change to `quicken_helper/controllers/__init__.py`, `quicken_helper/gui_viewers/`, or any other production file.

### 3.2 Public API: `pipeline.py`

```python
type StepRole = Literal["source", "transform", "sink"]
type StepFunction[C] = Callable[[C, CancellationToken | None], C]

@dataclass(frozen=True)
class PipelineStep[C]:
    name: str                 # non-empty; ValueError in __post_init__ otherwise
    run: StepFunction[C]
    role: StepRole = "transform"

class PipelineConfigurationError(ValueError): ...      # base; .step_name: str | None
class UnknownStepError(PipelineConfigurationError): ... # name not in registry
class DuplicateStepError(PipelineConfigurationError): ...
class MissingRequiredStepError(PipelineConfigurationError): ...  # no source or no sink, or empty list
class StepOrderError(PipelineConfigurationError): ...   # source not first, sink not last, or more than one of either
class PipelineStepError(Exception): ...                 # .step_name: str; raised from the original exception

def step_registry[C](steps: Iterable[PipelineStep[C]]) -> dict[str, PipelineStep[C]]: ...
    # DuplicateStepError on a repeated name

class Pipeline[C]:
    def __init__(self, name: str, steps: Sequence[PipelineStep[C]]) -> None: ...  # validates
    @property
    def name(self) -> str: ...
    @property
    def step_names(self) -> tuple[str, ...]: ...
    def run(self, context: C, *, progress: ProgressReporter = NULL_PROGRESS,
            cancellation: CancellationToken | None = None) -> C: ...

def build_pipeline[C](name: str, step_names: Sequence[str],
                      registry: Mapping[str, PipelineStep[C]]) -> Pipeline[C]: ...
```

`PipelineStep` is a frozen dataclass with a callable field rather than a `Protocol`: a protocol with a mutable `name` attribute is not satisfied by a frozen dataclass under Pyright strict, and the dataclass needs no implementer classes.

### 3.3 Validation rules (construction time)

Checked in this order; the first failure raises and no pipeline is returned:

1. `build_pipeline` only: each name in `step_names`, in input order, must be a registry key, else `UnknownStepError` naming the first unknown name.
2. No name may repeat, else `DuplicateStepError` naming the first repeated name.
3. The list must contain at least one `source` and one `sink` step, else `MissingRequiredStepError` naming the missing role.
4. Exactly one `source`, at index 0, and exactly one `sink`, at the last index, else `StepOrderError` naming the offending step.

Each message contains the `repr` of the offending name. `Pipeline.__init__` applies rules 2-4 to steps passed directly.

### 3.4 Run semantics, progress, and cancellation (#40 contract)

- `run` calls `progress.start(len(steps), label=<pipeline name>)`, then for each step: `check_cancelled(cancellation)`, `context = step.run(context, cancellation)`, `progress.advance(1)`. It returns the final context.
- `progress.finish()` is called exactly once on every exit path after `start` (success, step exception, reporter exception, cancellation), matching #40 `### Progress reporter contract` and its scope revision on `finish`.
- `OperationCancelledError` propagates unwrapped, so `TaskRunner` maps it to `status="cancelled"` (#40 `### Task runner`). Any other exception from a step is re-raised as `PipelineStepError(step_name)` with the original as `__cause__`; `TaskRunner` then yields `status="failed"` with that error. Exceptions from the reporter itself are not wrapped (they do not belong to a step).
- No step runs after a cancellation check raises. A completed step is not undone; the sink is the last step, so a cancellation never follows a completed write.
- The pipeline-level reporter counts steps. Steps receive the token but not the reporter: forwarding the same reporter into `load_transactions_with_stats` would call `start` a second time and break the one-`start`-one-`finish` contract. Nested per-transaction progress is a follow-up.

### 3.5 Conversion module: `conversion_pipeline.py`

```python
type OutputFormat = Literal["csv", "qif"]
type CsvProfile = Literal["default", "quicken-windows", "quicken-mac"]
type PayeeMatchMode = Literal["contains", "exact", "startswith", "endswith", "glob", "regex"]
type PayeeCombine = Literal["any", "all"]
type TxnDict = dict[str, Any]

@dataclass(frozen=True)
class ConversionRequest:
    input_path: Path
    output_path: Path
    output_format: OutputFormat = "csv"
    csv_profile: CsvProfile = "default"
    explode_splits: bool = False
    date_from: str = ""
    date_to: str = ""
    payee_queries: tuple[str, ...] = ()
    payee_match_mode: PayeeMatchMode = "contains"
    payee_case_sensitive: bool = False
    payee_combine: PayeeCombine = "any"
    encoding: str = "utf-8"
    # __post_init__ raises ValueError for a value outside each Literal set (JSON input is untyped)

@dataclass(frozen=True)
class ConversionContext:
    request: ConversionRequest
    transactions: tuple[TxnDict, ...] = ()
    stats: ParseStats | None = None

type ConversionLoader = Callable[[Path, str, CancellationToken | None], tuple[list[TxnDict], ParseStats]]
type ConversionWriter = Callable[[list[TxnDict], ConversionRequest], None]

def load_conversion_transactions(path: Path, encoding: str,
                                 cancellation: CancellationToken | None) -> tuple[list[TxnDict], ParseStats]: ...
def write_conversion_output(transactions: list[TxnDict], request: ConversionRequest) -> None: ...
def filter_date_range_step(context: ConversionContext, cancellation: CancellationToken | None) -> ConversionContext: ...
def filter_payees_step(context: ConversionContext, cancellation: CancellationToken | None) -> ConversionContext: ...
def conversion_step_registry(*, loader: ConversionLoader = load_conversion_transactions,
                             writer: ConversionWriter = write_conversion_output) -> dict[str, PipelineStep[ConversionContext]]: ...
DEFAULT_CONVERSION_STEP_NAMES: tuple[str, ...] = ("load", "filter_date_range", "filter_payees", "write")
def default_conversion_pipeline(*, loader: ConversionLoader = ..., writer: ConversionWriter = ...) -> Pipeline[ConversionContext]: ...
def run_conversion_pipeline(request: ConversionRequest, *, pipeline: Pipeline[ConversionContext] | None = None,
                            progress: ProgressReporter = NULL_PROGRESS,
                            cancellation: CancellationToken | None = None) -> ConversionContext: ...
```

- `load_conversion_transactions` reproduces the non-session branches of `_load_qif_transactions_with_stats`: `.qfx`/`.ofx` (case-insensitive suffix) → `parse_qfx` and `ParseStats(lines_read=0, transactions_parsed=len(txns), transactions_skipped=0)`; otherwise `load_transactions_with_stats(path, encoding=encoding, cancellation=cancellation)` and a local `_txn_to_dict` equal in behavior to `convert_tab._txn_to_dict`. The dead `parse_qif_unified_protocol` fallback and the `DataSession` cache branch are not reproduced.
- `write_conversion_output` reproduces the five routes of `run_conversion` 421-439 with the same functions and arguments.
- Filter steps call `helpers.filter_date_range` and `helpers.apply_multi_payee_filters` with the request options and return `dataclasses.replace(context, transactions=tuple(result))`. They do not mutate the records.
- The `load` step is a `source`, the `write` step a `sink`, the filters `transform`. I/O occurs only in the loader and writer callables, which are injected; the default callables are the existing boundary functions.
- Out of scope for the controller (UI concerns kept in `ConvertTab`): `validate_conversion_paths`, the overwrite confirmation, payee text parsing, message boxes. The sidecar decides overwrite policy before calling.
- No object with I/O is built at import time; `default_conversion_pipeline()` is a factory.

## 4. Requirements Mapping

### 4.1 Revisions to the draft

| Draft item | Revision | Reason |
|---|---|---|
| Steps over the data model (`quicken_helper/data_model/`) | Steps over a frozen `ConversionContext` holding `dict[str, Any]` records. | The current flow, its filters, and its writers operate on dictionaries (section 1.3). |
| Built-in steps for load, filter, match, convert, write | Built-in steps `load`, `filter_date_range`, `filter_payees`, `write` for conversion only. | Matching and apply-and-save are interactive and mutating (section 2.3). |
| Declarative configuration; versioned format | Not delivered. Selection is by step names through `build_pipeline(name, step_names, registry)`. | No consumer (section 2.1). |
| Unit and property-based tests | Property tests replaced by exhaustive enumeration over small finite domains with `pytest.mark.parametrize` (section 5.4). | `hypothesis` is not in `pyproject.toml` and no dependency may be added; precedent: #38 `## Scope Revisions`. |
| Invalid configurations (unknown step, missing required step) | Four configuration errors (unknown, duplicate, missing source or sink, order) at construction time, plus `PipelineStepError` at run time. | Section 3.3. |
| "Golden comparisons may be needed" | Differential test against `ConvertTab.run_conversion` over in-memory input and output; no golden files. | Section 5.1; golden lane is excluded locally and no fixture corpus exists. |
| Tk wiring | None; `ConvertTab` is unchanged and keeps its own copy of the sequence. | Owner constraints on `quicken_helper/gui_viewers/`. |

### 4.2 Proposed acceptance criteria (for the spec author)

1. `pipeline.py` exposes the API in section 3.2; Pyright strict reports 0 errors.
2. Each validation rule in section 3.3 raises its error type at construction, with the offending name in the message, including the rule order when an input violates several rules.
3. `run` applies steps in order and threads the context; reporter receives `start(n, label=<name>)`, `n` advances, and one `finish` on success, step failure, reporter failure, and cancellation.
4. Cancellation before step `k` raises `OperationCancelledError`, runs no step from `k` on, and is not wrapped.
5. A step exception is raised as `PipelineStepError` with `step_name` and the original exception as `__cause__` (identity).
6. `ConversionRequest` rejects values outside each literal set with `ValueError`.
7. `default_conversion_pipeline().step_names == DEFAULT_CONVERSION_STEP_NAMES`, which is the four names in section 3.5.
8. Differential equivalence: for each of the five writer routes, with no filters and with date and payee filters, and for one `.qfx` input, the bytes written by the default pipeline equal the bytes written by `ConvertTab.run_conversion` for the same input text and options.
9. The `load` step forwards the token to `load_transactions_with_stats`; a token cancelled mid-parse raises `OperationCancelledError` from `run_conversion_pipeline`.
10. Through `TaskRunner` over `InlineExecutor`: a pipeline run yields `succeeded` with the final context, `cancelled` on cancellation, and `failed` with a `PipelineStepError` on a step failure.
11. No change under `quicken_helper/gui_viewers/`, `pyproject.toml`, `poetry.lock`, or `.github/`; no new dependency, coverage exclusion, `# noqa`, `# type: ignore`, or `# pyright: ignore` in production files.
12. Each new production file has at least 85% line and 75% branch coverage; repository totals stay at or above the `CLAUDE.md` thresholds.
13. Each new production and test file has fewer than 500 logical lines; `tests/gui_viewers/headless_tk.py` stays below 500.
14. `tests/test_import_side_effects.py` passes; toolchain passes in one clean pass; CI `CI Required Gate` succeeds on the pull request head.

### 4.3 File changes

| File | Change |
|---|---|
| `quicken_helper/controllers/pipeline.py` | New (estimated 220-300 lines with the repository's docstring rules). |
| `quicken_helper/controllers/conversion_pipeline.py` | New (estimated 280-380 lines). |
| `tests/controllers/test_pipeline.py` | New. |
| `tests/controllers/test_conversion_pipeline.py` | New (request validation, loader branches, writer routes, step functions, `TaskRunner` integration). |
| `tests/gui_viewers/test_convert_tab_pipeline_parity.py` | New (differential test, section 5.1). Placed in `tests/gui_viewers/` so that `from headless_tk import ...` resolves (see Pre-Mortem, Test isolation). |
| `tests/gui_viewers/headless_tk.py` | Additive test-helper edit: `Radiobutton` and `Combobox` in the stub `ttk` names; `VarStub.trace_add`; `WidgetStub` stores `master` from its first positional argument and gains `destroy` and `update_idletasks`; `TextStub.see`. Grep of `quicken_helper/gui_viewers/` shows these members are used only by `convert_tab.py` (lines 144-221, 253-254). |

## 5. Testing Implications

### 5.1 Equivalence without temporary files

Differential test in `tests/gui_viewers/test_convert_tab_pipeline_parity.py`:

- Import `convert_tab` through `import_with_headless_tk` (after the additive helper edit) and construct `ConvertTab(master, mb=MessageBoxRecorder(), session=None)`.
- Input: patch `quicken_helper.controllers.qif_loader.open_for_read` (pattern from `tests/controllers/test_qif_loader_progress.py` 107-120) and `quicken_helper.legacy.qfx_to_txns.open_for_read` (pattern from `tests/legacy/test_qfx_to_txn.py` 21-43) to return in-memory streams of an inline QIF text with several accounts, dates, payees, and splits.
- Output: patch `quicken_helper.legacy.qif_writer._open_for_write` with a function that returns a non-closing `io.StringIO` stored by `str(path)` (covers `write_qif`, `write_csv_flat`, `write_csv_exploded`, and avoids the `path.parent.mkdir` call in the real function); patch `pathlib.Path.open` with an in-memory store for the profile writers in `gui_viewers/csv_profiles.py`, which open through `out_path.open` (pattern: `tests/memory_filesystem.py` `MemFS.open_path`, `tests/gui_viewers/test_csv_profiles.py` `FakePath`). A non-closing buffer subclass, as in `test_csv_profiles.py` `KeptOpenStringIO`, keeps text readable after `with`.
- `ConvertTab` guards: patch `convert_tab._is_existing_file` to report the input as a file, and `Path.exists` to report the output as absent, so no overwrite prompt appears.
- Run `ConvertTab.run_conversion` with each option set, capture the written text, reset the store, run `run_conversion_pipeline` with the equal `ConversionRequest` (`emit` `data_model` maps to `output_format="qif"`; payee text maps to the tuple `ConvertTab._parse_payee_filters` produces), and assert equal text. Use relative paths such as `Path("in") / "bank.qif"`; a `MEM://` scheme is parsed differently by `WindowsPath`.
- Both runs call the same loader and writer functions, so the test proves that the pipeline's sequencing, branch selection, dictionary conversion, filter arguments, and dispatch match the Tk flow.

Fallback if the helper edit is rejected (decision D3): a reference composition test in `tests/controllers/test_conversion_pipeline.py` that calls the same functions in the order of `run_conversion` 398-439. It is weaker, because it restates the flow instead of executing it.

### 5.2 Reusable tests and fixtures

- `tests/memory_filesystem.py` (`MemFS`), `tests/gui_viewers/headless_tk.py`, the `open_for_read` patches in `test_qif_loader_progress.py` and `test_qif_loader_protocol.py`, the `FakePath` pattern in `test_csv_profiles.py`, and the recording reporter and manual executor patterns in `tests/controllers/test_task_runner.py` and `tests/utilities/test_progress.py`.
- No QIF fixture files exist under `tests/` (Glob of `tests/**/*.{qif,qfx,ofx,csv,txt}` returned none); QIF text is inline in each test module.

### 5.3 Unit tests per module

- `test_pipeline.py`: validation matrix, run ordering, progress sequence per exit path, cancellation before each index, `PipelineStepError` identity, reporter exceptions not wrapped, `step_registry` duplicates, `PipelineStep` empty name.
- `test_conversion_pipeline.py`: `ConversionRequest` validation; loader `.qfx`, `.OFX` (case), and `.qif` branches with patched `open_for_read`; parse error returns `ParseStats` errors and an empty tuple; each writer route with patched writer functions recording arguments; filter steps with and without options; token forwarding; `TaskRunner` integration over `InlineExecutor`.

### 5.4 Property-based criterion

`hypothesis` is absent from `pyproject.toml` (`[tool.poetry.group.dev.dependencies]` lists pytest, coverage, pre-commit, pandas-stubs, viztracer, pytest-cov, pytest-xdist) and no dependency may be added. Replace the criterion with deterministic exhaustive enumeration over small finite domains:

- every ordered selection (each subset size, each permutation, built with `itertools.permutations`) of a three-transform test registry between a test source and sink: assert that the result equals the left fold of the selected step functions and that the reporter receives one advance per step;
- every placement of the source and sink in a short list: assert the validation error type for each invalid placement.

This follows the #38 precedent ("parametrized operation-sequence tests that assert the registry invariant after every step").

## 6. Constraints

- Production file count: two new files, none modified (Numeric Derivation Evidence, claim N2). Three or fewer production files: direct route; the batch-budget hooks allow three distinct Python production files per session and worktree. If decision D2 relocates `helpers.py` filters, the count rises and may require the large route.
- Per-file coverage of modified files: no production file is modified, so the per-modified-file gate applies only to the two new files (thresholds 85% line, 75% branch). Current figures of files the design reads but does not edit (lcov `LH/LF`, `BRH/BRF`; JSON `covered_branches/num_branches` agree): `convert_tab.py` 177/236 = 75.0% line, 30/58 = 51.7% branch (below; must not be edited); `app.py` 52/59 = 88.1%, 1/2 = 50.0% branch; `scaling.py` 28/124 = 22.6%, 3/34 = 8.8%; `merge_tab.py` 436/490 = 89.0%, 95/118 = 80.5%; `helpers.py` 172/172, 78/78; `io_service.py` 65/65, 16/16; `csv_profiles.py` 30/30, 4/4; `qif_writer.py` 235/239 = 98.3%, 102/106 = 96.2%. The parity test raises `convert_tab.py` coverage as a side effect; that is not a gate.
- File sizes (Grep line counts): `convert_tab.py` 445, `merge_tab.py` 993 (baseline 993), `qif_file_parser_emitter.py` 697, `helpers.py` 330, `io_service.py` 161, `qif_writer.py` 631. The design edits none of them. Test helpers: `headless_tk.py` 295 (additive edit stays below 500); `test_convert_tab.py` 730 (not edited; adding tests there would approach the 800 hard limit).
- Pyright strict (`pyproject.toml` 95-117, `pythonVersion = "3.12"`): PEP 695 generics and `type` aliases are valid (precedent: `controllers/task_runner.py`). Avoid importing `convert_tab._txn_to_dict` (private usage). `QTransaction.to_dict` returns `dict[str, RecursiveDictStr]`; copy into `dict[str, Any]` explicitly. Calling `write_csv_flat`/`write_csv_exploded` requires `list[dict[str, Any]]`, so the writer receives a list copy of the tuple.
- Ruff (`select` E, F, I, B, UP, S, TID, TCH; `TC001`, `TC003` ignored): use `type` statements (UP040); no mutable defaults (B006); default arguments that are function names are not calls (B008 not triggered). No suppression is needed in production code.
- `tests/test_import_side_effects.py` executes every module body under `quicken_helper`; the new modules may define `log = logging.getLogger(__name__)` but must not configure logging or build I/O objects at import.
- Unique test basenames (rootdir import mode, no `__init__.py` or `conftest.py` under `tests/`): `test_pipeline.py`, `test_conversion_pipeline.py`, and `test_convert_tab_pipeline_parity.py` do not exist today (Glob of `tests/**/*.py`; Grep for `pipeline` under `tests/` returned no file).

## 7. Existing Test Doubles and Callers

- No production file is modified, so no existing caller or test double changes behavior. Grep for `pipeline` under `quicken_helper/` finds only a comment in `merge_tab.py` line 229.
- `tests/gui_viewers/headless_tk.py` is imported by three test modules (`test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py`). The proposed changes add members only; `WidgetStub` storing `master` is the one behavioral addition, and no code in `merge_tab.py` or `probe_tab.py` reads `.master` (Grep). The task that edits the helper must run those three modules in its test selection.
- `tests/gui_viewers/test_convert_tab.py` patches `qif_writer.write_csv_flat`, `write_csv_exploded`, `write_qif` and `io_service` profile writers (lines 356-399); these patches do not affect the new modules' tests, which use their own patches.

## Automation Feasibility

- Every proposed test runs in-process with in-memory streams, recorded reporters, and `InlineExecutor`; no display, thread, sleep, wall-clock read, network, or file is needed. The parity test runs headless on the Windows CI runner and on Linux.
- All acceptance criteria except the CI conclusion are verifiable by the executor through the toolchain launcher; the CI criterion is verified by the orchestrator (`gh`).
- Items the researcher could not verify and the orchestrator confirms: the merge base and that no commit on `main` since #41 touched the cited line ranges (`git log`); the issue #42 body on GitHub (`gh issue view 42`).
- No manual step is required.

## Numeric Derivation Evidence

### N1: Writer routes in `ConvertTab.run_conversion` (used in AC 8)

- Complete Family: every call that writes conversion output inside `ConvertTab.run_conversion`.
- Exhaustive Search Scope: `quicken_helper/gui_viewers/convert_tab.py` lines 359-445 (whole method).
- Inclusion Rules: a call to a function that writes the output file.
- Exclusion Rules: `self.logln`, `self.mb.*`, `log.*` calls.
- Primary Search Strategy or Query Expression: control-flow reading of lines 421-439: the `emit == "data_model"` branch and the `csv_profile` `if`/`elif`/`else` with the nested `explode` `if`/`else`, counting leaves.
- Primary Member Set: {QIF via `write_qif`; `quicken-windows` via `write_csv`; `quicken-mac` via `write_csv`; default exploded via `mod.write_csv_exploded`; default flat via `mod.write_csv_flat`}.
- Primary Count: 5.
- Cross-check Search Strategy or Query Expression: Read of every line in 359-445 containing the token `write_` followed by `(`.
- Cross-check Member Set: {line 423 `write_qif`, line 429 `write_csv(... "quicken-windows")`, line 432 `write_csv(... "quicken-mac")`, line 436 `mod.write_csv_exploded`, line 439 `mod.write_csv_flat`}.
- Cross-check Count: 5.
- Member-set Comparison: equal; each control-flow leaf maps to exactly one call line.

### N2: Production files added or modified (used in section 6 route selection)

- Complete Family: production files (non-test, under `quicken_helper/`) the recommended design adds or edits.
- Exhaustive Search Scope: section 3 API and section 4.3 table of this document.
- Inclusion Rules: files under `quicken_helper/`.
- Exclusion Rules: files under `tests/`, `.dev/`.
- Primary Search Strategy or Query Expression: module list in section 3.1.
- Primary Member Set: {`quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`}.
- Primary Count: 2.
- Cross-check Search Strategy or Query Expression: rows of section 4.3 whose path starts with `quicken_helper/`.
- Cross-check Member Set: {`quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`}.
- Cross-check Count: 2.
- Member-set Comparison: equal.

### N3: Construction-time configuration error types (used in AC 2)

- Complete Family: exception classes raised by pipeline construction.
- Exhaustive Search Scope: section 3.2 class list and section 3.3 rules.
- Inclusion Rules: subclasses of `PipelineConfigurationError`.
- Exclusion Rules: the base class itself; `PipelineStepError` (run time); `ValueError` from `PipelineStep.__post_init__`.
- Primary Search Strategy or Query Expression: classes in section 3.2 declared with base `PipelineConfigurationError`.
- Primary Member Set: {`UnknownStepError`, `DuplicateStepError`, `MissingRequiredStepError`, `StepOrderError`}.
- Primary Count: 4.
- Cross-check Search Strategy or Query Expression: the error named by each numbered rule in section 3.3.
- Cross-check Member Set: {rule 1 `UnknownStepError`, rule 2 `DuplicateStepError`, rule 3 `MissingRequiredStepError`, rule 4 `StepOrderError`}.
- Cross-check Count: 4.
- Member-set Comparison: equal.

### N4: Default conversion step names (used in AC 7)

- Complete Family: steps of the default conversion pipeline.
- Exhaustive Search Scope: `ConvertTab.run_conversion` lines 398-439 (operations after validation) and section 3.5.
- Inclusion Rules: operations that read, transform, or write transaction records.
- Exclusion Rules: path validation, overwrite prompt, option reads, logging, message boxes, stats reporting (`_maybe_report_stats`, which only displays).
- Primary Search Strategy or Query Expression: record-touching calls in 398-439: `_load_qif_transactions_with_stats` (398), `filter_date_range` (405), `apply_multi_payee_filters` (412), writer dispatch (421-439).
- Primary Member Set: {load, filter_date_range, filter_payees, write}.
- Primary Count: 4.
- Cross-check Search Strategy or Query Expression: the tuple `DEFAULT_CONVERSION_STEP_NAMES` in section 3.5.
- Cross-check Member Set: {`load`, `filter_date_range`, `filter_payees`, `write`}.
- Cross-check Count: 4.
- Member-set Comparison: equal.

### N5: Test modules importing `headless_tk` (used in section 7 and the Pre-Mortem)

- Complete Family: test modules that import `tests/gui_viewers/headless_tk.py`.
- Exhaustive Search Scope: all files under `tests/`.
- Inclusion Rules: an import statement naming `headless_tk`.
- Exclusion Rules: `headless_tk.py` itself.
- Primary Search Strategy or Query Expression: Grep `import.*(memory_filesystem|headless_tk)|from tests` over `tests/`, then the line-18-to-24 `from headless_tk import (` blocks.
- Primary Member Set: {`test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py`}.
- Primary Count: 3.
- Cross-check Search Strategy or Query Expression: call sites of `import_with_headless_tk(monkeypatch` in the same Grep output (lines 100, 76, 64).
- Cross-check Member Set: {`test_merge_tab_actions.py`, `test_merge_tab_previews.py`, `test_probe_tab.py`}.
- Cross-check Count: 3.
- Member-set Comparison: equal.

## Pre-Mortem

- Review checklists: a reviewer reports the duplicated conversion sequence (pipeline and `ConvertTab`) as copy-paste, or missing docstrings, loop intent comments, and branch comments under `.claude/rules/self-explanatory-code-commenting.md`. Mitigation: the spec states the duplication is required while `convert_tab.py` may not be edited and records the follow-up to point `ConvertTab` (or the sidecar) at the controller; each task's acceptance names the commenting rule.
- Coverage: the five-route writer dispatch, the `.qfx`/`.ofx` branch, the `finish`-on-every-exit paths, and the `PipelineStepError` wrapping are branch-dense; missing one case drops `conversion_pipeline.py` or `pipeline.py` below 75% branch. Mitigation: the plan lists a test per branch in sections 5.3 and 5.4 and reads per-file figures from the JSON report with dotted `--cov=` module names.
- Mirror parity: not applicable; the change touches no mirrored or bundled harness file and no fact stated in the execution-environment brief.
- File size: the docstring rules can push `conversion_pipeline.py` toward 500 lines. Mitigation: keep the request and context types in `conversion_pipeline.py` and split the loader and writer helpers into a third module only if the file passes 450 lines, which would make three production files and keep the direct route; `headless_tk.py` and `test_convert_tab.py` (730) are not grown beyond the additive helper members.
- Test isolation: (1) a parity test placed under `tests/controllers/` cannot reliably import `headless_tk` because rootdir import mode adds only the test module's own directory to `sys.path`; mitigation: place it in `tests/gui_viewers/`. (2) Patching `pathlib.Path.open` and `qif_writer._open_for_write` must use `monkeypatch` so restoration holds under `pytest -n auto`. (3) The real `_open_for_write` calls `path.parent.mkdir`; patching the function, not `open`, prevents directory creation.
- CI-only behavior: CI runs tests on Windows; a `MEM://` path is parsed as a drive-qualified path by `WindowsPath` and keyed differently from Linux. Mitigation: use relative `Path("in") / "bank.qif"` keys and compare captured text, not paths. The `.gitattributes` LF normalization does not apply because fixtures are inline strings; the Windows profile writer emits `\r\n` through `csv.writer`, which both sides share.
- Evidence: the parity criterion needs evidence that the Tk flow, not a restated sequence, was executed. Mitigation: the plan records the parity test node IDs and their pass in the task check and final QA evidence, and records any switch to the reference-composition fallback (decision D3) as a deviation under `evidence/other/`.

## Decisions for the Orchestrator

- D1 Scope: adopt option (a) as recommended (Phase 1 = controller extraction, Phase 2 = pipeline), or stop after Phase 1 (option (c)) and record the pipeline abstraction as deferred. Option (b) is not recommended under either choice.
- D2 Filter location: import `filter_date_range` and `apply_multi_payee_filters` from `quicken_helper/gui_viewers/helpers.py` as-is (recommended; precedent `io_service` → `csv_profiles`), or relocate them to `quicken_helper/utilities/` with re-exports, which edits `helpers.py` and `gui_viewers/__init__.py` and raises the production file count. Recommend recording the relocation of toolkit-independent modules out of `gui_viewers/` (filters, `csv_profiles.py`) as a follow-up before the Tk removal.
- D3 Equivalence method: differential test against `ConvertTab.run_conversion` with the additive `headless_tk.py` edit (recommended), or the reference-composition fallback without touching the helper.
- D4 Step failure type: wrap non-cancellation step exceptions in `PipelineStepError` (recommended, gives the sidecar the step name), or let them propagate unchanged.
- D5 Request validation: `ConversionRequest.__post_init__` rejects values outside the literal sets (recommended; differs from `ConvertTab` only for values its comboboxes cannot produce), or mirror `ConvertTab` by treating unknown profiles as `default`.
- D6 Spec revisions: carry the section 4.1 table into `spec.md` `## Scope Revisions`, including the replacement of property-based tests and the rejection of the versioned configuration.

## Follow-ups (outside this issue)

- Nested progress: a sub-reporter that maps per-transaction progress of the `load` step into the pipeline-level reporter without a second `start`.
- `DataSession` reuse: an optional loader that consults a `DataSession` cache, matching the `ConvertTab` cache branch (`convert_tab.py` 291-299).
- Point the replacement GUI's conversion request at `run_conversion_pipeline`; retire the Tk copy of the sequence with the Tk interface.
- Configuration loader with a version field once the React UI defines saved pipelines.
- Relocate toolkit-independent modules out of `quicken_helper/gui_viewers/` (decision D2).
