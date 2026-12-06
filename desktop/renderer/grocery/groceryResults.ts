import type {
  GroceryAnalysisFinishedResult,
  GroceryBuckets,
  GroceryCorrectResult,
  GroceryListEntry,
  GroceryListsResult,
  GroceryOverridesResult,
  GroceryReportItem,
  GroceryReportResult,
  GroceryReportTransaction,
} from "../../shared/protocol/v1-grocery";

// Validation of the five grocery results. Each reader returns the typed result, or null
// when a member is missing or has another type. An amount is validated as a decimal
// string and is returned as the same string; no reader converts an amount to a number.

const CLASSIFICATIONS = ["necessary", "discretionary"] as const;
const SOURCE_TAGS = ["List", "Judgment"] as const;
const BASELINE_SOURCES = ["override", "bls", "estimated"] as const;
const ROW_STATUSES = ["ok", "mismatch"] as const;
const ANALYSIS_STATUSES = ["completed", "disabled"] as const;
const DIGITS = /^\d+$/;

/** Return the member `key` of `value`, or undefined when `value` is not an object. */
function member(value: unknown, key: string): unknown {
  return typeof value === "object" && value !== null
    ? Reflect.get(value, key)
    : undefined;
}

/** Return true when `value` is a string. */
function isString(value: unknown): value is string {
  return typeof value === "string";
}

/** Return true when `value` is a boolean. */
function isBoolean(value: unknown): value is boolean {
  return typeof value === "boolean";
}

/** Return true when `value` is an integer that is not negative. */
function isCount(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

/**
 * Return true when `value` is a decimal string of the protocol: an optional minus sign,
 * digits, and an optional fraction of digits.
 *
 * @param value The value to test.
 * @returns Whether the value is a decimal string. The string is not converted.
 */
export function isDecimalString(value: unknown): value is string {
  if (!isString(value)) {
    return false;
  }
  const parts = (value.startsWith("-") ? value.slice(1) : value).split(".");
  return parts.length <= 2 && parts.every((part) => DIGITS.test(part));
}

/** Return true when `value` is one of the string literals of `values`. */
function isOneOf<T extends string>(
  values: readonly T[],
  value: unknown,
): value is T {
  return values.some((candidate) => candidate === value);
}

/** Read every element of an array with `read`; null when one element is malformed. */
function readArray<T>(
  value: unknown,
  read: (element: unknown) => T | null,
): T[] | null {
  if (!Array.isArray(value)) {
    return null;
  }
  const elements: T[] = [];
  // Stop at the first malformed element: one bad element rejects the whole array.
  for (const element of value) {
    const parsed = read(element);
    if (parsed === null) {
      return null;
    }
    elements.push(parsed);
  }
  return elements;
}

/** Read a string element; null for any other type. */
function readString(value: unknown): string | null {
  return isString(value) ? value : null;
}

/** Read the four bucket amounts of `value` as decimal strings. */
function readBuckets(value: unknown): GroceryBuckets | null {
  const subtotal = member(value, "subtotal");
  const necessary = member(value, "necessary");
  const premium = member(value, "premium");
  const discretionary = member(value, "discretionary");
  return isDecimalString(subtotal) &&
    isDecimalString(necessary) &&
    isDecimalString(premium) &&
    isDecimalString(discretionary)
    ? { subtotal, necessary, premium, discretionary }
    : null;
}

/** Read one analyzed item of a report transaction. */
function readItem(value: unknown): GroceryReportItem | null {
  const description = member(value, "description");
  const classification = member(value, "classification");
  const sourceTag = member(value, "source_tag");
  const baselineSource = member(value, "baseline_source");
  const flags = readArray(member(value, "flags"), readString);
  if (
    !isString(description) ||
    !isOneOf(CLASSIFICATIONS, classification) ||
    !isOneOf(SOURCE_TAGS, sourceTag) ||
    flags === null
  ) {
    return null;
  }
  if (baselineSource !== null && !isOneOf(BASELINE_SOURCES, baselineSource)) {
    return null;
  }
  return {
    description,
    classification,
    source_tag: sourceTag,
    baseline_source: baselineSource,
    flags,
  };
}

/** Read one transaction row of the report. */
function readTransaction(value: unknown): GroceryReportTransaction | null {
  const transactionKey = member(value, "transaction_key");
  const date = member(value, "date");
  const merchant = member(value, "merchant");
  const status = member(value, "status");
  const buckets = readBuckets(value);
  const items = readArray(member(value, "items"), readItem);
  return isString(transactionKey) &&
    isString(date) &&
    isString(merchant) &&
    isOneOf(ROW_STATUSES, status) &&
    buckets !== null &&
    items !== null
    ? {
        transaction_key: transactionKey,
        date,
        merchant,
        ...buckets,
        status,
        items,
      }
    : null;
}

/**
 * Validate the result of `grocery.report.get`.
 *
 * @param value The unvalidated result.
 * @returns The report with every amount a string, or null when it is malformed.
 */
export function readReport(value: unknown): GroceryReportResult | null {
  const totals = readBuckets(member(value, "totals"));
  const transactions = readArray(
    member(value, "transactions"),
    readTransaction,
  );
  return totals !== null && transactions !== null
    ? { totals, transactions }
    : null;
}

/**
 * Validate the `task.finished` result of `grocery.analysis.run`.
 *
 * @param value The unvalidated result.
 * @returns The analysis summary, or null when it is malformed.
 */
export function readAnalysisFinished(
  value: unknown,
): GroceryAnalysisFinishedResult | null {
  const status = member(value, "status");
  const itemsAnalyzed = member(value, "items_analyzed");
  const transactionsAnalyzed = member(value, "transactions_analyzed");
  const flaggedCount = member(value, "flagged_count");
  const mismatchCount = member(value, "mismatch_count");
  return isOneOf(ANALYSIS_STATUSES, status) &&
    isCount(itemsAnalyzed) &&
    isCount(transactionsAnalyzed) &&
    isCount(flaggedCount) &&
    isCount(mismatchCount)
    ? {
        status,
        items_analyzed: itemsAnalyzed,
        transactions_analyzed: transactionsAnalyzed,
        flagged_count: flaggedCount,
        mismatch_count: mismatchCount,
      }
    : null;
}

/** Read one canonical list entry with its aliases. */
function readListEntry(value: unknown): GroceryListEntry | null {
  const canonical = member(value, "canonical");
  const aliases = readArray(member(value, "aliases"), readString);
  return isString(canonical) && aliases !== null
    ? { canonical, aliases }
    : null;
}

/**
 * Validate the result of `grocery.lists.get`.
 *
 * @param value The unvalidated result.
 * @returns The two lists and their version, or null when the result is malformed.
 */
export function readLists(value: unknown): GroceryListsResult | null {
  const version = member(value, "version");
  const necessary = readArray(member(value, "necessary"), readListEntry);
  const discretionary = readArray(
    member(value, "discretionary"),
    readListEntry,
  );
  return isString(version) && necessary !== null && discretionary !== null
    ? { version, necessary, discretionary }
    : null;
}

/**
 * Validate the result of `grocery.lists.correct`.
 *
 * @param value The unvalidated result.
 * @returns The correction outcome, or null when the result is malformed.
 */
export function readCorrection(value: unknown): GroceryCorrectResult | null {
  const version = member(value, "version");
  const applied = member(value, "applied");
  return isString(version) && isBoolean(applied) ? { version, applied } : null;
}

/**
 * Validate the result of `grocery.overrides.status`.
 *
 * @param value The unvalidated result.
 * @returns The override table status, or null when the result is malformed.
 */
export function readOverrideStatus(
  value: unknown,
): GroceryOverridesResult | null {
  const path = member(value, "path");
  const present = member(value, "present");
  const valid = member(value, "valid");
  const entryCount = member(value, "entry_count");
  const errors = readArray(member(value, "errors"), readString);
  return isString(path) &&
    isBoolean(present) &&
    isBoolean(valid) &&
    isCount(entryCount) &&
    errors !== null
    ? { path, present, valid, entry_count: entryCount, errors }
    : null;
}

/**
 * Return the task id of a task reference.
 *
 * @param value The unvalidated result of a long-running method.
 * @returns The task id, or null when the result has none.
 */
export function readTaskId(value: unknown): string | null {
  return readString(member(value, "task_id"));
}
