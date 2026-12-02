# quicken_helper/gui_viewers/convert_tab.py
from __future__ import annotations

import logging
import logging.config
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Protocol, cast

from quicken_helper.controllers.data_session import DataSession
from quicken_helper.controllers.io_service import ParseStats, write_csv, write_qif
from quicken_helper.gui_viewers.helpers import (
    apply_multi_payee_filters,
    filter_date_range,
)
from quicken_helper.legacy import qif_writer as mod
from quicken_helper.utilities import LOGGING

logging.config.dictConfig(LOGGING)
log = logging.getLogger(__name__)

TxnDict = dict[str, Any]


def _txn_to_dict(obj: Any) -> TxnDict:
    if isinstance(obj, dict):
        typed = cast("dict[Any, Any]", obj)
        return {str(k): v for k, v in typed.items()}
    to_dict = getattr(obj, "to_dict", None)
    if callable(to_dict):
        result = to_dict()
        if isinstance(result, dict):
            typed_result = cast("dict[Any, Any]", result)
            return {str(k): v for k, v in typed_result.items()}
    raise TypeError(f"Cannot convert transaction to dict: {type(obj)!r}")


def _is_existing_file(path: Path) -> bool:
    """Report whether a path exists and is not a directory.

    Thin filesystem seam for `validate_conversion_paths`; keeping it separate
    lets the validation logic stay pure and testable without disk access.

    Args:
        path: The candidate input path.

    Returns:
        True when the path exists and is not a directory, otherwise False.

    Side effects:
        None. Reads filesystem metadata only.
    """
    return path.exists() and not path.is_dir()


def validate_conversion_paths(
    in_text: str, out_text: str, *, is_file: Callable[[Path], bool]
) -> str | None:
    """Validate the raw input and output path text of a conversion request.

    Args:
        in_text: Raw text of the input path field.
        out_text: Raw text of the output path field.
        is_file: Predicate that reports whether a path is an existing file.

    Returns:
        The user-facing error message for the first failing check, or None when
        both paths are acceptable.

    Side effects:
        None. Any filesystem access happens only inside `is_file`.
    """
    # Input is checked before output so the user fixes the first field first.
    # Empty text is rejected before `is_file` is consulted because Path("") is
    # the current directory, which would otherwise look like a valid path.
    stripped_in = in_text.strip()
    if not stripped_in or not is_file(Path(stripped_in)):
        return "Please select a valid input QIF file."
    if not out_text.strip():
        return "Please choose an output file."
    return None


class MessageBoxProtocol(Protocol):
    def showinfo(self, title: str, message: str) -> Any: ...

    def showerror(self, title: str, message: str) -> Any: ...

    def askyesno(self, title: str, message: str) -> bool: ...


class ConvertTab(ttk.Frame):
    """Primary function: Convert QIF → CSV/QIF with filters and profiles."""

    def __init__(
        self,
        master: tk.Misc,
        mb: MessageBoxProtocol | None = None,
        session: DataSession | None = None,
    ) -> None:
        super().__init__(master)
        self.mb: MessageBoxProtocol = mb or messagebox
        self.session: DataSession | None = session
        self.payees_text: tk.Text
        self.log: tk.Text
        self._last_qif_stats: ParseStats | None = None
        self._build()

    # ---------- UI ----------
    def _build(self) -> None:
        self.in_path = tk.StringVar()
        self.out_path = tk.StringVar()
        self.emit_var = tk.StringVar(value="csv")
        self.csv_profile = tk.StringVar(value="default")
        self.explode_var = tk.BooleanVar(value=False)
        self.match_var = tk.StringVar(value="contains")
        self.case_var = tk.BooleanVar(value=False)
        self.combine_var = tk.StringVar(value="any")
        self.date_from = tk.StringVar()
        self.date_to = tk.StringVar()

        io_frame = ttk.LabelFrame(self, text="Files")
        io_frame.pack(fill="x", padx=8, pady=6)

        ttk.Label(io_frame, text="Input QIF:").grid(row=0, column=0, sticky="w")
        ttk.Entry(io_frame, textvariable=self.in_path, width=90).grid(
            row=0, column=1, sticky="we", padx=5
        )
        ttk.Button(io_frame, text="Browse…", command=self._browse_in).grid(
            row=0, column=2
        )

        ttk.Label(io_frame, text="Output File:").grid(row=1, column=0, sticky="w")
        ttk.Entry(io_frame, textvariable=self.out_path, width=90).grid(
            row=1, column=1, sticky="we", padx=5
        )
        ttk.Button(io_frame, text="Browse…", command=self._browse_out).grid(
            row=1, column=2
        )
        io_frame.columnconfigure(1, weight=1)

        opt = ttk.LabelFrame(self, text="Options")
        opt.pack(fill="x", padx=8, pady=6)
        ttk.Label(opt, text="Emit:").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(opt, text="CSV", variable=self.emit_var, value="csv").grid(
            row=0, column=1, sticky="w"
        )
        ttk.Radiobutton(
            opt, text="QIF", variable=self.emit_var, value="data_model"
        ).grid(row=0, column=2, sticky="w")
        ttk.Label(opt, text="CSV Profile:").grid(row=0, column=3, sticky="e")
        ttk.Combobox(
            opt,
            textvariable=self.csv_profile,
            values=["default", "quicken-windows", "quicken-mac"],
            width=18,
            state="readonly",
        ).grid(row=0, column=4, sticky="w", padx=5)
        ttk.Checkbutton(
            opt, text="Explode splits (CSV only)", variable=self.explode_var
        ).grid(row=0, column=5, sticky="w")

        flt = ttk.LabelFrame(self, text="Filters")
        flt.pack(fill="x", padx=8, pady=6)
        ttk.Label(flt, text="Payee filters (comma or newline separated):").grid(
            row=0, column=0, sticky="w"
        )
        self.payees_text = tk.Text(flt, height=4)
        self.payees_text.grid(
            row=1, column=0, columnspan=6, sticky="we", padx=5, pady=4
        )
        flt.columnconfigure(5, weight=1)

        ttk.Label(flt, text="Match:").grid(row=2, column=0, sticky="e")
        ttk.Combobox(
            flt,
            textvariable=self.match_var,
            values=["contains", "exact", "startswith", "endswith", "glob", "regex"],
            width=16,
            state="readonly",
        ).grid(row=2, column=1, sticky="w")
        ttk.Checkbutton(flt, text="Case sensitive", variable=self.case_var).grid(
            row=2, column=2, sticky="w"
        )

        ttk.Label(flt, text="Combine:").grid(row=2, column=3, sticky="e")
        ttk.Combobox(
            flt,
            textvariable=self.combine_var,
            values=["any", "all"],
            width=10,
            state="readonly",
        ).grid(row=2, column=4, sticky="w")

        ttk.Label(flt, text="Date from:").grid(row=3, column=0, sticky="e")
        ttk.Entry(flt, textvariable=self.date_from, width=16).grid(
            row=3, column=1, sticky="w"
        )
        ttk.Label(flt, text="Date to:").grid(row=3, column=2, sticky="e")
        ttk.Entry(flt, textvariable=self.date_to, width=16).grid(
            row=3, column=3, sticky="w"
        )
        ttk.Label(flt, text="(Formats: mm/dd'yy, mm/dd/yyyy, yyyy-mm-dd)").grid(
            row=3, column=4, columnspan=2, sticky="w"
        )

        runf = ttk.Frame(self)
        runf.pack(fill="x", padx=8, pady=6)
        ttk.Button(runf, text="Run Conversion", command=self.run_conversion).pack(
            side="left"
        )
        ttk.Button(runf, text="Quit", command=self.master.destroy).pack(side="right")

        logf = ttk.LabelFrame(self, text="Log")
        logf.pack(fill="both", expand=True, padx=8, pady=6)
        self.log = tk.Text(logf, height=12)
        self.log.pack(fill="both", expand=True, padx=5, pady=5)

        def _on_emit_change(*_: Any) -> None:
            self._update_output_extension()

        self.emit_var.trace_add("write", _on_emit_change)

    # ---------- actions ----------
    def _browse_in(self) -> None:
        path = filedialog.askopenfilename(
            title="Select input file",
            filetypes=[
                ("QIF / QFX files", ("*.qif", "*.qfx", "*.ofx")),
                ("QIF files", "*.qif"),
                ("QFX/OFX files", ("*.qfx", "*.ofx")),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.in_path.set(path)

    def _browse_out(self) -> None:
        emit = self.emit_var.get()
        if emit == "data_model":
            default_ext = ".qif"
            ft = [("QIF files", "*.qif"), ("All files", "*.*")]
        else:
            default_ext = ".csv"
            ft = [("CSV files", "*.csv"), ("All files", "*.*")]
        path = filedialog.asksaveasfilename(
            title="Select output file", defaultextension=default_ext, filetypes=ft
        )
        if path:
            self.out_path.set(path)

    def logln(self, msg: str) -> None:
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.update_idletasks()

    def _parse_payee_filters(self) -> list[str]:
        raw = self.payees_text.get("1.0", "end").strip()
        if not raw:
            return []
        parts: list[str] = []
        for chunk in raw.replace(",", "\n").splitlines():
            s = chunk.strip()
            if s:
                parts.append(s)
        return parts

    def _update_output_extension(self) -> None:
        desired_ext = ".csv" if self.emit_var.get() == "csv" else ".qif"
        cur = self.out_path.get().strip()
        if not cur:
            in_cur = self.in_path.get().strip()
            if in_cur:
                p_in = Path(in_cur)
                suggested = str(p_in.with_suffix(desired_ext))
                self.out_path.set(suggested)
            return
        p = Path(cur)
        cur_ext = p.suffix.lower()
        if cur_ext in ("", ".csv", ".qif"):
            new_path = (
                str(p.with_suffix(desired_ext)) if cur_ext else str(p) + desired_ext
            )
            self.out_path.set(new_path)

    def _load_qif_transactions_with_stats(
        self, path: Path, encoding: str = "utf-8"
    ) -> tuple[list[TxnDict], ParseStats]:
        """Load QIF transactions and return parse statistics."""
        session = self.session

        if session is not None and session.qif_path == path:
            log.info(
                "Using cached transactions from DataSession (%d txns)",
                len(session.qif_txns),
            )
            stats = session.qif_stats or ParseStats(
                lines_read=0, transactions_parsed=len(session.qif_txns)
            )
            return [_txn_to_dict(t) for t in session.qif_txns], stats

        ext = path.suffix.lower()
        if ext in (".qfx", ".ofx"):
            log.debug("Parsing QFX/OFX: %s", path)
            from quicken_helper.legacy.qfx_to_txns import parse_qfx

            txns = parse_qfx(path)
            stats = ParseStats(
                lines_read=0, transactions_parsed=len(txns), transactions_skipped=0
            )
            return txns, stats

        log.debug("Parsing QIF: %s", path)
        from quicken_helper.controllers import qif_loader as ql

        load_with_stats = getattr(ql, "load_transactions_with_stats", None)
        if callable(load_with_stats):
            load_with_stats_fn = cast(
                "Callable[..., tuple[list[Any], ParseStats]]",
                load_with_stats,
            )
            txns_protocol, stats = load_with_stats_fn(path, encoding=encoding)
            txns: list[TxnDict] = [_txn_to_dict(t) for t in txns_protocol]
            return txns, stats

        qf = ql.parse_qif_unified_protocol(path)
        txns = [_txn_to_dict(t) for t in qf.transactions]
        stats = ParseStats(
            lines_read=len(qf.transactions),
            transactions_parsed=len(txns),
            transactions_skipped=0,
        )
        return txns, stats

    def _load_qif_transactions(
        self, path: Path, encoding: str = "utf-8"
    ) -> list[TxnDict]:
        """Backward-compatible wrapper returning only transactions."""
        txns, stats = self._load_qif_transactions_with_stats(path, encoding=encoding)
        self._last_qif_stats = stats
        return txns

    def _maybe_report_stats(self, stats: ParseStats) -> None:
        """Log parse statistics and surface warnings to the user."""
        self._last_qif_stats = stats
        summary = (
            f"Parsed {stats.transactions_parsed} transactions "
            f"(lines={stats.lines_read}, skipped={stats.transactions_skipped})."
        )
        self.logln(summary)
        if stats.errors:
            self.logln("Parse warnings:")
            for err in stats.errors:
                self.logln(f"- {err}")
            self.mb.showinfo(
                "Parse warnings",
                summary + "\n" + "\n".join(stats.errors),
            )

    def run_conversion(self) -> None:
        try:
            in_text = self.in_path.get()
            out_text = self.out_path.get()
            message = validate_conversion_paths(
                in_text, out_text, is_file=_is_existing_file
            )
            if message is not None:
                self.mb.showerror("Error", message)
                return
            in_path = Path(in_text.strip())
            out_path = Path(out_text.strip())
            log.info(
                "ConvertTab.run_conversion start | in=%s out=%s", in_path, out_path
            )
            if Path(out_path).exists():
                if not self.mb.askyesno(
                    "Confirm Overwrite",
                    f"The file already exists:\n\n{out_path}\n\nDo you want to overwrite it?",
                ):
                    return

            emit = self.emit_var.get()
            csv_profile = self.csv_profile.get()
            explode = self.explode_var.get()
            df = self.date_from.get().strip()
            dt = self.date_to.get().strip()
            payees = self._parse_payee_filters()
            match_mode = self.match_var.get()
            case_sensitive = self.case_var.get()
            combine = self.combine_var.get()

            # Load transactions using helper method (handles session caching)
            ext = in_path.suffix.lower()
            if ext in (".qfx", ".ofx"):
                self.logln("Parsing QFX/OFX…")
            else:
                self.logln("Parsing QIF…")

            txns, stats = self._load_qif_transactions_with_stats(in_path)
            self._maybe_report_stats(stats)

            if df or dt:
                self.logln(
                    f"Filtering by date range: from={df or 'MIN'} to={dt or 'MAX'}"
                )
                txns = filter_date_range(txns, df, dt)

            if payees:
                self.logln(
                    f"Applying payee filters: {payees} "
                    f"(mode={match_mode}, case={'yes' if case_sensitive else 'no'}, combine={combine})"
                )
                txns = apply_multi_payee_filters(
                    txns,
                    payees,
                    mode=match_mode,
                    case_sensitive=case_sensitive,
                    combine=combine,
                )

            self.logln(f"Transactions after filters: {len(txns)}")
            if emit == "data_model":
                self.logln(f"Writing QIF → {out_path}")
                write_qif(txns, out_path)
                self.mb.showinfo("Done", f"Filtered QIF written:\n{out_path}")
                return

            if csv_profile == "quicken-windows":
                self.logln(f"Writing CSV (Quicken Windows profile) → {out_path}")
                write_csv(txns, out_path, profile="quicken-windows")
            elif csv_profile == "quicken-mac":
                self.logln(f"Writing CSV (Quicken Mac/Mint profile) → {out_path}")
                write_csv(txns, out_path, profile="quicken-mac")
            else:
                if explode:
                    self.logln(f"Writing CSV (exploded splits) → {out_path}")
                    mod.write_csv_exploded(txns, out_path)
                else:
                    self.logln(f"Writing CSV (flattened) → {out_path}")
                    mod.write_csv_flat(txns, out_path)

            self.mb.showinfo("Done", f"CSV written:\n{out_path}")
        except Exception as e:
            log.exception("ConvertTab.run_conversion failed")
            self.mb.showerror("Error", str(e))
            self.logln(f"ERROR: {e}")
