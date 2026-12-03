import { isJsonObject } from "../../shared/protocol/json-rpc";
import type {
  BankTransaction,
  ExcelTransaction,
  MethodMap,
  Transaction,
} from "../../shared/protocol/v1-methods";

/** The result of `match.transactions.list`. */
export type TransactionList = MethodMap["match.transactions.list"]["result"];

/** A matched pair with both of its rows. */
export interface PairRow {
  readonly bank: BankTransaction;
  readonly excel: ExcelTransaction;
}

/** The three lists of the transaction view, sorted in Tk order. */
export interface TransactionRows {
  readonly unmatchedBank: readonly BankTransaction[];
  readonly unmatchedExcel: readonly ExcelTransaction[];
  readonly pairs: readonly PairRow[];
}

/** A task result as `task.finished` delivers it. */
export type TaskResult = Readonly<Record<string, unknown>>;

/** The display and sort text of a nullable ISO date; a missing date is empty. */
function dateText(date: string | null): string {
  return date ?? "";
}

/** Ordinal comparison of two strings. */
function compareText(left: string, right: string): number {
  if (left < right) {
    return -1;
  }
  return left > right ? 1 : 0;
}

/** Tk row order: date, amount, payee (ordinal), then the protocol index (MD5). */
function compareRows(left: Transaction, right: Transaction): number {
  return (
    compareText(dateText(left.date), dateText(right.date)) ||
    compareText(left.amount, right.amount) ||
    compareText(left.payee, right.payee) ||
    left.index - right.index
  );
}

/**
 * Return a sorted copy of transaction rows in Tk order with `index` as the final key.
 *
 * @param rows The rows; not modified.
 * @returns The sorted copy.
 */
export function sortRows<T extends Transaction>(rows: readonly T[]): T[] {
  return [...rows].sort(compareRows);
}

/**
 * Return a sorted copy of pairs by bank date, Excel date, bank amount, then bank index
 * (the Tk `_m_refresh_lists` keys with the index tiebreak).
 *
 * @param pairs The pairs; not modified.
 * @returns The sorted copy.
 */
export function sortPairs(pairs: readonly PairRow[]): PairRow[] {
  return [...pairs].sort(
    (left, right) =>
      compareText(dateText(left.bank.date), dateText(right.bank.date)) ||
      compareText(dateText(left.excel.date), dateText(right.excel.date)) ||
      compareText(left.bank.amount, right.bank.amount) ||
      left.bank.index - right.bank.index,
  );
}

/**
 * Derive the three sorted lists from one list result: unmatched rows are rows whose
 * `index` is absent from `pairs[]` (MD6). A pair that names a missing row is skipped.
 *
 * @param list The `match.transactions.list` result.
 * @returns The unmatched bank rows, unmatched Excel rows, and pairs.
 */
export function deriveTransactionRows(list: TransactionList): TransactionRows {
  const bankByIndex = new Map(list.bank.map((row) => [row.index, row]));
  const excelByIndex = new Map(list.excel.map((row) => [row.index, row]));
  const pairedBank = new Set(list.pairs.map((pair) => pair.bank_index));
  const pairedExcel = new Set(list.pairs.map((pair) => pair.excel_index));
  const pairs = list.pairs.flatMap((pair) => {
    const bank = bankByIndex.get(pair.bank_index);
    const excel = excelByIndex.get(pair.excel_index);
    return bank === undefined || excel === undefined ? [] : [{ bank, excel }];
  });
  return {
    unmatchedBank: sortRows(
      list.bank.filter((row) => !pairedBank.has(row.index)),
    ),
    unmatchedExcel: sortRows(
      list.excel.filter((row) => !pairedExcel.has(row.index)),
    ),
    pairs: sortPairs(pairs),
  };
}

/** Table cells of a bank row: date, amount, payee. */
export function bankCells(row: BankTransaction): string[] {
  return [dateText(row.date), row.amount, row.payee];
}

/** Table cells of an Excel row: ID, date, amount, split count. */
export function excelCells(row: ExcelTransaction): string[] {
  return [row.txn_id, dateText(row.date), row.amount, String(row.split_count)];
}

/** Table cells of a pair: the bank cells, then the Excel cells. */
export function pairCells(pair: PairRow): string[] {
  return [...bankCells(pair.bank), ...excelCells(pair.excel)];
}

/** Details lines of a QIF row: date, amount, payee, category, memo. */
export function bankDetails(row: BankTransaction): string[] {
  return [
    `Date: ${dateText(row.date)}`,
    `Amount: ${row.amount}`,
    `Payee: ${row.payee}`,
    `Category: ${row.category}`,
    `Memo: ${row.memo}`,
  ];
}

/** Details lines of an Excel row, following the Tk Excel preview fields. */
export function excelDetails(row: ExcelTransaction): string[] {
  const first = row.splits.at(0);
  return [
    `TxnID: ${row.txn_id}`,
    `Date: ${dateText(row.date)}`,
    `Total Amount: ${row.amount}`,
    `Split Count: ${String(row.split_count)}`,
    `First Item: ${first?.memo ?? ""}`,
    `First Category: ${first?.category ?? ""}`,
    `Rationale: ${row.rationale}`,
  ];
}

/** Details lines of a pair: the Excel row, then the QIF row. */
export function pairDetails(pair: PairRow): string[] {
  return [
    "[Excel]",
    ...excelDetails(pair.excel),
    "[QIF]",
    ...bankDetails(pair.bank),
  ];
}

/** Remove the extension of the last path segment, for `/` and `\` separators. */
function stemPath(path: string): string {
  return path.replace(/\.[^./\\]*$/, "");
}

/** The default Output QIF path: `<stem>_updated.qif` beside the input (Tk parity). */
export function defaultOutputPath(inputPath: string): string {
  return `${stemPath(inputPath)}_updated.qif`;
}

/** The default normalized workbook path: `<stem>_normalized.xlsx` beside the workbook. */
export function defaultNormalizedPath(workbookPath: string): string {
  return `${stemPath(workbookPath)}_normalized.xlsx`;
}

/** A count field of a task result, or 0 when it is not a number. */
function countOf(value: unknown): number {
  return typeof value === "number" ? value : 0;
}

/**
 * Status lines of a completed load: counts, QIF parse statistics, and parse warnings.
 *
 * @param qif The `session.load_qif` result.
 * @param excel The `session.load_excel` result.
 * @returns The lines in display order.
 */
export function loadStatusLines(qif: TaskResult, excel: TaskResult): string[] {
  const lines = [
    `Loaded ${String(countOf(qif.transaction_count))} QIF transactions and ${String(countOf(excel.transaction_count))} Excel groups (${String(countOf(excel.row_count))} split rows).`,
  ];
  const stats = qif.stats;
  if (isJsonObject(stats)) {
    lines.push(
      `Parsed ${String(countOf(stats.transactions_parsed))} transactions from ${String(countOf(stats.lines_read))} lines; skipped ${String(countOf(stats.transactions_skipped))}.`,
    );
    const warnings: unknown = stats.errors;
    if (Array.isArray(warnings)) {
      for (const warning of warnings) {
        lines.push(String(warning));
      }
    }
  }
  return lines;
}

/** Status line of `match.transactions.run` (the Tk auto-match text). */
export function autoMatchStatusLine(result: TaskResult): string {
  return `Matched pairs: ${String(countOf(result.pair_count))} | Unmatched QIF: ${String(countOf(result.unmatched_bank_count))} | Unmatched Excel: ${String(countOf(result.unmatched_excel_count))}`;
}

/**
 * Status line of `session.save`: the written path and transaction count, followed by
 * ` Skipped N transfer transactions (left unchanged).` when `transfers_skipped` is a
 * number greater than 1, or ` Skipped 1 transfer transaction (left unchanged).` when it
 * is 1; a value of 0, `null`, a non-number, or an absent key adds nothing.
 */
export function saveStatusLine(result: TaskResult): string {
  const path = typeof result.output_path === "string" ? result.output_path : "";
  const written = result.transactions_written;
  const skipped = result.transfers_skipped;
  const base =
    typeof written === "number"
      ? `Wrote ${path} (${String(written)} transactions).`
      : `Wrote ${path}.`;
  if (typeof skipped !== "number" || skipped <= 0) {
    return base;
  }
  const noun = skipped === 1 ? "transfer transaction" : "transfer transactions";
  return `${base} Skipped ${String(skipped)} ${noun} (left unchanged).`;
}

/** Summary line of `match.categories.run`; totals are unmatched plus paired counts. */
export function categorySummaryLine(result: TaskResult): string {
  const pairs = countOf(result.pair_count);
  const qif = countOf(result.unmatched_qif_count) + pairs;
  const excel = countOf(result.unmatched_excel_count) + pairs;
  return `Found categories: QIF ${String(qif)}, Excel ${String(excel)}; pairs ${String(pairs)}.`;
}
