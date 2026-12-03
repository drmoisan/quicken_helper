#!/usr/bin/env python3
"""
QIF → CSV converter (enhanced)

Features:
- Robust QIF parser (whitespace-tolerant, supports splits & investments)
- Filtering:
  * by payee (single or multiple), modes: contains/exact/startswith/endswith/regex/glob
  * by date range (--date-from, --date-to)
- Writers:
  * Generic CSV (flat or exploded)
  * Quicken Windows CSV profile
  * Quicken Mac (Mint) CSV profile
  * QIF writer for round-trips
- CLI with combinations of the above
"""

from __future__ import annotations

import csv
import fnmatch
import re
from collections.abc import Iterable
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import (
    IO,
    Any,
    Literal,
    TextIO,
    cast,
    overload,
)

from quicken_helper.utilities import to_date
from quicken_helper.utilities.converters_scalar import default_date

# ------------------------ Filtering helpers ------------------------


def _match_one(payee: str, query: str, mode: str, case_sensitive: bool) -> bool:
    if mode == "regex":
        flags = 0 if case_sensitive else re.IGNORECASE
        return re.search(query, payee, flags) is not None

    if not case_sensitive:
        payee_cmp = payee.lower()
        query_cmp = query.lower()
    else:
        payee_cmp = payee
        query_cmp = query

    if mode == "contains":
        return query_cmp in payee_cmp
    if mode == "exact":
        return payee_cmp == query_cmp
    if mode == "startswith":
        return payee_cmp.startswith(query_cmp)
    if mode == "endswith":
        return payee_cmp.endswith(query_cmp)
    if mode == "glob":
        if case_sensitive:
            return fnmatch.fnmatchcase(payee, query)
        else:
            return fnmatch.fnmatch(payee_cmp, query_cmp)
    raise ValueError(f"Unknown match mode: {mode}")


def filter_by_payee(
    txns: list[dict[str, Any]],
    query: str,
    mode: str = "contains",
    case_sensitive: bool = False,
) -> list[dict[str, Any]]:
    """Filter transactions by a single payee query."""
    return [
        t for t in txns if _match_one(t.get("payee", ""), query, mode, case_sensitive)
    ]


def filter_by_payees(
    txns: list[dict[str, Any]],
    queries: Iterable[str],
    mode: str = "contains",
    case_sensitive: bool = False,
    combine: str = "any",
) -> list[dict[str, Any]]:
    """
    Filter transactions by multiple payee queries.
    combine: 'any' (OR) or 'all' (AND)
    """
    qlist = list(queries)
    out: list[dict[str, Any]] = []
    for t in txns:
        payee = t.get("payee", "")
        matches = [_match_one(payee, q, mode, case_sensitive) for q in qlist]
        ok = any(matches) if combine == "any" else all(matches)
        if ok:
            out.append(t)
    return out


# Date parsing and filtering


def filter_by_date_range(
    txns: list[dict[str, Any]], date_from: str | None, date_to: str | None
) -> list[dict[str, Any]]:
    """Filter by date range. Dates inclusive. Accepts mm/dd'yy, mm/dd/yyyy, or yyyy-mm-dd strings.

    Unparseable dates are skipped (not included in output).
    """
    df = to_date(date_from, False) if date_from else None
    dt = to_date(date_to, False) if date_to else None
    sentinel = default_date()
    out: list[dict[str, Any]] = []
    for t in txns:
        ds = t.get("date", "")
        d = to_date(ds, False)
        # Skip unparseable dates (which return sentinel value)
        if d == sentinel:
            continue
        if df and d < df:
            continue
        if dt and d > dt:
            continue
        out.append(t)
    return out


# --------------------- Writer Helpers ---------------------


def _emit_multiline_field(out: TextIO, tag: str, value: str) -> None:
    """
    Write a multi-line QIF field so that EACH line is prefixed with the tag.
    Example:
      MLine 1
      MLine 2
    """
    if value == "":
        return
    for line in str(value).splitlines():
        out.write(f"{tag}{line}\n")


@overload
def _open_for_write(
    path: Path,
    binary: Literal[True],
    *,
    ensure_parent: bool = ...,
    **kwargs: Any,
) -> IO[bytes]: ...
@overload
def _open_for_write(
    path: Path,
    binary: Literal[False] = False,
    *,
    ensure_parent: bool = ...,
    newline: str | None = ...,
    encoding: str | None = ...,
    **kwargs: Any,
) -> IO[str]: ...


def _open_for_write(
    path: Path,
    binary: bool = False,
    *,
    ensure_parent: bool = True,
    newline: str | None = "\n",
    encoding: str | None = "utf-8",
    **kwargs: Any,
) -> IO[Any]:
    if ensure_parent:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass

    if binary:
        return cast("IO[bytes]", open(path, "wb", **kwargs))

    if "newline" in kwargs:
        newline = kwargs.pop("newline")
    if "encoding" in kwargs:
        encoding = kwargs.pop("encoding")

    return cast(
        "IO[str]", open(path, "w", newline=newline, encoding=encoding, **kwargs)
    )


# ------------------------ Writers ------------------------


def write_csv_flat(
    txns: list[dict[str, Any]], out_path: Path, newline: str = ""
) -> None:
    """
    Write a flat CSV - One row per transaction; splits flattened into pipe-delimited columns.
    Uses _open_for_write so tests can redirect to an in-memory stream.
    """
    import csv

    fieldnames = [
        "account",
        "type",
        "date",
        "amount",
        "payee",
        "memo",
        "category",
        "transfer_account",
        "checknum",
        "cleared",
        "address",
        "action",
        "security",
        "quantity",
        "price",
        "commission",
        "split_count",
        "split_category",
        "split_memo",
        "split_amount",
    ]

    with _open_for_write(out_path, binary=False, newline=newline) as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for t in txns:
            splits = t.get("splits", [])
            row = dict(t)
            row["split_count"] = str(len(splits))
            row["split_category"] = (
                " | ".join(s.get("category", "") for s in splits) if splits else ""
            )
            row["split_memo"] = (
                " | ".join(s.get("memo", "") for s in splits) if splits else ""
            )
            row["split_amount"] = (
                " | ".join(s.get("amount", "") for s in splits) if splits else ""
            )
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def write_csv_exploded(
    txns: list[dict[str, Any]], out_path: Path, newline: str = ""
) -> None:
    """
    Write an exploded CSV (one row per split; transactions without splits
    still produce a single row). Uses _open_for_write for testable I/O.
    """
    import csv

    fieldnames = [
        "account",
        "type",
        "date",
        "amount",
        "payee",
        "memo",
        "category",
        "transfer_account",
        "checknum",
        "cleared",
        "address",
        "action",
        "security",
        "quantity",
        "price",
        "commission",
        "split_category",
        "split_memo",
        "split_amount",
    ]

    with _open_for_write(out_path, binary=False, newline=newline) as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()

        for t in txns:
            splits = t.get("splits", [])
            base = {k: t.get(k, "") for k in fieldnames if not k.startswith("split_")}
            if splits:
                for s in splits:
                    row = dict(base)
                    row["split_category"] = s.get("category", "")
                    row["split_memo"] = s.get("memo", "")
                    row["split_amount"] = s.get("amount", "")
                    writer.writerow(row)
            else:
                writer.writerow(base)


def _safe_float(s: str) -> float | None:
    try:
        return float(s.replace(",", ""))
    except Exception:
        return None


def write_csv_quicken_windows(
    txns: list[dict[str, Any]], out_path: Path, newline: str = ""
) -> None:
    """
    Quicken Windows CSV header order:
    Date, Payee, FI Payee, Amount, Debit/Credit, Category, Account, Tag, Memo, Chknum
    """
    fieldnames = [
        "Date",
        "Payee",
        "FI Payee",
        "Amount",
        "Debit/Credit",
        "Category",
        "Account",
        "Tag",
        "Memo",
        "Chknum",
    ]
    with _open_for_write(out_path, binary=False, newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\r\n")  # Windows

        w.writeheader()
        for t in txns:
            amt = t.get("amount", "")
            row = {
                "Date": t.get("date", ""),
                "Payee": t.get("payee", ""),
                "FI Payee": "",
                "Amount": amt,
                "Debit/Credit": "",  # prefer signed Amount
                "Category": t.get("category", ""),
                "Account": t.get("account", ""),
                "Tag": "",
                "Memo": t.get("memo", ""),
                "Chknum": t.get("checknum", ""),
            }
            w.writerow(row)


def write_csv_quicken_mac(
    txns: list[dict[str, Any]], out_path: Path, newline: str = ""
) -> None:
    """
    Quicken Mac (Mint) CSV:
    Date, Description, Original Description, Amount, Transaction Type, Category, Account Name, Labels, Notes
    Amount must be positive; direction in Transaction Type: debit/credit
    """
    fieldnames = [
        "Date",
        "Description",
        "Original Description",
        "Amount",
        "Transaction Type",
        "Category",
        "Account Name",
        "Labels",
        "Notes",
    ]
    with _open_for_write(out_path, binary=False, newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        for t in txns:
            amt_s = t.get("amount", "")
            amt = _safe_float(amt_s) or 0.0
            # Determine debit/credit by sign; if 0 or missing, default to debit with amount as given
            txn_type = "credit" if amt > 0 else "debit"
            amt_abs = abs(amt)
            row = {
                "Date": t.get("date", ""),
                "Description": t.get("payee", ""),
                "Original Description": "",
                "Amount": f"{amt_abs:.2f}" if amt_s != "" else "",
                "Transaction Type": txn_type,
                "Category": t.get("category", ""),
                "Account Name": t.get("account", ""),
                "Labels": "",
                "Notes": t.get("memo", ""),
            }
            w.writerow(row)


# ... keep your existing imports and helpers ...


def _is_dataclass_instance(obj: Any) -> bool:
    # True for dataclass instances; False for dataclass *classes* (types)
    return is_dataclass(obj) and not isinstance(obj, type)


def write_qif(
    path: str | Path,
    txns: Iterable[Any],
    *,
    newline: str = "\n",
    encoding: str = "utf-8",
    ensure_parent: bool = True,
) -> int:
    """Write an iterable of transactions to a QIF file.

    Parameters
    ----------
    path : str | Path
        Destination file path.
    txns : Iterable[Any]
        Each item is either a dict-like legacy record, a dataclass instance,
        or an object exposing ``to_dict()``.
    newline : str, default "\\n"
        Line ending to use in text mode. Use "\\r\\n" if you want CRLF.
    encoding : str, default "utf-8"
        Text encoding for the output file.
    ensure_parent : bool, default True
        Create parent directories if they don't exist.

    Returns
    -------
    int
        Number of records written.
    """
    p = Path(path)

    current_account: str | None = None
    current_type: str | None = None
    written = 0

    with _open_for_write(
        p,
        binary=False,
        ensure_parent=ensure_parent,
        newline=newline,
        encoding=encoding,
    ) as fp:
        tfp: TextIO = cast("TextIO", fp)

        for rec in txns:
            # Normalize record to a dict[str, Any]
            if isinstance(rec, dict):
                d: dict[str, Any] = rec  # type: ignore[assignment]
            elif hasattr(rec, "to_dict") and callable(rec.to_dict):
                d = cast("dict[str, Any]", rec.to_dict())
            elif _is_dataclass_instance(rec):
                # Pylance: rec is still Any here; acceptable for asdict()
                d = asdict(rec)
            else:
                raise TypeError(
                    f"Unsupported transaction record type: {type(rec).__name__}; "
                    "expected dict, dataclass instance, or object with to_dict()."
                )

            current_account, current_type = legacy_write(
                current_account, current_type, tfp, d
            )
            written += 1

    return written


# def _write_qif_to_stream(txns: list[dict[str, Any]], fp: TextIO) -> None:
#     """
#     Core QIF writer that emits to a text stream.

#     Behavior:
#       - Emits an !Account block whenever the transaction's 'account' changes.
#         Includes:
#           * N<account name>
#           * T<account type> (e.g., TBank) derived from txn["type"] or default 'Bank'
#       - Emits the proper !Type:<TypeName> header when the transaction 'type' changes.
#       - Writes address lines correctly by splitting a single string on newlines,
#         or iterating a pre-split sequence of lines.
#       - Preserves existing behavior for memo: a single 'M' line may contain embedded
#         newlines if the memo is multi-line.
#     """
#     current_account: str | None = None
#     current_type: str | None = None

#     for r in txns:
#         if isinstance(r, ITransaction):
#             # Convert model to dict if initially
#             # Will eventually replace with emitter methods on the model
#             r = r.to_dict()
#         # Derive txn_type early since we may need it for the !Account block.
#         legacy_write(current_account, current_type, fp, r)


def _qif_date_text(value: Any) -> str:
    """Return the QIF date text for a legacy record's ``date`` value.

    The value is parsed with ``to_date(value, False)``, which accepts ISO text,
    ``MM/DD/YYYY``, Quicken ``M/D'YY``, and ``date`` objects. A parsed date is
    written as ``MM/DD/YYYY``, the form Quicken imports; text that cannot be
    parsed is written unchanged so that no input is lost. Text whose stripped
    form is non-empty and all ASCII digits is also written unchanged, because
    ``to_date`` would read it as a spreadsheet serial number (``"2"`` became
    ``01/02/1900``) or reject it with an error (``"99999999"``).

    Args:
        value: The record's ``date`` value (text or ``date``); typed ``Any``
            because legacy records are ``dict[str, Any]``.

    Returns:
        str: ``MM/DD/YYYY`` text, or ``str(value)`` when the value is digit-only
        text or cannot be parsed.
    """
    # Digit-only text is not a date form this writer recognizes; it is checked
    # before to_date so that it is never converted as a serial number.
    if isinstance(value, str):
        stripped = value.strip()
        if stripped and stripped.isascii() and stripped.isdigit():
            return str(value)
    parsed = to_date(value, False)
    # to_date returns the default_date() sentinel for unparseable input; keep
    # the original text in that case instead of writing the sentinel date.
    if parsed == default_date():
        return str(value)
    return parsed.strftime("%m/%d/%Y")


def _category_tag_text(category: Any, tag: Any) -> str:
    """Return the value of an ``L`` or ``S`` line from a category and a tag.

    Args:
        category: Category text; ``None`` or empty means no category.
        tag: Tag text; ``None`` or empty means no tag.

    Returns:
        str: ``<cat>/<tag>`` when the tag is non-empty (``/<tag>`` without a
        category), ``<cat>`` when only the category is non-empty, and an empty
        string when both are empty, in which case no line is written.
    """
    category_text = str(category or "")
    tag_text = str(tag or "")
    # QIF carries a tag after a "/" on the category line, so the tag decides
    # the form; without a tag the category is written alone.
    if tag_text:
        return f"{category_text}/{tag_text}"
    return category_text


def legacy_write(
    current_account: str | None,
    current_type: str | None,
    fp: TextIO,
    r: dict[str, Any],
) -> tuple[str | None, str | None]:
    """Emit a single QIF record from a legacy dict and return updated writer state."""
    # Normalize basic fields
    txn_type = str(r.get("type") or "Bank").strip()
    acct = str(r.get("account") or "").strip()

    # 1) Account block (when account changes and account is non-empty)
    if acct and acct != current_account:
        fp.write("!Account\n")
        fp.write(f"N{acct}\n")
        # Include account type in the account list block (per tests)
        fp.write(f"T{txn_type}\n")
        fp.write("^\n")
        current_account = acct
        # Reset the current_type so we re-emit the !Type header after switching accounts
        current_type = None

    # 2) Type header (when type changes; default to Bank)
    if txn_type != current_type:
        fp.write(f"!Type:{txn_type}\n")
        current_type = txn_type

    # 3) Transaction body
    d = r.get("date", "")
    if d:
        fp.write(f"D{_qif_date_text(d)}\n")
    amt = r.get("amount", "")
    if amt != "":
        fp.write(f"T{amt}\n")
    payee = r.get("payee", "")
    if payee:
        fp.write(f"P{payee}\n")
    memo = r.get("memo", "")
    if memo:
        _emit_multiline_field(fp, "M", str(memo))  # one M per logical line
    category_line = _category_tag_text(r.get("category", ""), r.get("tag", ""))
    if category_line:
        fp.write(f"L{category_line}\n")

    # Optional scalar fields
    checknum = r.get("checknum", "")
    if checknum:
        fp.write(f"N{checknum}\n")
    cleared = r.get("cleared", "")
    if cleared:
        fp.write(f"C{cleared}\n")

    # Address: single string (splitlines) or sequence of lines
    addr = r.get("address", "")
    addr_lines: list[str] = []
    if isinstance(addr, str):
        addr_lines = [line for line in addr.splitlines() if line != ""]
    elif addr:
        try:
            addr_lines = [str(x) for x in list(addr)]
        except Exception:
            addr_lines = []
    for line in addr_lines:
        fp.write(f"A{line}\n")

    # Investment fields (pass-through if present)
    action = r.get("action", "")
    if action:
        fp.write(f"N{action}\n")
    security = r.get("security", "")
    if security:
        fp.write(f"Y{security}\n")
    quantity = r.get("quantity", "")
    if quantity != "":
        fp.write(f"Q{quantity}\n")
    price = r.get("price", "")
    if price != "":
        fp.write(f"I{price}\n")
    commission = r.get("commission", "")
    if commission != "":
        fp.write(f"O{commission}\n")

    # 4) Splits
    splits: list[dict[str, Any]] = r.get("splits", [])
    for s in splits:
        split_line = _category_tag_text(s.get("category", ""), s.get("tag", ""))
        if split_line:
            fp.write(f"S{split_line}\n")
        sm = s.get("memo", "")
        if sm:
            fp.write(f"E{sm}\n")
        sa = s.get("amount", "")
        if sa != "":
            fp.write(f"${sa}\n")

    # 5) Record terminator
    fp.write("^\n")

    return current_account, current_type
