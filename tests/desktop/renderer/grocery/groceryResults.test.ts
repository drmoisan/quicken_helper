import {
  isDecimalString,
  readAnalysisFinished,
  readCorrection,
  readLists,
  readOverrideStatus,
  readReport,
  readTaskId,
} from "../../../../desktop/renderer/grocery/groceryResults";
import {
  CORRECTION,
  DISABLED_SUMMARY,
  LISTS,
  OVERRIDES,
  REPORT,
  SUMMARY,
  TRANSACTION_MISMATCH,
  TRANSACTION_OK,
} from "./groceryFixtures";

/** Return a deep copy of a JSON fixture, so a test can change one member. */
function copy(value: unknown): unknown {
  const parsed: unknown = JSON.parse(JSON.stringify(value));
  return parsed;
}

/** Return the report with one member of its first transaction replaced. */
function reportWithRow(change: Record<string, unknown>): unknown {
  return { ...REPORT, transactions: [{ ...TRANSACTION_OK, ...change }] };
}

/** Return the report with one member of the first item of its transaction replaced. */
function reportWithItem(change: Record<string, unknown>): unknown {
  const [first, ...rest] = TRANSACTION_OK.items;
  return reportWithRow({ items: [{ ...first, ...change }, ...rest] });
}

describe("isDecimalString", () => {
  it.each(["0", "21.82", "-4.09", "100", "0.5"])("accepts %s", (value) => {
    // Arrange / Act
    const accepted = isDecimalString(value);

    // Assert
    expect(accepted).toBe(true);
  });

  it.each([
    ["a number", 2.45],
    ["an empty string", ""],
    ["a lone sign", "-"],
    ["an exponent", "1e5"],
    ["a missing fraction", "1."],
    ["a missing integer part", ".5"],
    ["two points", "1.2.3"],
    ["a plus sign", "+1.00"],
    ["null", null],
  ])("rejects %s", (_label, value) => {
    // Arrange / Act
    const accepted = isDecimalString(value);

    // Assert
    expect(accepted).toBe(false);
  });
});

describe("readReport", () => {
  it("returns a well-formed report with every amount the string received", () => {
    // Arrange
    const received = copy({
      ...REPORT,
      transactions: [TRANSACTION_OK, TRANSACTION_MISMATCH],
    });

    // Act
    const report = readReport(received);

    // Assert
    expect(report).toEqual({
      ...REPORT,
      transactions: [TRANSACTION_OK, TRANSACTION_MISMATCH],
    });
    expect(report?.totals.premium).toBe("2.45");
    expect(typeof report?.transactions[0]?.necessary).toBe("string");
  });

  it.each([
    ["a value that is not an object", "report"],
    ["null", null],
    ["missing totals", { transactions: [] }],
    ["transactions that are not an array", { ...REPORT, transactions: {} }],
    [
      "a numeric total",
      { ...REPORT, totals: { ...REPORT.totals, premium: 2.45 } },
    ],
    [
      "a malformed subtotal",
      { ...REPORT, totals: { ...REPORT.totals, subtotal: "x" } },
    ],
    [
      "a malformed necessary total",
      { ...REPORT, totals: { ...REPORT.totals, necessary: "" } },
    ],
    [
      "a missing discretionary total",
      { ...REPORT, totals: { ...REPORT.totals, discretionary: undefined } },
    ],
    ["a row without a key", reportWithRow({ transaction_key: 1 })],
    ["a row without a date", reportWithRow({ date: null })],
    ["a row without a merchant", reportWithRow({ merchant: undefined })],
    ["a row with an unknown status", reportWithRow({ status: "pending" })],
    ["a row with a numeric bucket", reportWithRow({ necessary: 15.28 })],
    ["a row without items", reportWithRow({ items: "none" })],
    ["an item without a description", reportWithItem({ description: 4 })],
    [
      "an item with an unknown classification",
      reportWithItem({ classification: "luxury" }),
    ],
    ["an item with an unknown source tag", reportWithItem({ source_tag: "x" })],
    [
      "an item with an unknown baseline source",
      reportWithItem({ baseline_source: "guess" }),
    ],
    ["an item with flags that are not an array", reportWithItem({ flags: "" })],
    [
      "an item with a flag that is not a string",
      reportWithItem({ flags: [1] }),
    ],
  ])("returns null for %s", (_label, value) => {
    // Arrange / Act
    const report = readReport(value);

    // Assert
    expect(report).toBeNull();
  });
});

describe("readAnalysisFinished", () => {
  it("returns the completed and the disabled summary", () => {
    // Arrange / Act
    const completed = readAnalysisFinished(copy(SUMMARY));
    const disabled = readAnalysisFinished(copy(DISABLED_SUMMARY));

    // Assert
    expect(completed).toEqual(SUMMARY);
    expect(disabled).toEqual(DISABLED_SUMMARY);
  });

  it.each([
    ["an unknown status", { status: "running" }],
    ["a count that is a string", { items_analyzed: "2" }],
    ["a count that is a fraction", { transactions_analyzed: 1.5 }],
    ["a negative count", { flagged_count: -1 }],
    ["a missing count", { mismatch_count: undefined }],
  ])("returns null for %s", (_label, change) => {
    // Arrange / Act
    const summary = readAnalysisFinished({ ...SUMMARY, ...change });

    // Assert
    expect(summary).toBeNull();
  });
});

describe("readLists", () => {
  it("returns the well-formed lists", () => {
    // Arrange / Act
    const lists = readLists(copy(LISTS));

    // Assert
    expect(lists).toEqual(LISTS);
  });

  it.each([
    ["a version that is not a string", { version: 3 }],
    ["a necessary list that is not an array", { necessary: null }],
    ["an entry without a canonical name", { necessary: [{ aliases: [] }] }],
    [
      "an entry with an alias that is not a string",
      { discretionary: [{ canonical: "candy", aliases: [5] }] },
    ],
  ])("returns null for %s", (_label, change) => {
    // Arrange / Act
    const lists = readLists({ ...LISTS, ...change });

    // Assert
    expect(lists).toBeNull();
  });
});

describe("readCorrection", () => {
  it("returns the well-formed outcome", () => {
    // Arrange / Act
    const outcome = readCorrection(copy(CORRECTION));

    // Assert
    expect(outcome).toEqual(CORRECTION);
  });

  it.each([
    ["a version that is not a string", { version: null }],
    ["an applied flag that is not a boolean", { applied: "yes" }],
  ])("returns null for %s", (_label, change) => {
    // Arrange / Act
    const outcome = readCorrection({ ...CORRECTION, ...change });

    // Assert
    expect(outcome).toBeNull();
  });
});

describe("readOverrideStatus", () => {
  it("returns the well-formed status", () => {
    // Arrange / Act
    const status = readOverrideStatus(copy(OVERRIDES));

    // Assert
    expect(status).toEqual(OVERRIDES);
  });

  it.each([
    ["a path that is not a string", { path: 1 }],
    ["a present flag that is not a boolean", { present: "true" }],
    ["a valid flag that is not a boolean", { valid: 1 }],
    ["an entry count that is not a count", { entry_count: "2" }],
    ["errors that are not an array", { errors: "none" }],
  ])("returns null for %s", (_label, change) => {
    // Arrange / Act
    const status = readOverrideStatus({ ...OVERRIDES, ...change });

    // Assert
    expect(status).toBeNull();
  });
});

describe("readTaskId", () => {
  it("returns the task id, or null when the result has none", () => {
    // Arrange / Act
    const ids = [{ task_id: "task-1" }, { task_id: 1 }, null].map(readTaskId);

    // Assert
    expect(ids).toEqual(["task-1", null, null]);
  });
});
