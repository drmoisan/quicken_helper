"""Default conversion pipeline: load, filter by date, filter by payee, write.

This module expresses the conversion sequence as a ``Pipeline[ConversionContext]`` built from ``quicken_helper.controllers.pipeline``.
A ``ConversionRequest`` carries the options; a ``ConversionContext`` carries the
request, the records, and the parse statistics from step to step.

Responsibilities and boundaries:

- The steps other than the source (``load``) and the sink (``write``) perform
  no I/O; the filter steps are pure and return a new context.
- I/O occurs only in the injected loader and writer. The defaults are
  ``load_conversion_transactions`` and ``write_conversion_output``, which read
  and write through the existing loader and writer modules.
- The sidecar ``convert.run`` method is the production caller.
- The date and payee filters live in
  ``quicken_helper.controllers.transaction_filters``.

Collaborating modules are imported as modules and their functions are looked
up at call time, so a test replaces a function on its source module.

Loading the module builds no pipeline, token, executor, or thread.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from quicken_helper.controllers import io_service, qif_loader, transaction_filters
from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.controllers.pipeline import (
    Pipeline,
    PipelineStep,
    build_pipeline,
)
from quicken_helper.data_model.interfaces import ITransaction
from quicken_helper.legacy import qfx_to_txns, qif_writer
from quicken_helper.utilities.progress import (
    NULL_PROGRESS,
    CancellationToken,
    ProgressReporter,
)

type OutputFormat = Literal["csv", "qif"]
type CsvProfile = Literal["default", "quicken-windows", "quicken-mac"]
type PayeeMatchMode = Literal[
    "contains", "exact", "startswith", "endswith", "glob", "regex"
]
type PayeeCombine = Literal["any", "all"]
# Records are the heterogeneous dictionaries the existing loaders, filters, and
# writers exchange; their values have no common static type, hence ``Any``.
type TxnDict = dict[str, Any]

OUTPUT_FORMATS: frozenset[str] = frozenset({"csv", "qif"})
CSV_PROFILES: frozenset[str] = frozenset({"default", "quicken-windows", "quicken-mac"})
PAYEE_MATCH_MODES: frozenset[str] = frozenset(
    {"contains", "exact", "startswith", "endswith", "glob", "regex"}
)
PAYEE_COMBINE_MODES: frozenset[str] = frozenset({"any", "all"})

DEFAULT_CONVERSION_PIPELINE_NAME: str = "conversion"
DEFAULT_CONVERSION_STEP_NAMES: tuple[str, ...] = (
    "load",
    "filter_date_range",
    "filter_payees",
    "write",
)

_QFX_SUFFIXES = (".qfx", ".ofx")


@dataclass(frozen=True)
class ConversionRequest:
    """Options of one conversion run, validated at construction.

    The fields mirror the options of ``ConvertTab``; its emit value
    ``"data_model"`` is expressed as ``output_format="qif"``. The request is
    immutable, does not trim text, and performs no I/O.

    Attributes:
        input_path: The QIF, QFX, or OFX file to read.
        output_path: The file to write; the caller decides the overwrite policy.
        output_format: ``"csv"`` or ``"qif"``.
        csv_profile: ``"default"``, ``"quicken-windows"``, or ``"quicken-mac"``;
            used only for CSV output.
        explode_splits: One row per split for the ``"default"`` CSV profile;
            ignored for QIF output and the named profiles.
        date_from: Lower date bound text, passed to the filter as stored.
        date_to: Upper date bound text, passed to the filter as stored.
        payee_queries: Payee queries; an empty tuple keeps every record.
        payee_match_mode: How a query matches a payee.
        payee_case_sensitive: Whether payee matching is case-sensitive.
        payee_combine: ``"any"`` or ``"all"`` queries must match.
        encoding: Text encoding of a QIF input; not used by the writers.

    Raises:
        ValueError: When ``output_format``, ``csv_profile``,
            ``payee_match_mode``, or ``payee_combine`` holds a value outside its
            allowed set; the first such field in declaration order is named.
    """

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

    def __post_init__(self) -> None:
        """Reject an option value outside its allowed set.

        Returns:
            None.

        Raises:
            ValueError: Naming the first invalid field in declaration order and
                the ``repr`` of its value.
        """
        checks: tuple[tuple[str, str, frozenset[str]], ...] = (
            ("output_format", self.output_format, OUTPUT_FORMATS),
            ("csv_profile", self.csv_profile, CSV_PROFILES),
            ("payee_match_mode", self.payee_match_mode, PAYEE_MATCH_MODES),
            ("payee_combine", self.payee_combine, PAYEE_COMBINE_MODES),
        )
        # Check the fields in declaration order so the first invalid one is named;
        # values may arrive untyped (for example from JSON), so check at run time.
        for field_name, value, allowed in checks:
            if value not in allowed:
                raise ValueError(
                    f"{field_name} must be one of {sorted(allowed)}, got {value!r}"
                )


@dataclass(frozen=True)
class ConversionContext:
    """Immutable state passed between the conversion steps.

    Each step returns a new context (or the same one for the sink); the run
    starts from ``ConversionContext(request=request)``.

    Attributes:
        request: The options of the run.
        transactions: The current records; empty before ``load``.
        stats: The parse statistics from ``load``; ``None`` before it runs.
    """

    request: ConversionRequest
    transactions: tuple[TxnDict, ...] = ()
    stats: ParseStats | None = None


type ConversionLoader = Callable[
    [Path, str, CancellationToken | None], tuple[list[TxnDict], ParseStats]
]
type ConversionWriter = Callable[[list[TxnDict], ConversionRequest], None]


def _transaction_record(transaction: ITransaction) -> TxnDict:
    """Return the string-keyed dictionary copy of a loaded transaction.

    This equals the ``to_dict`` branch of ``convert_tab._txn_to_dict``, the only
    branch that ``load_transactions_with_stats`` results reach.

    Args:
        transaction: A transaction returned by the QIF loader.

    Returns:
        A new dictionary with ``str`` keys and the values of ``to_dict()``.
    """
    # Copy every item with its key converted to text, as ConvertTab does.
    return {str(key): value for key, value in transaction.to_dict().items()}


def load_conversion_transactions(
    path: Path, encoding: str, cancellation: CancellationToken | None
) -> tuple[list[TxnDict], ParseStats]:
    """Load the records and parse statistics of a QIF, QFX, or OFX file.

    Reproduces the non-session branches of
    ``ConvertTab._load_qif_transactions_with_stats``.

    Args:
        path: The input file; its suffix selects the parser.
        encoding: Text encoding of a QIF input; QFX input is read as UTF-8.
        cancellation: Token forwarded to the QIF loader's cancellation checks.

    Returns:
        The records and the parse statistics. A QIF parse error yields an empty
        list and statistics holding the error, as the QIF loader reports it.

    Raises:
        OperationCancelledError: When the token is cancelled during a QIF load.

    Side effects:
        Reads the input file through the loader modules.
    """
    # A QFX or OFX suffix (any case) selects the OFX parser, which reports no
    # line or skip counts; every other suffix is QIF, as in ConvertTab.
    if path.suffix.lower() in _QFX_SUFFIXES:
        records = qfx_to_txns.parse_qfx(path)
        stats = ParseStats(
            lines_read=0, transactions_parsed=len(records), transactions_skipped=0
        )
        return records, stats
    transactions, stats = qif_loader.load_transactions_with_stats(
        path, encoding=encoding, cancellation=cancellation
    )
    # Convert each loaded transaction to its dictionary record, keeping order.
    return [_transaction_record(item) for item in transactions], stats


def write_conversion_output(
    transactions: list[TxnDict], request: ConversionRequest
) -> None:
    """Write the records with the writer that ``ConvertTab.run_conversion`` selects.

    Args:
        transactions: The records to write, passed to the writer as given.
        request: Supplies ``output_path``, ``output_format``, ``csv_profile``,
            and ``explode_splits``.

    Returns:
        None.

    Side effects:
        Writes ``request.output_path`` through the selected writer.
    """
    # Dispatch in the ConvertTab order: QIF output first (the CSV options are
    # then ignored), then the named CSV profiles (which ignore explode_splits),
    # then the default CSV profile, exploded or flat.
    if request.output_format == "qif":
        io_service.write_qif(transactions, request.output_path)
    elif request.csv_profile == "quicken-windows":
        io_service.write_csv(
            transactions, request.output_path, profile="quicken-windows"
        )
    elif request.csv_profile == "quicken-mac":
        io_service.write_csv(transactions, request.output_path, profile="quicken-mac")
    elif request.explode_splits:
        qif_writer.write_csv_exploded(transactions, request.output_path)
    else:
        qif_writer.write_csv_flat(transactions, request.output_path)


def filter_date_range_step(
    context: ConversionContext, cancellation: CancellationToken | None
) -> ConversionContext:
    """Keep the records within the request's date bounds.

    Calls ``transaction_filters.filter_date_range`` with the bounds as stored; empty bounds
    keep every record. Pure: the input context and records are not changed.

    Args:
        context: The current context.
        cancellation: Unused; the pipeline checks the token between steps.

    Returns:
        A new context whose ``transactions`` is the filtered tuple.
    """
    request = context.request
    result = transaction_filters.filter_date_range(
        list(context.transactions), request.date_from, request.date_to
    )
    return dataclasses.replace(context, transactions=tuple(result))


def filter_payees_step(
    context: ConversionContext, cancellation: CancellationToken | None
) -> ConversionContext:
    """Keep the records whose payee matches the request's payee queries.

    Calls ``transaction_filters.apply_multi_payee_filters`` with the request's match mode,
    case setting, and combine mode; no queries keep every record. Pure: the
    input context and records are not changed.

    Args:
        context: The current context.
        cancellation: Unused; the pipeline checks the token between steps.

    Returns:
        A new context whose ``transactions`` is the filtered tuple.
    """
    request = context.request
    result = transaction_filters.apply_multi_payee_filters(
        list(context.transactions),
        list(request.payee_queries),
        mode=request.payee_match_mode,
        case_sensitive=request.payee_case_sensitive,
        combine=request.payee_combine,
    )
    return dataclasses.replace(context, transactions=tuple(result))


def conversion_step_registry(
    *,
    loader: ConversionLoader = load_conversion_transactions,
    writer: ConversionWriter = write_conversion_output,
) -> dict[str, PipelineStep[ConversionContext]]:
    """Return the four conversion steps keyed by name.

    Args:
        loader: Called by the ``load`` step as
            ``loader(request.input_path, request.encoding, cancellation)``.
        writer: Called by the ``write`` step as
            ``writer(list(transactions), request)``.

    Returns:
        A new registry holding ``load`` (source), ``filter_date_range`` and
        ``filter_payees`` (transforms), and ``write`` (sink).
    """

    def load(
        context: ConversionContext, cancellation: CancellationToken | None
    ) -> ConversionContext:
        """Load the request's input through ``loader`` and store records and stats.

        Args:
            context: The pipeline context; its ``request`` names the input path
                and encoding.
            cancellation: Token passed to ``loader``; ``None`` disables
                cancellation.

        Returns:
            ConversionContext: A copy of ``context`` holding the loaded records
            as ``transactions`` and the parse statistics as ``stats``.
        """
        request = context.request
        records, stats = loader(request.input_path, request.encoding, cancellation)
        return dataclasses.replace(context, transactions=tuple(records), stats=stats)

    def write(
        context: ConversionContext, cancellation: CancellationToken | None
    ) -> ConversionContext:
        """Write the current records through ``writer`` and return the context.

        Args:
            context: The pipeline context whose ``transactions`` are written
                according to its ``request``.
            cancellation: Unused; the write is not interruptible.

        Returns:
            ConversionContext: The same ``context``, unchanged.
        """
        writer(list(context.transactions), context.request)
        return context

    return {
        "load": PipelineStep("load", load, "source"),
        "filter_date_range": PipelineStep("filter_date_range", filter_date_range_step),
        "filter_payees": PipelineStep("filter_payees", filter_payees_step),
        "write": PipelineStep("write", write, "sink"),
    }


def default_conversion_pipeline(
    *,
    loader: ConversionLoader = load_conversion_transactions,
    writer: ConversionWriter = write_conversion_output,
) -> Pipeline[ConversionContext]:
    """Build the default conversion pipeline over the given loader and writer.

    Args:
        loader: The loader of the ``load`` step.
        writer: The writer of the ``write`` step.

    Returns:
        ``build_pipeline(DEFAULT_CONVERSION_PIPELINE_NAME,
        DEFAULT_CONVERSION_STEP_NAMES, conversion_step_registry(...))``.
    """
    registry = conversion_step_registry(loader=loader, writer=writer)
    return build_pipeline(
        DEFAULT_CONVERSION_PIPELINE_NAME, DEFAULT_CONVERSION_STEP_NAMES, registry
    )


def run_conversion_pipeline(
    request: ConversionRequest,
    *,
    pipeline: Pipeline[ConversionContext] | None = None,
    progress: ProgressReporter = NULL_PROGRESS,
    cancellation: CancellationToken | None = None,
) -> ConversionContext:
    """Run a conversion pipeline from ``ConversionContext(request=request)``.

    Args:
        request: The options of the run.
        pipeline: The pipeline to run; ``default_conversion_pipeline()`` when
            ``None``.
        progress: Reporter forwarded to ``Pipeline.run`` (one unit per step).
        cancellation: Token forwarded to ``Pipeline.run`` and to each step.

    Returns:
        The final context: the filtered records, the parse statistics, and the
        request.

    Raises:
        OperationCancelledError: When the token is cancelled.
        PipelineStepError: When a step raises another exception.
    """
    # Build the default pipeline only when the caller supplies none.
    if pipeline is None:
        pipeline = default_conversion_pipeline()
    return pipeline.run(
        ConversionContext(request=request), progress=progress, cancellation=cancellation
    )
