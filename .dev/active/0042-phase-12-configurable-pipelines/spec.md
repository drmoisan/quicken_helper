# phase-12-configurable-pipelines — Spec

- **Issue:** #42
- **Parent (optional):** none
- **Owner:** repository owner
- **Last Updated:** 2026-12-03
- **Status:** Ready for planning
- **Version:** 1.1 (property-based tests restored with the `hypothesis` development dependency)
- **Work Mode:** full-feature
- **Research:** `.dev/active/0042-phase-12-configurable-pipelines/research/2026-12-03T04-10-phase-12-configurable-pipelines-research.md`
- **Depends on:** issue #40 (`quicken_helper/utilities/progress.py`, `quicken_helper/controllers/task_runner.py`), merged in pull request #41.

## Overview

The remediation roadmap `docs/code-remediation-phase-5-12.md` (archived by issue #22 as `docs/archive/code-remediation-phase-5-12.archive.md`) left Phase 12.3, "Configurable pipelines", not started. The QIF-to-CSV and QIF-to-QIF conversion flow exists only inside the Tk method `ConvertTab.run_conversion` (`quicken_helper/gui_viewers/convert_tab.py`). Every operation it calls (loaders, filters, writers) is toolkit-independent, but the sequence, the load-branch selection, the dictionary conversion, and the writer dispatch are embedded in Tk code, so the planned Python sidecar of the replacement GUI has no entry point for conversion.

This change delivers two new production modules:

- `quicken_helper/controllers/conversion_pipeline.py` (Phase 1): the conversion flow extracted into plain, toolkit-independent controller functions, a typed `ConversionRequest`, and a frozen `ConversionContext`.
- `quicken_helper/controllers/pipeline.py` (Phase 2): a minimal typed `Pipeline` of named steps, a step registry, construction-time validation, and step-level progress and cancellation that follow the issue #40 contract. The conversion is expressed as the default pipeline over the Phase 1 functions.

No existing production file is modified. The Tk interface is unchanged: `ConvertTab` keeps its own copy of the conversion sequence and does not call the pipeline. The pipeline has no production caller until the sidecar exists, and the conversion sequence is therefore duplicated between `ConvertTab.run_conversion` and the default pipeline until the Tk interface is retired. A differential test keeps both copies output-identical.

## Scope Revisions

The early draft in `issue.md` is superseded where it differs from the following decisions. The first table carries over the research scope-revision table (research `### 4.1`); the second records the orchestrator scope decisions.

### Revisions carried over from the research

| Draft item | Revision | Reason |
|---|---|---|
| Steps over the data model (`quicken_helper/data_model/`) | Steps over a frozen `ConversionContext` holding `dict[str, Any]` records. | The current flow, its filters, and its writers operate on dictionaries (research `### 1.3`). |
| Built-in steps for load, filter, match, convert, write | Built-in steps `load`, `filter_date_range`, `filter_payees`, `write`, for conversion only. | Matching and apply-and-save are interactive and mutate session state (research `### 2.3`). |
| Declarative configuration; versioned format | Not delivered. Selection is by step names through `build_pipeline(name, step_names, registry)`. | No consumer exists: no saved configuration, file format, UI, or sidecar (research `### 2.1`). |
| Unit and property-based tests for step composition | `hypothesis` is added as a development dependency (owner authorization, 2026-12-02). Property-based tests are delivered for the pure functions of `quicken_helper/controllers/pipeline.py` (step composition and construction validation) and for the pure request validation and pure steps of `quicken_helper/controllers/conversion_pipeline.py`. The deterministic exhaustive-ordering tests (AC-6, AC-7) are kept. | The repository owner authorized installing `hypothesis` after the research was written; this revision supersedes research `### 5.4`, which replaced property tests because `hypothesis` was not installed. Exhaustive enumeration remains the complete check over the small step set; property tests cover generated inputs beyond it. |
| Invalid configurations (unknown step, missing required step) | Construction-time errors `UnknownStepError`, `DuplicateStepError`, `MissingRequiredStepError`, and `StepOrderError`, plus `PipelineStepError` at run time. | Research `### 3.3`. |
| "Golden comparisons may be needed" | Differential test against the real `ConvertTab.run_conversion` over in-memory input and output; no golden files. | The golden lane is excluded locally and no fixture corpus exists (research `### 5.1`). |
| Tk wiring | None; `ConvertTab` is unchanged and keeps its own copy of the sequence. | No file under `quicken_helper/gui_viewers/` may change. |

### Orchestrator scope decisions

| Decision | Revision | Reason |
|---|---|---|
| D1 Scope | Research option (a) in full: Phase 1 extracts the conversion flow into `conversion_pipeline.py`; Phase 2 adds `pipeline.py` and expresses the conversion as the default pipeline. The merge flow is excluded. No declarative or versioned configuration format. | Option (a) is the smallest form that delivers the roadmap item and the construction-time validation criterion; the merge flow is interactive and mutates in place; a configuration format has no consumer. |
| D2 Filter location | The pipeline imports `filter_date_range` and `apply_multi_payee_filters` from `quicken_helper/gui_viewers/helpers.py` unchanged. | `helpers.py` imports no toolkit, and `quicken_helper/controllers/io_service.py` already imports from `quicken_helper/gui_viewers/`. Relocation is a follow-up for the GUI replacement work. |
| D3 Equivalence method | Differential test that runs the real `ConvertTab.run_conversion` headlessly and the default pipeline on the same in-memory input and compares output text; additive members in the test helper `tests/gui_viewers/headless_tk.py`; the test lives under `tests/gui_viewers/`. | Executing the Tk flow proves equivalence; restating the flow in a test does not. |
| D4 Step failure type | A failing step raises `PipelineStepError` carrying the step name, with the original exception chained as `__cause__`; `OperationCancelledError` passes through unwrapped. | Gives the sidecar the failing step name and keeps the #40 `TaskRunner` mapping of cancellation to `status="cancelled"`. |
| D5 Request validation | `ConversionRequest` rejects an option value outside its allowed set at construction with a `ValueError` naming the field. | Request values from JSON are untyped; `ConvertTab` comboboxes cannot produce such values, so behavior differs from Tk only for inputs Tk cannot supply. |
| Progress and cancellation | A pipeline run accepts the optional `progress` and `cancellation` keywords of issue #40, reports one unit per step with `finish` exactly once for every `start`, checks the token before each step, and forwards the token to each step. | Step-level progress and cancellation are sidecar inputs and need no new mechanism. |
| Production footprint | Two new production files; no existing production file is modified. | No file under `quicken_helper/gui_viewers/` changes; `tests/gui_viewers/test_merge_tab.py` and `.github/` are not edited. The only permitted change to `pyproject.toml` and `poetry.lock` is the addition of `hypothesis` to the development group; runtime dependencies are unchanged. The only permitted change to `.gitignore` is the line `/.hypothesis/`. No coverage exclusion, pragma, or suppression. |
| Hypothesis tool cache (AC-34) | The `.hypothesis/` directory that Hypothesis itself creates is treated as a generated tool cache and ignored through a root-anchored `/.hypothesis/` entry in `.gitignore`; AC-34 requires `git status --porcelain` to show no `.hypothesis` path after the full test run, in place of requiring that no `.hypothesis` directory exists. No old Hypothesis release is pinned. | Preflight finding, 2026-12-03: current Hypothesis releases write tool cache files under `.hypothesis/` (for example `.hypothesis/constants/` and `.hypothesis/unicode_data/`) even with `database=None`, so the earlier AC-34 could not be satisfied. The cache is generated output of the same kind as `.pytest_cache/` (`CLAUDE.md` `## Repository Hygiene`); the prohibition on temporary files concerns files that tests create and use, and stays in force. |

## Behavior

### Pipeline construction (`pipeline.py`)

- `PipelineStep[C]` is a frozen dataclass with fields `name: str`, `run: StepFunction[C]`, and `role: StepRole = "transform"`. An empty `name` raises `ValueError` in `__post_init__`.
- `Pipeline(name, steps)` stores the steps as a tuple copied at construction; later mutation of the caller's sequence does not affect the pipeline. An empty pipeline `name` raises `ValueError`, because the name is the progress label and the #40 contract requires a non-empty label.
- Validation rules are checked in the order below. The first failing rule raises and no pipeline is returned. Each error message contains the `repr` of the offending name or of the missing role. Each configuration error derives from `PipelineConfigurationError`, which derives from `ValueError` and has the attribute `step_name: str | None`.

| Order | Rule | Applied by | Error | `step_name` |
|---|---|---|---|---|
| 1 | Each name in `step_names`, in input order, is a key of `registry`. | `build_pipeline` only | `UnknownStepError` | the first unknown name |
| 2 | No step name repeats. | `build_pipeline` and `Pipeline.__init__` | `DuplicateStepError` | the first repeated name |
| 3 | The steps include at least one `source` step and at least one `sink` step; an empty step list fails this rule. | `build_pipeline` and `Pipeline.__init__` | `MissingRequiredStepError` | `None`; the message names the missing role, `"source"` when both are missing |
| 4 | Exactly one `source` step, at index 0, and exactly one `sink` step, at the last index. | `build_pipeline` and `Pipeline.__init__` | `StepOrderError` | the first step in list order that is a `source` at an index other than 0 or a `sink` at an index other than the last |

- `step_registry(steps)` returns a `dict` mapping each step's `name` to the step, in input order; a repeated name raises `DuplicateStepError` naming the first repeated name.
- `build_pipeline(name, step_names, registry)` applies rule 1, resolves each name through `registry`, and constructs `Pipeline(name, resolved_steps)`, which applies rules 2 to 4 over each step's own `name` and `role`.

### Pipeline run, progress, and cancellation

- `Pipeline.run(context, *, progress=NULL_PROGRESS, cancellation=None)` calls `progress.start(len(steps), label=<pipeline name>)`, then for each step in order: `check_cancelled(cancellation)`, `context = step.run(context, cancellation)`, `progress.advance(1)`. It returns the context returned by the last step.
- `progress.finish()` is called exactly once on every exit path after `start` returns: success, a step exception, a reporter exception from `advance`, and cancellation. When `start` raises, `finish` is not called and the exception propagates unchanged. No reporter call is made after `finish`.
- The token is checked before each step, including the first. When the check raises, no further step runs. A completed step is not undone; because the sink is the last step, a cancellation check never follows a completed write.
- The token is forwarded to each step as the second argument of `run`. The reporter is not forwarded to steps: forwarding it to `load_transactions_with_stats` would call `start` a second time and break the one-`start`-one-`finish` contract. Nested per-transaction progress is a follow-up.

### Run-time error wrapping

- `OperationCancelledError` raised by the cancellation check or by a step propagates unwrapped, so `TaskRunner` maps it to `status="cancelled"`.
- Any other exception derived from `Exception` and raised by a step is re-raised as `PipelineStepError` with `step_name` set to the step's name, a message containing the `repr` of that name, and the original exception as `__cause__` (identity preserved). `TaskRunner` maps it to `status="failed"` with the `PipelineStepError` as `error`.
- Exceptions raised by the reporter (`start`, `advance`, `finish`) are not wrapped, because they do not belong to a step. Exceptions not derived from `Exception` are not wrapped.

### Conversion request and context (`conversion_pipeline.py`)

- `ConversionRequest` is a frozen dataclass with the fields listed in `## API / CLI Surface`. `__post_init__` raises `ValueError` when `output_format`, `csv_profile`, `payee_match_mode`, or `payee_combine` holds a value outside its allowed set; the message names the field and the `repr` of the value.
- Allowed sets: `output_format` in {`"csv"`, `"qif"`}; `csv_profile` in {`"default"`, `"quicken-windows"`, `"quicken-mac"`}; `payee_match_mode` in {`"contains"`, `"exact"`, `"startswith"`, `"endswith"`, `"glob"`, `"regex"`}; `payee_combine` in {`"any"`, `"all"`}. These equal the values the `ConvertTab` widgets offer, with the `ConvertTab` emit value `"data_model"` expressed as `output_format="qif"`.
- `date_from` and `date_to` are passed to `filter_date_range` as stored; the request does not trim them. A caller supplies trimmed text, as `ConvertTab` does.
- `encoding` applies to the QIF load only. Writers are called with the same arguments `ConvertTab.run_conversion` passes, which do not include an encoding.
- `ConversionContext` is a frozen dataclass with `request`, `transactions: tuple[TxnDict, ...] = ()`, and `stats: ParseStats | None = None`. `run_conversion_pipeline` starts from `ConversionContext(request=request)`.

### Conversion steps

| Step name | Role | Behavior | I/O |
|---|---|---|---|
| `load` | `source` | Calls the injected loader with `(request.input_path, request.encoding, cancellation)` and returns a context with `transactions` set to a tuple of the loaded records and `stats` set to the returned `ParseStats`. | Through the loader only. |
| `filter_date_range` | `transform` | Calls `helpers.filter_date_range(list(transactions), request.date_from, request.date_to)` and returns a context with the result as a tuple. | None. |
| `filter_payees` | `transform` | Calls `helpers.apply_multi_payee_filters(list(transactions), list(request.payee_queries), mode=request.payee_match_mode, case_sensitive=request.payee_case_sensitive, combine=request.payee_combine)` and returns a context with the result as a tuple. | None. |
| `write` | `sink` | Calls the injected writer with `(list(transactions), request)` and returns the context unchanged. | Through the writer only. |

- The filter steps run unconditionally. `filter_date_range` with both bounds empty and `apply_multi_payee_filters` with no queries each return `list(txns)`, so the records equal those of the conditional calls in `ConvertTab.run_conversion`.
- Purity: the filter steps perform no I/O, do not mutate the input context or its records, and return a new context through `dataclasses.replace`. The `load` and `write` steps perform I/O only through the injected loader and writer callables. No step reads Tk state, logs to a widget, or shows a message.
- Parse warnings do not stop a run: a `ParseStats` with errors is stored in the context and the remaining steps run, as in `ConvertTab.run_conversion`. Presenting the warnings is the caller's responsibility.

### Default loader and writer

- `load_conversion_transactions(path, encoding, cancellation)` reproduces the non-session branches of `ConvertTab._load_qif_transactions_with_stats`:
  - A path whose suffix, compared case-insensitively, is `.qfx` or `.ofx` is parsed with `legacy.qfx_to_txns.parse_qfx(path)`, and the statistics are `ParseStats(lines_read=0, transactions_parsed=len(txns), transactions_skipped=0)`.
  - Any other path is loaded with `qif_loader.load_transactions_with_stats(path, encoding=encoding, cancellation=cancellation)`, and each transaction is converted by a private helper that produces the same dictionary as `convert_tab._txn_to_dict`.
  - The `DataSession` cache branch and the unreachable `parse_qif_unified_protocol` fallback are not reproduced.
- `write_conversion_output(transactions, request)` reproduces the writer dispatch of `ConvertTab.run_conversion`:

| Condition (checked in this order) | Call |
|---|---|
| `output_format == "qif"` | `io_service.write_qif(transactions, request.output_path)` |
| `csv_profile == "quicken-windows"` | `io_service.write_csv(transactions, request.output_path, profile="quicken-windows")` |
| `csv_profile == "quicken-mac"` | `io_service.write_csv(transactions, request.output_path, profile="quicken-mac")` |
| `csv_profile == "default"` and `explode_splits` | `qif_writer.write_csv_exploded(transactions, request.output_path)` |
| `csv_profile == "default"` and not `explode_splits` | `qif_writer.write_csv_flat(transactions, request.output_path)` |

- `explode_splits` is ignored for QIF output and for the named profiles, as in `ConvertTab`.
- Out of scope for the controller (UI concerns kept in `ConvertTab`): `validate_conversion_paths`, the overwrite confirmation, payee text parsing, statistics display, and message boxes. The caller decides the overwrite policy before calling.

### Equivalence guarantee

For the same input text and equal options, the text written by `run_conversion_pipeline` equals the text written by `ConvertTab.run_conversion`, for each writer route, with and without filters, and for QIF and QFX inputs. The guarantee covers the non-session load branches; the `DataSession` cache branch of `ConvertTab` is excluded.

Option mapping used by the differential test:

| `ConvertTab` option | `ConversionRequest` field |
|---|---|
| `emit_var` `"csv"` / `"data_model"` | `output_format` `"csv"` / `"qif"` |
| `csv_profile` | `csv_profile` |
| `explode_var` | `explode_splits` |
| `date_from`, `date_to` (trimmed) | `date_from`, `date_to` |
| `payees_text` through `_parse_payee_filters` | `payee_queries` (tuple of the parsed list) |
| `match_var`, `case_var`, `combine_var` | `payee_match_mode`, `payee_case_sensitive`, `payee_combine` |

Test matrix (`tests/gui_viewers/test_convert_tab_pipeline_parity.py`):

| Case | Input | Route | Filters |
|---|---|---|---|
| P-QIF-NF | QIF text | QIF output, `explode_splits` set | none |
| P-QIF-F | QIF text | QIF output | date and payee |
| P-WIN-NF | QIF text | CSV `quicken-windows`, `explode_splits` set | none |
| P-WIN-F | QIF text | CSV `quicken-windows` | date and payee |
| P-MAC-NF | QIF text | CSV `quicken-mac` | none |
| P-MAC-F | QIF text | CSV `quicken-mac` | date and payee |
| P-EXP-NF | QIF text | CSV `default`, exploded | none |
| P-EXP-F | QIF text | CSV `default`, exploded | date and payee |
| P-FLAT-NF | QIF text | CSV `default`, flat | none |
| P-FLAT-F | QIF text | CSV `default`, flat | date and payee |
| P-QFX | QFX text | CSV `default`, flat | none |

- The QIF text is inline and contains several accounts, dates, payees, and split transactions. The filtered cases use both date bounds and payee queries in which at least one transaction matches more than one query, so that the grouping and de-duplication of `apply_multi_payee_filters` with `combine="any"` are exercised.
- Input is supplied through monkeypatched `quicken_helper.controllers.qif_loader.open_for_read` and `quicken_helper.legacy.qfx_to_txns.open_for_read`. Output is captured through a monkeypatched `quicken_helper.legacy.qif_writer._open_for_write` and an in-memory `pathlib.Path.open` replacement for the profile writers. `convert_tab._is_existing_file` and `Path.exists` are monkeypatched so that no overwrite prompt appears. Paths are relative, such as `Path("in") / "bank.qif"`.

## Inputs / Outputs

- Inputs: a `ConversionRequest`; the optional `progress` and `cancellation` keywords of issue #40; optionally a caller-built `Pipeline[ConversionContext]`, loader, or writer.
- Outputs: the written output file; the final `ConversionContext` (filtered records and parse statistics); reporter calls; `OperationCancelledError` on cancellation; `PipelineStepError` on a step failure; `PipelineConfigurationError` subclasses at construction.
- Config keys and defaults: none added. No configuration file is read or written.
- Versioning or backward-compatibility constraints: none; both modules are new and no existing signature changes.

## API / CLI Surface

`quicken_helper/controllers/pipeline.py` (imports only the standard library and `quicken_helper/utilities/progress.py`):

```python
type StepRole = Literal["source", "transform", "sink"]
type StepFunction[C] = Callable[[C, CancellationToken | None], C]

@dataclass(frozen=True)
class PipelineStep[C]:
    name: str
    run: StepFunction[C]
    role: StepRole = "transform"

class PipelineConfigurationError(ValueError): ...        # attribute step_name: str | None
class UnknownStepError(PipelineConfigurationError): ...
class DuplicateStepError(PipelineConfigurationError): ...
class MissingRequiredStepError(PipelineConfigurationError): ...
class StepOrderError(PipelineConfigurationError): ...
class PipelineStepError(Exception): ...                  # attribute step_name: str

def step_registry[C](steps: Iterable[PipelineStep[C]]) -> dict[str, PipelineStep[C]]: ...

class Pipeline[C]:
    def __init__(self, name: str, steps: Sequence[PipelineStep[C]]) -> None: ...
    @property
    def name(self) -> str: ...
    @property
    def step_names(self) -> tuple[str, ...]: ...
    def run(self, context: C, *, progress: ProgressReporter = NULL_PROGRESS,
            cancellation: CancellationToken | None = None) -> C: ...

def build_pipeline[C](name: str, step_names: Sequence[str],
                      registry: Mapping[str, PipelineStep[C]]) -> Pipeline[C]: ...
```

`quicken_helper/controllers/conversion_pipeline.py`:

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

@dataclass(frozen=True)
class ConversionContext:
    request: ConversionRequest
    transactions: tuple[TxnDict, ...] = ()
    stats: ParseStats | None = None

type ConversionLoader = Callable[[Path, str, CancellationToken | None], tuple[list[TxnDict], ParseStats]]
type ConversionWriter = Callable[[list[TxnDict], ConversionRequest], None]

DEFAULT_CONVERSION_PIPELINE_NAME: str = "conversion"
DEFAULT_CONVERSION_STEP_NAMES: tuple[str, ...] = ("load", "filter_date_range", "filter_payees", "write")

def load_conversion_transactions(path: Path, encoding: str,
                                 cancellation: CancellationToken | None) -> tuple[list[TxnDict], ParseStats]: ...
def write_conversion_output(transactions: list[TxnDict], request: ConversionRequest) -> None: ...
def filter_date_range_step(context: ConversionContext, cancellation: CancellationToken | None) -> ConversionContext: ...
def filter_payees_step(context: ConversionContext, cancellation: CancellationToken | None) -> ConversionContext: ...
def conversion_step_registry(*, loader: ConversionLoader = load_conversion_transactions,
                             writer: ConversionWriter = write_conversion_output) -> dict[str, PipelineStep[ConversionContext]]: ...
def default_conversion_pipeline(*, loader: ConversionLoader = load_conversion_transactions,
                                writer: ConversionWriter = write_conversion_output) -> Pipeline[ConversionContext]: ...
def run_conversion_pipeline(request: ConversionRequest, *, pipeline: Pipeline[ConversionContext] | None = None,
                            progress: ProgressReporter = NULL_PROGRESS,
                            cancellation: CancellationToken | None = None) -> ConversionContext: ...
```

- `default_conversion_pipeline` returns `build_pipeline(DEFAULT_CONVERSION_PIPELINE_NAME, DEFAULT_CONVERSION_STEP_NAMES, conversion_step_registry(loader=loader, writer=writer))`.
- `run_conversion_pipeline` uses `default_conversion_pipeline()` when `pipeline` is `None`, runs it from `ConversionContext(request=request)` with the given `progress` and `cancellation`, and returns the final context.

Example (sidecar-style use; illustrative only):

```python
request = ConversionRequest(input_path=Path("bank.qif"), output_path=Path("bank.csv"),
                            csv_profile="quicken-windows", payee_queries=("Grocer",))
handle = runner.submit(
    lambda progress, token: run_conversion_pipeline(request, progress=progress, cancellation=token),
    progress=my_thread_safe_reporter,
)
```

## Data & State

- Data transformations and invariants: the context and request are frozen; each step returns a new context; filter steps keep record identity and relative order as the `helpers` functions define; the pipeline holds no state between runs and may be run more than once.
- Caching or persistence details: none. The `DataSession` cache is not consulted.
- Migration or backfill requirements: none.

## Constraints & Risks

- Duplication: the conversion sequence exists in both `ConvertTab.run_conversion` and the default pipeline until the Tk interface is retired, because no file under `quicken_helper/gui_viewers/` may change. The differential test detects divergence. Module and class docstrings state this.
- No production caller: the pipeline is used only by tests until the sidecar exists.
- Layering: `conversion_pipeline.py` imports `quicken_helper/gui_viewers/helpers.py`, which has no toolkit import; precedent `io_service.py` importing `gui_viewers.csv_profiles`.
- Determinism: tests use in-memory streams, recording reporters, and `InlineExecutor`; no sleep, thread, wall-clock read, network access, or temporary file (`.claude/rules/general-unit-test.md` `## Determinism Infrastructure`).
- Property tests: each `@given` test uses `hypothesis` settings with `derandomize=True` (fixed generation, so every run reproduces the same examples), `database=None` (no example database on disk), and `deadline=None` (no wall-clock timing). Current Hypothesis releases still write tool cache files under `.hypothesis/` (for example `.hypothesis/constants/` and `.hypothesis/unicode_data/`) with `database=None`. That directory is a generated tool cache of the same kind as `.pytest_cache/`, which `CLAUDE.md` `## Repository Hygiene` lists as ignored generated output, and it is ignored through a root-anchored `/.hypothesis/` entry in `.gitignore`. The prohibition on temporary files concerns files that tests create and use, and it stays in force: no test reads or writes a file through Hypothesis, and no test configuration or environment change relocates Hypothesis storage. Strategy choice is not constrained by the cache. No old Hypothesis release is pinned to avoid the cache.
- Owner authorization for `hypothesis` was relayed to this spec by the coordinator. The orchestrator confirms it before the task that edits `pyproject.toml` and `poetry.lock`, and records the confirmation under `evidence/other/`.
- Test isolation: the parity test lives in `tests/gui_viewers/` so that `from headless_tk import ...` resolves under rootdir import mode; all patches use `monkeypatch`. On Windows a `MEM://` path is parsed as drive-qualified, so tests use relative paths and compare captured text.
- `tests/gui_viewers/headless_tk.py` receives additive members only (research `### 4.3`): `Radiobutton` and `Combobox` in the stub `ttk` names, `VarStub.trace_add`, `WidgetStub` storing `master` and gaining `destroy` and `update_idletasks`, and `TextStub.see`. Its dependent modules `tests/gui_viewers/test_merge_tab_actions.py`, `tests/gui_viewers/test_merge_tab_previews.py`, and `tests/gui_viewers/test_probe_tab.py` are in the test selection of the task that edits it.
- File size: docstring rules can push `conversion_pipeline.py` toward 500 lines. If it passes 450 lines, the loader and writer helpers move to a third new module under `quicken_helper/controllers/`, which keeps the direct route (three or fewer production files) and is recorded as a deviation under `evidence/other/`.
- No edit to `quicken_helper/gui_viewers/`, `tests/gui_viewers/test_merge_tab.py`, or `.github/`. The only permitted change to `pyproject.toml` and `poetry.lock` is the addition of `hypothesis` to the development group; runtime dependencies are unchanged. The only permitted change to `.gitignore` is the single added line `/.hypothesis/`. No coverage exclusion, `# pragma: no cover`, `# noqa`, `# type: ignore`, or `# pyright: ignore`.

## Implementation Strategy

- Production files added: `quicken_helper/controllers/conversion_pipeline.py` (Phase 1: request, context, loader, filter step functions, writer; Phase 2: registry, default pipeline, `run_conversion_pipeline`), `quicken_helper/controllers/pipeline.py` (Phase 2).
- Production files modified: none. `quicken_helper/controllers/__init__.py` is not changed.
- Test files added: `tests/controllers/test_pipeline.py`, `tests/controllers/test_conversion_pipeline.py`, `tests/gui_viewers/test_convert_tab_pipeline_parity.py`, `tests/controllers/test_pipeline_properties.py`, `tests/controllers/test_conversion_pipeline_properties.py`. The property tests are kept in separate modules so that each test module stays below 500 lines.
- Test files modified: `tests/gui_viewers/headless_tk.py` (additive members only).
- Dependency changes: `hypothesis` is added to the development dependency group (`poetry add --group dev hypothesis`), and `poetry.lock` is updated so that `poetry check --lock` passes. The reason is the owner-authorized restoration of property-based tests. Runtime dependencies are unchanged.
- Project files modified: `pyproject.toml` and `poetry.lock` (the `hypothesis` development dependency only); `.gitignore` (the single added line `/.hypothesis/`).
- Logging: each new module may define `log = logging.getLogger(__name__)`; no logging configuration and no I/O object is created at import time.
- Rollout: no caller changes; no feature flag.

## Acceptance Criteria

Evidence paths are relative to `.dev/active/0042-phase-12-configurable-pipelines/`.

### Pipeline construction

- [ ] AC-1: `quicken_helper/controllers/pipeline.py` defines `StepRole`, `StepFunction`, `PipelineStep`, `PipelineConfigurationError`, `UnknownStepError`, `DuplicateStepError`, `MissingRequiredStepError`, `StepOrderError`, `PipelineStepError`, `step_registry`, `Pipeline`, and `build_pipeline` with the signatures in `## API / CLI Surface`; each configuration error is a subclass of `PipelineConfigurationError`, which is a subclass of `ValueError`; the module imports only the standard library and `quicken_helper.utilities.progress`. Verification: `issubclass` tests in `tests/controllers/test_pipeline.py`, Pyright strict with 0 errors, and a Grep of the module's import lines recorded under `evidence/qa-gates/`.
- [ ] AC-2: `PipelineStep` with an empty name and `Pipeline` with an empty name each raise `ValueError`; `Pipeline` copies its steps at construction, so mutating the caller's list afterwards leaves `step_names` unchanged. Verification: tests in `tests/controllers/test_pipeline.py`.
- [ ] AC-3: Each validation rule in `### Pipeline construction` raises its error type at construction with the `step_name` attribute and message content stated in the rule table: an unknown name in `build_pipeline`, a repeated name, an empty list, a list without a source, a list without a sink, a second source, a second sink, a source not at index 0, and a sink not at the last index. Verification: parametrized tests in `tests/controllers/test_pipeline.py`, one case per listed input, asserting type, `step_name`, and the `repr` in the message.
- [ ] AC-4: Rule order holds when an input violates several rules: an input with an unknown name and a repeated name raises `UnknownStepError`; an input with a repeated name and no sink raises `DuplicateStepError`; an input with no sink and a misplaced source raises `MissingRequiredStepError`. Verification: tests in `tests/controllers/test_pipeline.py`.
- [ ] AC-5: `step_registry` maps each name to its step in input order and raises `DuplicateStepError` naming the first repeated name. Verification: tests in `tests/controllers/test_pipeline.py`.
- [ ] AC-6: Exhaustive placement: for every placement of a source step and a sink step among transform steps `t1` and `t2` (each permutation, built with `itertools.permutations`, of a list holding the source, the sink, `t1`, and `t2`), construction succeeds exactly when the source is at index 0 and the sink is at the last index, and otherwise raises `StepOrderError` naming the step defined in rule 4. Verification: parametrized test in `tests/controllers/test_pipeline.py` that generates the cases with `itertools.permutations`.

### Pipeline run

- [ ] AC-7: Exhaustive ordering: for every ordered selection (each subset size from empty to full, each permutation) of transform steps `t1`, `t2`, and `t3` from a test registry, placed between a test source and a test sink, `run` returns the left fold of the selected step functions over the initial context in the selected order, and a recording reporter receives `start(<step count>, label=<pipeline name>)`, one `advance(1)` per step, and one `finish()`. Verification: parametrized test in `tests/controllers/test_pipeline.py` that generates the selections with `itertools.permutations`; this exhaustive test is kept alongside the property-based tests of AC-33.
- [ ] AC-8: Cancellation: for each step index `k`, a token cancelled by the reporter's `advance` after step `k - 1` (or before the run for `k` equal to 0) raises `OperationCancelledError` from `run`, unwrapped; no step at index `k` or later runs; the reporter records exactly `k` `advance` calls and one `finish()`. A step that raises `OperationCancelledError` itself also propagates it unwrapped. Verification: parametrized tests in `tests/controllers/test_pipeline.py`.
- [ ] AC-9: Step failure: a step that raises `RuntimeError` makes `run` raise `PipelineStepError` whose `step_name` equals the step name, whose message contains the `repr` of that name, and whose `__cause__` is the same object as the raised error; no later step runs; the reporter records one `finish()`. Verification: tests in `tests/controllers/test_pipeline.py` with an `is` assertion.
- [ ] AC-10: Reporter exceptions: an `advance` that raises `RuntimeError` makes `run` raise that same object, not wrapped, with one `finish()`; a `start` that raises propagates unchanged, no step runs, and `finish` is not called. Verification: tests in `tests/controllers/test_pipeline.py`.
- [ ] AC-11: The token passed to `run` is the same object each step receives as its second argument, and `None` is passed when no token is supplied; a pipeline run twice from the same initial context returns equal results. Verification: tests in `tests/controllers/test_pipeline.py`.

### Conversion module

- [ ] AC-12: `ConversionRequest` accepts each allowed value of `output_format`, `csv_profile`, `payee_match_mode`, and `payee_combine`, and raises `ValueError` naming the field and the `repr` of the value for a value outside each set; the defaults equal those in `## API / CLI Surface`. Verification: parametrized tests in `tests/controllers/test_conversion_pipeline.py` over each allowed value and one invalid value per field.
- [ ] AC-13: `load_conversion_transactions` parses `.qfx` and `.OFX` (mixed case) paths with `parse_qfx` and returns the `ParseStats` stated in `### Default loader and writer`; it loads any other suffix through `load_transactions_with_stats` with the given encoding and the same token object, and returns records equal to those `convert_tab._txn_to_dict` produces for the same transactions; a parse error yields an empty list and a `ParseStats` containing the error. Verification: tests in `tests/controllers/test_conversion_pipeline.py` with monkeypatched `open_for_read` seams and in-memory text.
- [ ] AC-14: `write_conversion_output` calls the function and arguments listed for each condition in the writer dispatch table, including `explode_splits` set with QIF output and with each named profile. Verification: parametrized tests in `tests/controllers/test_conversion_pipeline.py` with monkeypatched writer functions recording each call.
- [ ] AC-15: `filter_date_range_step` and `filter_payees_step` return a new context whose records equal the result of the corresponding `helpers` function called with the request options, both with options present and with empty options (records equal to the input); the input context and its records are unchanged after the call. Verification: tests in `tests/controllers/test_conversion_pipeline.py` comparing against a deep copy taken before the call.
- [ ] AC-16: `default_conversion_pipeline().step_names == DEFAULT_CONVERSION_STEP_NAMES`, `DEFAULT_CONVERSION_STEP_NAMES == ("load", "filter_date_range", "filter_payees", "write")`, the pipeline name is `DEFAULT_CONVERSION_PIPELINE_NAME`, and the roles are `source` for `load`, `transform` for each filter, and `sink` for `write`; `build_pipeline` over `conversion_step_registry()` with the filter names in reverse order produces the same records for the same input. Verification: tests in `tests/controllers/test_conversion_pipeline.py`.
- [ ] AC-17: `run_conversion_pipeline` with injected loader and writer returns a context holding the filtered records and the loaded `ParseStats`, passes the filtered records and the request to the writer, continues to the write when `ParseStats` contains errors, and uses a supplied `pipeline` argument in place of the default. Verification: tests in `tests/controllers/test_conversion_pipeline.py`.
- [ ] AC-18: Cancellation in the load step: with the default loader and a monkeypatched `qif_loader.open_for_read` whose in-memory stream cancels the token when it is read, `run_conversion_pipeline` on a QIF input raises `OperationCancelledError` (unwrapped) from the parser's cancellation check, and the injected writer is not called. Verification: test in `tests/controllers/test_conversion_pipeline.py`.
- [ ] AC-19: Through `TaskRunner` over `InlineExecutor`, a conversion run submitted as `lambda progress, token: run_conversion_pipeline(request, progress=progress, cancellation=token)` yields `status="succeeded"` with the final context as `value`; with a token cancelled before the run, `status="cancelled"`; with a writer that raises, `status="failed"` and an `error` that is a `PipelineStepError` with `step_name == "write"`. Verification: tests in `tests/controllers/test_conversion_pipeline.py`.

### Equivalence

- [ ] AC-20: For each case in the test matrix of `### Equivalence guarantee`, the text written by `run_conversion_pipeline` equals the text written by the real `ConvertTab.run_conversion` executed headlessly on the same in-memory input with the mapped options, and the written text is non-empty. Verification: parametrized test in `tests/gui_viewers/test_convert_tab_pipeline_parity.py` with one parameter ID per matrix case; the node IDs and their pass recorded under `evidence/qa-gates/`. A switch to the reference-composition fallback does not satisfy this criterion.
- [ ] AC-21: The additions to `tests/gui_viewers/headless_tk.py` are additive members only, and `tests/gui_viewers/test_merge_tab_actions.py`, `tests/gui_viewers/test_merge_tab_previews.py`, and `tests/gui_viewers/test_probe_tab.py` pass unchanged after the edit. Verification: the diff of `headless_tk.py` and the task-check test run recorded under `evidence/qa-gates/`.

### Documentation in code

- [ ] AC-22: The module docstrings of `pipeline.py` and `conversion_pipeline.py` state that steps other than the source and sink perform no I/O, that I/O occurs only in the injected loader and writer, that the pipeline has no production caller until the sidecar exists, and that `ConvertTab.run_conversion` keeps a duplicate of the conversion sequence until the Tk interface is retired; the `Pipeline.run` docstring states the progress, cancellation, and error-wrapping semantics in `## Behavior`. Every class and function has a docstring, and loops and branches have intent comments, as `.claude/rules/self-explanatory-code-commenting.md` requires. Verification: review of the diff in the feature review.

### Determinism and repository constraints

- [ ] AC-23: New and modified test files contain no `time.sleep`, no `threading.Thread`, no wall-clock read, no `submit` on a thread-pool runner, and no temporary file or directory (`tmp_path`, `tmpdir`, `tempfile`), and every file read or write in them goes through a monkeypatched seam. Verification: Grep of the added and modified test files, recorded under `evidence/qa-gates/`.
- [ ] AC-24: Neither new module performs I/O, configures logging, or builds an executor, thread, token, or pipeline at import time, and `tests/test_import_side_effects.py` passes. Verification: final pytest gate under `evidence/qa-gates/` and review of the module bodies.
- [ ] AC-25: The branch diff against the pull request base adds `quicken_helper/controllers/pipeline.py` and `quicken_helper/controllers/conversion_pipeline.py`, modifies no existing file under `quicken_helper/`, and contains no change under `quicken_helper/gui_viewers/` or `.github/` or to `tests/gui_viewers/test_merge_tab.py`; the only change to `pyproject.toml` and `poetry.lock` is the addition of `hypothesis` to the development group, so runtime dependencies are unchanged (AC-32); the only change to `.gitignore` is the single added line `/.hypothesis/` (AC-34); it adds no coverage exclusion, `# pragma: no cover`, `# noqa`, `# type: ignore`, or `# pyright: ignore`. A third new controller module added under the file-size contingency in `## Constraints & Risks` is permitted only with its deviation record under `evidence/other/`. Verification: `git diff --name-status` and a Grep of the diff, recorded under `evidence/qa-gates/`.

### Quality gates

- [ ] AC-26: Each new production file (`quicken_helper/controllers/pipeline.py`, `quicken_helper/controllers/conversion_pipeline.py`, and any contingency module under AC-25) has line coverage of at least 85% and branch coverage of at least 75%. Verification: per-file figures from `artifacts/python/coverage.json` of the final coverage run, recorded under `evidence/qa-gates/`.
- [ ] AC-27: Repository totals in the final coverage run are at least 85% line and 75% branch, as stated in `CLAUDE.md` `## Coverage Thresholds`, and are not lower than the Phase 0 baseline. Verification: totals recorded under `evidence/qa-gates/`, compared with the Phase 0 baseline under `evidence/baseline/`.
- [ ] AC-28: `poetry run black --check .`, `poetry run ruff check --no-fix`, and `poetry run pyright` (strict, 0 errors) each pass in one clean toolchain pass, followed by the full test suite through `sh .claude/skills/test-execution-policy/scripts/run-test-suite.sh pytest` with exit code 0. Verification: final QA gate records under `evidence/qa-gates/`.
- [ ] AC-29: Each new production and test file has fewer than 500 logical lines, and `tests/gui_viewers/headless_tk.py` has fewer than 500 logical lines after the edit. Verification: measured line counts recorded under `evidence/qa-gates/`.
- [ ] AC-30: The pull request body states that the Tk interface is unchanged and does not call the pipeline, that the pipeline has no production caller until the sidecar exists, that the conversion sequence is duplicated in `ConvertTab.run_conversion` until the Tk interface is retired, that `hypothesis` is added as a development dependency with no runtime dependency change, and lists the excluded items from `## Scope Revisions` (merge flow, configuration format). Verification: the pull request body text recorded under `evidence/other/`.
- [ ] AC-31: Workflow `CI` concludes `success` on the pull request head commit, including `CI Required Gate`. This criterion is CI-dependent: the item orchestrator verifies it at the CI green gate and checks it off then. Verification: CI run identifier, head SHA, and conclusion recorded under `evidence/qa-gates/`.

### Property-based tests and the development dependency

- [ ] AC-32: `hypothesis` is declared in the development dependency group of `pyproject.toml`, and `poetry.lock` is regenerated so that `poetry check --lock` passes. No other dependency constraint in `pyproject.toml` changes, no runtime dependency is added, and no package already in `poetry.lock` changes its locked version; the only new lock entries are `hypothesis` and its transitive dependencies. Verification: the diff of `pyproject.toml` and `poetry.lock` against the pull request base and the `poetry check --lock` output, recorded under `evidence/qa-gates/`, plus the owner-authorization confirmation recorded under `evidence/other/`.
- [ ] AC-33: Property tests state their properties explicitly in each test docstring and assert them over generated inputs, covering each of these properties:
  - Composition (`pipeline.py`): a pipeline built from any valid ordering of registered pure transform steps between one source and one sink runs each step exactly once in list order (the recorded call log equals `step_names`), returns the left fold of the step functions, and records one `advance(1)` per step and one `finish()`.
  - Construction validation (`pipeline.py`): any step list that violates a construction rule raises the error of the first violated rule in the rule table of `### Pipeline construction`, and no step function is called; any list of steps with unique names passed to `step_registry` maps each name to its step, and a list containing a repeated name raises `DuplicateStepError`.
  - Request validation (`conversion_pipeline.py`): `ConversionRequest` construction succeeds exactly when each of `output_format`, `csv_profile`, `payee_match_mode`, and `payee_combine` holds a documented value, and otherwise raises `ValueError` naming a field that holds an undocumented value.
  - Pure steps (`conversion_pipeline.py`): for generated records and options, `filter_date_range_step` and `filter_payees_step` return records equal to the corresponding `helpers` function result, each returned record is an input record by identity, the input context and its records are unchanged, empty options return records equal to the input, and applying the filter steps in either order yields equal records.
  Verification: tests in `tests/controllers/test_pipeline_properties.py` and `tests/controllers/test_conversion_pipeline_properties.py`; review of the test docstrings in the feature review; the passing test node IDs recorded under `evidence/qa-gates/`.
- [ ] AC-34: Every `@given` test applies `hypothesis` settings with `derandomize=True`, `database=None`, and `deadline=None`; no test reads or writes a file through Hypothesis (no example database, no explicit storage configuration, and no environment change that relocates Hypothesis storage); the tool cache directory `.hypothesis/` that the library itself may create is ignored through a root-anchored `/.hypothesis/` entry in `.gitignore`, and `git status --porcelain` shows no `.hypothesis` path after the full test run. Verification: a search of the property-test modules showing the settings on each `@given` test and the absence of storage configuration, the `.gitignore` entry, and the `git status --porcelain` output after the final test run, recorded under `evidence/qa-gates/`.

## Test Conditions Mapping

| Seeded test condition (from `issue.md`) | Criteria |
|---|---|
| Unit coverage of each built-in step | AC-13 to AC-17, AC-26, AC-33 |
| Equivalence of the default pipeline and the current conversion flow | AC-20, AC-21 |
| Configuration validation errors | AC-3 to AC-6, AC-12, AC-33 |
| Property-based tests for step composition (draft criterion) | AC-32, AC-33, AC-34 |

## Definition of Done

The feature is done when every criterion in `## Acceptance Criteria` is checked off with its evidence recorded, and the checkbox items in `user-story.md` are checked off.

## Follow-ups (for the orchestrator)

These items are outside this issue. The orchestrator may record each as a potential item under `.dev/potential/`.

- Sidecar wiring: point the replacement GUI's conversion request at `run_conversion_pipeline` through `TaskRunner`, and retire the Tk copy of the conversion sequence with the Tk interface.
- Nested progress: a sub-reporter that maps per-transaction progress of the `load` step into the pipeline-level reporter without a second `start`.
- `DataSession` reuse: an optional loader that consults a `DataSession` cache, matching the `ConvertTab` cache branch.
- Configuration loader with a version field on top of `build_pipeline`, once the React UI defines saved pipelines.
- Relocate toolkit-independent modules out of `quicken_helper/gui_viewers/` (`helpers.py` filters, `csv_profiles.py`) before the Tk removal (decision D2).
- Write-and-replace output so that a cancellation or failure during the `write` step leaves no partial file (shared with the #40 export-hooks follow-up).
- Merge-flow pipeline, which requires the copy design recorded as #40 follow-up for `apply_excel_splits`.
