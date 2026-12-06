import type { FileFilter } from "../../../shared/ipc/bridge-api";
import { isJsonObject } from "../../../shared/protocol/json-rpc";
import type { TaskError } from "../../../shared/protocol/v1-methods";
import type { MergeApi } from "../../merge/mergeApi";
import type { TaskResult } from "../../merge/rowFormat";

/** The file filter of the export selection dialog; the panel selects a ZIP only (PD-3). */
export const AMAZON_EXPORT_FILTER: FileFilter = {
  name: "Amazon export",
  extensions: ["zip"],
};

/** One labelled count of the import result. */
export interface AmazonImportCount {
  readonly label: string;
  readonly value: number;
}

/** The import result of `orders.amazon.import`, in display form. */
export interface AmazonImportSummary {
  /** The counts, in the order of the finished-result schema. */
  readonly counts: readonly AmazonImportCount[];
  /** The number of orders per flag token, sorted by token. */
  readonly flags: readonly AmazonImportCount[];
  readonly ignoredFiles: readonly string[];
  readonly unrecognizedColumns: readonly string[];
}

// The finished-result count fields and their display labels, in schema order.
const countFields: readonly (readonly [string, string])[] = [
  ["orders_imported", "Orders imported"],
  ["items_imported", "Items imported"],
  ["charges_imported", "Charges imported"],
  ["skipped_before_start_count", "Orders before the sync start date"],
  ["cancelled_row_count", "Cancelled rows excluded"],
  ["orphan_refund_count", "Return or refund rows without an order"],
  ["skipped_non_usd_count", "Non-USD orders skipped"],
  ["flagged_order_count", "Orders flagged for review"],
];

/**
 * Show the open-file dialog for an Amazon export ZIP.
 *
 * @param api The port.
 * @returns The chosen path, or null when the dialog was cancelled or chose nothing.
 */
export async function chooseAmazonExport(
  api: MergeApi,
): Promise<string | null> {
  const paths = await api.openFile({ filters: [AMAZON_EXPORT_FILTER] });
  return paths?.at(0) ?? null;
}

/**
 * Return `value` as a string list, or null when it is not an array of strings.
 *
 * @param value The candidate value.
 * @returns The strings, or null.
 */
function stringList(value: unknown): readonly string[] | null {
  if (!Array.isArray(value)) {
    return null;
  }
  const strings = value.filter(
    (item): item is string => typeof item === "string",
  );
  return strings.length === value.length ? strings : null;
}

/**
 * Return the per-flag counts of the result's `flags` object, sorted by flag token.
 *
 * @param value The `flags` value.
 * @returns The flag counts, or null when the value is not an object of numbers.
 */
function flagCounts(value: unknown): readonly AmazonImportCount[] | null {
  if (!isJsonObject(value)) {
    return null;
  }
  const flags: AmazonImportCount[] = [];
  // Every flag value must be a count; one other value makes the result unreadable.
  for (const [label, count] of Object.entries(value)) {
    if (typeof count !== "number") {
      return null;
    }
    flags.push({ label, value: count });
  }
  return flags.sort((left, right) => left.label.localeCompare(right.label));
}

/**
 * Read the finished result of `orders.amazon.import`.
 *
 * @param result The `task.finished` result.
 * @returns The summary, or null when a field is missing or has the wrong type.
 */
export function parseAmazonImportResult(
  result: TaskResult,
): AmazonImportSummary | null {
  const fields = new Map(Object.entries(result));
  const counts: AmazonImportCount[] = [];
  // Read the counts in schema order; a missing or non-numeric count stops the read.
  for (const [field, label] of countFields) {
    const value = fields.get(field);
    if (typeof value !== "number") {
      return null;
    }
    counts.push({ label, value });
  }
  const flags = flagCounts(result.flags);
  const ignoredFiles = stringList(result.ignored_files);
  const unrecognizedColumns = stringList(result.unrecognized_columns);
  if (flags === null || ignoredFiles === null || unrecognizedColumns === null) {
    return null;
  }
  return { counts, flags, ignoredFiles, unrecognizedColumns };
}

/**
 * Return the display lines of an import summary: one line per count, one per flag, and
 * the ignored files and unrecognized columns when there are any.
 *
 * @param summary The import summary.
 * @returns The lines.
 */
export function summaryLines(summary: AmazonImportSummary): string[] {
  const lines = summary.counts.map(
    (count) => `${count.label}: ${String(count.value)}`,
  );
  for (const flag of summary.flags) {
    lines.push(`Flag ${flag.label}: ${String(flag.value)}`);
  }
  if (summary.ignoredFiles.length > 0) {
    lines.push(`Ignored files: ${summary.ignoredFiles.join(", ")}`);
  }
  if (summary.unrecognizedColumns.length > 0) {
    lines.push(
      `Unrecognized columns: ${summary.unrecognizedColumns.join(", ")}`,
    );
  }
  return lines;
}

// The location fields of a -32004 error's data that hold one value, with their labels.
const locationFields: readonly (readonly [string, string])[] = [
  ["file", "File"],
  ["column", "Column"],
  ["row", "Row"],
  ["check", "Check"],
];

// The location fields of a -32004 error's data that hold a list of column names.
const columnListFields: readonly (readonly [string, string])[] = [
  ["missing_columns", "Missing columns"],
  ["unexpected_columns", "Unexpected columns"],
];

/**
 * Return the lines that locate an export error: file, column, row, check, and the
 * missing and unexpected columns, each only when the error data carries it.
 *
 * @param error The task error.
 * @returns The location lines; empty when the error carries no location.
 */
export function errorLocationLines(error: TaskError): string[] {
  const data = error.data;
  if (!isJsonObject(data)) {
    return [];
  }
  const fields = new Map(Object.entries(data));
  const lines: string[] = [];
  // A scalar location field is shown when it is a string or a number.
  for (const [field, label] of locationFields) {
    const value = fields.get(field);
    if (typeof value === "string" || typeof value === "number") {
      lines.push(`${label}: ${String(value)}`);
    }
  }
  // A column list is shown when it holds at least one name.
  for (const [field, label] of columnListFields) {
    const names = stringList(fields.get(field));
    if (names !== null && names.length > 0) {
      lines.push(`${label}: ${names.join(", ")}`);
    }
  }
  return lines;
}
