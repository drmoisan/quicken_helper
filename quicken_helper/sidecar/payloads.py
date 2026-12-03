"""Typed param readers and payload serializers of the sidecar protocol.

Both halves are pure and perform no I/O; schema validation runs in the tests
only (SD19).

Param readers: ``ParamReader`` applies the shared rules (unknown key, missing
required key, wrong JSON type, out-of-range number), each raising ``RpcError``
-32602 with ``data = {"param", "reason"}``. One ``read_*`` function per method
returns a frozen dataclass; an omitted ``params`` member arrives as ``{}``.

Serializers: fixed-key dictionaries for transactions, splits, category rows
and pairs, and parse statistics. Decimal amounts are JSON strings and the
1900-01-01 sentinel date is ``null``.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal, cast

from quicken_helper.controllers.io_service import ParseStats
from quicken_helper.data_model.excel import ExcelTransaction
from quicken_helper.data_model.interfaces import ISplit, ITransaction
from quicken_helper.sidecar.framing import INVALID_PARAMS, JsonObject, RpcError

type SaveTarget = Literal["merged_qif", "normalized_excel"]

SAVE_TARGETS: frozenset[str] = frozenset({"merged_qif", "normalized_excel"})
_VERSION_PATTERN = re.compile(r"^(\d+)\.(\d+)$")
_SENTINEL_DATE = date(1900, 1, 1)
# convert.run options passed to ConversionRequest unchanged, by JSON type;
# omitted options keep the ConversionRequest defaults.
_CONVERT_TEXT_OPTIONS: tuple[str, ...] = (
    "output_format",
    "csv_profile",
    "date_from",
    "date_to",
    "payee_match_mode",
    "payee_combine",
    "encoding",
)
_CONVERT_BOOL_OPTIONS: tuple[str, ...] = ("explode_splits", "payee_case_sensitive")


def invalid_param(param: str, reason: str) -> RpcError:
    """Return the -32602 error for ``param`` (``""`` for a multi-param rule).

    Args:
        param: The param name.
        reason: Description of the violation.

    Returns:
        RpcError: ``INVALID_PARAMS`` with ``data = {"param", "reason"}``.
    """
    return RpcError(INVALID_PARAMS, data={"param": param, "reason": reason})


def _is_int(value: object) -> bool:
    """Return whether ``value`` is a JSON integer; ``bool`` is excluded."""
    return isinstance(value, int) and not isinstance(value, bool)


class ParamReader:
    """Reads typed values from one params object.

    Usage: construct with the params object and the allowed keys (an unknown
    key is rejected at construction), then call one accessor per key. Every
    violation raises ``RpcError`` -32602.

    Attributes:
        _params: The params object being read.
    """

    def __init__(self, params: JsonObject, allowed: Iterable[str]) -> None:
        """Hold ``params`` after rejecting the first unknown key (sorted order).

        Args:
            params: The request params object.
            allowed: The key names the method accepts.

        Raises:
            RpcError: -32602 for an unknown key.
        """
        unknown = sorted(set(params) - set(allowed))
        if unknown:
            raise invalid_param(unknown[0], "unknown param")
        self._params = params

    def has(self, key: str) -> bool:
        """Return whether ``key`` is present in the params object."""
        return key in self._params

    def _value(self, key: str) -> object:
        """Return the raw value of ``key``; -32602 when it is absent."""
        if key not in self._params:
            raise invalid_param(key, "missing required param")
        return cast("object", self._params[key])

    def text(self, key: str) -> str:
        """Return the required string ``key``; -32602 when absent or not a string."""
        value = self._value(key)
        if not isinstance(value, str):
            raise invalid_param(key, "must be a string")
        return value

    def flag(self, key: str, default: bool) -> bool:
        """Return the boolean ``key``, or ``default`` when absent; -32602 for a non-boolean."""
        if not self.has(key):
            return default
        value = self._value(key)
        if not isinstance(value, bool):
            raise invalid_param(key, "must be a boolean")
        return value

    def integer(self, key: str, *, maximum: int | None = None) -> int:
        """Return the required integer ``key`` in ``0..maximum``.

        ``maximum`` ``None`` means no upper bound; indices are checked against
        their list by the handlers. Raises ``RpcError`` -32602 when the key is
        absent, not an integer, or out of range.
        """
        value = self._value(key)
        if not _is_int(value):
            raise invalid_param(key, "must be an integer")
        number = cast("int", value)
        if number < 0 or (maximum is not None and number > maximum):
            raise invalid_param(key, "out of range")
        return number

    def fraction(self, key: str, default: float) -> float:
        """Return the number ``key`` in 0..1, or ``default`` when absent.

        Raises ``RpcError`` -32602 for a non-number or a value outside 0..1
        (NaN is outside).
        """
        if not self.has(key):
            return default
        value = self._value(key)
        if not (_is_int(value) or isinstance(value, float)):
            raise invalid_param(key, "must be a number")
        number = float(cast("float", value))
        if not 0.0 <= number <= 1.0:
            raise invalid_param(key, "out of range")
        return number

    def text_list(self, key: str) -> tuple[str, ...]:
        """Return the required list of strings ``key``; -32602 for any other value."""
        value = self._value(key)
        items = cast("list[object]", value) if isinstance(value, list) else None
        # A non-list, or a list holding any non-string element, is rejected.
        if items is None or not all(isinstance(item, str) for item in items):
            raise invalid_param(key, "must be a list of strings")
        return tuple(cast("list[str]", items))


@dataclass(frozen=True)
class HandshakeParams:
    """``system.handshake`` params: version text, its parsed parts, client name."""

    protocol_version: str
    major: int
    minor: int
    client_name: str | None


@dataclass(frozen=True)
class LoadQifParams:
    """``session.load_qif`` params: input path and text encoding."""

    path: str
    encoding: str


@dataclass(frozen=True)
class ConvertParams:
    """``convert.run`` params.

    Attributes:
        input_path: The file to convert.
        output_path: The file to write.
        overwrite: Whether an existing output may be replaced.
        options: The other ``ConversionRequest`` keyword arguments supplied,
            type-checked; omitted options keep the request defaults.
    """

    input_path: str
    output_path: str
    overwrite: bool
    options: dict[str, Any]


@dataclass(frozen=True)
class IndexPair:
    """``match.transactions.unpair`` indices: ``first`` bank, ``second`` Excel.

    Either may be ``None``, never both.
    """

    first: int | None
    second: int | None


@dataclass(frozen=True)
class SaveParams:
    """``session.save`` params: target, output path, and the two flags."""

    target: SaveTarget
    output_path: str
    only_matched: bool
    overwrite: bool


def read_no_params(params: JsonObject) -> None:
    """Reject any key for a method without params; -32602 on a key."""
    ParamReader(params, ())


def read_handshake_params(params: JsonObject) -> HandshakeParams:
    """Read ``system.handshake`` params (SD3).

    Raises ``RpcError`` -32602 for an unknown key, a missing or non-string
    version, a version not matching ``^\\d+\\.\\d+$``, or a non-string
    ``client_name``.
    """
    reader = ParamReader(params, ("protocol_version", "client_name"))
    text = reader.text("protocol_version")
    match = _VERSION_PATTERN.match(text)
    if match is None:
        raise invalid_param("protocol_version", "must match <major>.<minor>")
    client_name = reader.text("client_name") if reader.has("client_name") else None
    return HandshakeParams(text, int(match.group(1)), int(match.group(2)), client_name)


def read_load_qif_params(params: JsonObject) -> LoadQifParams:
    """Read ``session.load_qif`` params; ``encoding`` defaults to ``utf-8``.

    Raises:
        RpcError: -32602 for an unknown key or a missing or non-string value.
    """
    reader = ParamReader(params, ("path", "encoding"))
    encoding = reader.text("encoding") if reader.has("encoding") else "utf-8"
    return LoadQifParams(path=reader.text("path"), encoding=encoding)


def read_path_param(params: JsonObject) -> str:
    """Read the only param ``path`` of ``session.load_excel``; -32602 otherwise."""
    return ParamReader(params, ("path",)).text("path")


def read_convert_params(params: JsonObject) -> ConvertParams:
    """Read ``convert.run`` params.

    Enumeration values are type-checked as strings only; ``ConversionRequest``
    rejects a value outside its set and the handler maps that to -32602.
    Raises ``RpcError`` -32602 for an unknown key, a missing path, or a value
    of the wrong JSON type.
    """
    allowed = (
        "input_path",
        "output_path",
        "overwrite",
        "payee_queries",
        *_CONVERT_TEXT_OPTIONS,
        *_CONVERT_BOOL_OPTIONS,
    )
    reader = ParamReader(params, allowed)
    options: dict[str, Any] = {}
    # Pass on only the options the client supplied, each checked for its type.
    for key in _CONVERT_TEXT_OPTIONS:
        if reader.has(key):
            options[key] = reader.text(key)
    for key in _CONVERT_BOOL_OPTIONS:
        if reader.has(key):
            options[key] = reader.flag(key, False)
    if reader.has("payee_queries"):
        options["payee_queries"] = reader.text_list("payee_queries")
    return ConvertParams(
        input_path=reader.text("input_path"),
        output_path=reader.text("output_path"),
        overwrite=reader.flag("overwrite", False),
        options=options,
    )


def read_min_score(params: JsonObject) -> int:
    """Read ``match.transactions.run`` ``min_score`` (0..100, default 50); -32602 otherwise."""
    reader = ParamReader(params, ("min_score",))
    return reader.integer("min_score", maximum=100) if reader.has("min_score") else 50


def read_include_reasons(params: JsonObject) -> bool:
    """Read ``match.transactions.list`` ``include_reasons`` (default false)."""
    return ParamReader(params, ("include_reasons",)).flag("include_reasons", False)


def read_index_pair(params: JsonObject, first: str, second: str) -> tuple[int, int]:
    """Read the two required non-negative indices named ``first`` and ``second``.

    Raises ``RpcError`` -32602 for an unknown key, a missing index, a
    non-integer, or a negative value.
    """
    reader = ParamReader(params, (first, second))
    return reader.integer(first), reader.integer(second)


def read_transaction_unpair_params(params: JsonObject) -> IndexPair:
    """Read ``match.transactions.unpair`` params: (bank, Excel), at least one.

    Raises:
        RpcError: -32602 for an unknown key, a non-integer or negative index,
            or when neither index is present.
    """
    reader = ParamReader(params, ("bank_index", "excel_index"))
    bank = reader.integer("bank_index") if reader.has("bank_index") else None
    excel = reader.integer("excel_index") if reader.has("excel_index") else None
    if bank is None and excel is None:
        raise invalid_param("", "bank_index or excel_index is required")
    return IndexPair(bank, excel)


def read_threshold(params: JsonObject) -> float:
    """Read ``match.categories.run`` ``threshold`` (0..1, default 0.84)."""
    return ParamReader(params, ("threshold",)).fraction("threshold", 0.84)


def read_single_index(params: JsonObject, key: str) -> int:
    """Read the only param ``key``, a non-negative index; -32602 otherwise."""
    return ParamReader(params, (key,)).integer(key)


def read_save_params(params: JsonObject) -> SaveParams:
    """Read ``session.save`` params; both flags default to ``False``.

    Raises:
        RpcError: -32602 for an unknown key, a missing or wrongly typed value,
            or a ``target`` other than ``merged_qif`` or ``normalized_excel``.
    """
    keys = ("target", "output_path", "only_matched", "overwrite")
    reader = ParamReader(params, keys)
    target = reader.text("target")
    if target not in SAVE_TARGETS:
        raise invalid_param("target", "must be merged_qif or normalized_excel")
    return SaveParams(
        target=cast("SaveTarget", target),
        output_path=reader.text("output_path"),
        only_matched=reader.flag("only_matched", False),
        overwrite=reader.flag("overwrite", False),
    )


def read_task_id(params: JsonObject) -> str:
    """Read ``task.cancel`` ``task_id``; -32602 for a missing or non-string id."""
    return ParamReader(params, ("task_id",)).text("task_id")


def serialize_date(value: date) -> str | None:
    """Return ISO ``YYYY-MM-DD`` text, or ``None`` for the 1900-01-01 sentinel."""
    return None if value == _SENTINEL_DATE else value.isoformat()


def serialize_split(split: ISplit) -> JsonObject:
    """Return ``{"category", "memo", "amount"}`` of one split, amount as text."""
    return {"category": split.category, "memo": split.memo, "amount": str(split.amount)}


def serialize_transaction(
    index: int, txn: ITransaction, paired_index: int | None
) -> JsonObject:
    """Return the fixed-key ``transaction`` payload of ``common.schema.json``.

    Args:
        index: Zero-based position of the transaction in its session list.
        txn: The transaction.
        paired_index: Index of the paired row on the other side, or ``None``.

    Returns:
        JsonObject: The payload; ``checknum`` holds ``action_chk``.
    """
    # Serialize each split in order; the count is reported beside the list.
    splits = [serialize_split(split) for split in txn.splits]
    return {
        "index": index,
        "date": serialize_date(txn.date),
        "amount": str(txn.amount),
        "payee": txn.payee,
        "memo": txn.memo,
        "category": txn.category,
        "account": txn.account.name,
        "checknum": txn.action_chk,
        "cleared": txn.cleared.value,
        "splits": splits,
        "split_count": len(splits),
        "paired_index": paired_index,
    }


def serialize_excel_transaction(
    index: int, txn: ExcelTransaction, paired_index: int | None
) -> JsonObject:
    """Return the transaction payload plus the Excel ``txn_id`` and ``rationale``.

    ``index`` is the position in ``DataSession.excel_txns`` and
    ``paired_index`` the paired bank row, or ``None``.
    """
    row = serialize_transaction(index, txn, paired_index)
    row["txn_id"] = txn.txn_id
    row["rationale"] = txn.rationale
    return row


def serialize_parse_stats(stats: ParseStats | None) -> JsonObject | None:
    """Return the ``parse_stats`` payload, or ``None`` when ``stats`` is ``None``."""
    if stats is None:
        return None
    return {
        "lines_read": stats.lines_read,
        "transactions_parsed": stats.transactions_parsed,
        "transactions_skipped": stats.transactions_skipped,
        "errors": list(stats.errors),
    }


def serialize_category_listing(
    qif_names: Sequence[str], excel_names: Sequence[str], mapping: Mapping[str, str]
) -> JsonObject:
    """Return the ``match.categories.list`` result.

    Args:
        qif_names: QIF category names; positions are the QIF indices.
        excel_names: Excel category names; positions are the Excel indices.
        mapping: Excel name to QIF name, as held by ``CategoryMatchSession``.

    Returns:
        JsonObject: ``{"qif", "excel", "pairs"}``; rows are ``{"index",
        "name", "paired_index"}`` and ``pairs`` is sorted by ``excel_index``.
    """
    # Position of each name on its side; names are unique per side.
    qif_position = {name: i for i, name in enumerate(qif_names)}
    excel_position = {name: j for j, name in enumerate(excel_names)}
    # Translate each mapped name pair to its index pair, sorted by Excel index.
    pairs = sorted(
        (
            {"excel_index": excel_position[excel], "qif_index": qif_position[qif]}
            for excel, qif in mapping.items()
        ),
        key=lambda pair: pair["excel_index"],
    )
    # Paired index of each row on either side, derived from the pairs.
    qif_paired = {pair["qif_index"]: pair["excel_index"] for pair in pairs}
    excel_paired = {pair["excel_index"]: pair["qif_index"] for pair in pairs}
    return {
        "qif": _category_rows(qif_names, qif_paired),
        "excel": _category_rows(excel_names, excel_paired),
        "pairs": pairs,
    }


def _category_rows(names: Sequence[str], paired: Mapping[int, int]) -> list[JsonObject]:
    """Return one ``category_row`` per name; ``paired`` maps index to other-side index."""
    # Build one row per position; an unpaired row carries a null paired_index.
    return [
        {"index": i, "name": name, "paired_index": paired.get(i)}
        for i, name in enumerate(names)
    ]


def qif_category_records(txns: Sequence[ITransaction]) -> list[dict[str, Any]]:
    """Return the category source records of ``match.categories.run`` (SD13).

    ``to_dict`` is not used, because it raises for the sentinel date.

    Args:
        txns: Every loaded QIF transaction.

    Returns:
        list[dict[str, Any]]: One ``{"category", "splits": [{"category"}]}``
        record per transaction, as ``extract_qif_categories`` reads them.
    """
    # Keep only the category of each transaction and of each of its splits.
    return [
        {
            "category": txn.category,
            "splits": [{"category": split.category} for split in txn.splits],
        }
        for txn in txns
    ]
