import {
  AMAZON_EXPORT_FILTER,
  chooseAmazonExport,
  errorLocationLines,
  parseAmazonImportResult,
  summaryLines,
  type AmazonImportSummary,
} from "../../../../../desktop/renderer/orders/amazon/amazonImportApi";
import { createFakeMergeApi } from "../../merge/fakeMergeApi";
import {
  headerError,
  importResult,
  importResultLines,
  orderError,
  valueError,
} from "./amazonImportFixtures";

/**
 * Parse `result`, failing the test when it is unreadable.
 *
 * @param result The finished result.
 * @returns The summary.
 */
function parsed(
  result: Readonly<Record<string, unknown>>,
): AmazonImportSummary {
  const summary = parseAmazonImportResult(result);
  if (summary === null) {
    throw new Error("The result was expected to be readable.");
  }
  return summary;
}

describe("Amazon import API adapter", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("chooseAmazonExport opens a ZIP dialog and returns the first path", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.queueOpen(["exports/amazon-export.zip"]);

    // Act
    const path = await chooseAmazonExport(api);

    // Assert
    expect(path).toBe("exports/amazon-export.zip");
    expect(api.openCalls).toEqual([
      { filters: [{ name: "Amazon export", extensions: ["zip"] }] },
    ]);
    expect(AMAZON_EXPORT_FILTER).toEqual({
      name: "Amazon export",
      extensions: ["zip"],
    });
  });

  it("chooseAmazonExport returns null for a cancelled or empty dialog", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.queueOpen(null);
    api.queueOpen([]);

    // Act
    const cancelled = await chooseAmazonExport(api);
    const empty = await chooseAmazonExport(api);

    // Assert
    expect(cancelled).toBeNull();
    expect(empty).toBeNull();
  });

  it("summaryLines lists counts, sorted flags, ignored files, and unrecognized columns", () => {
    // Act
    const lines = summaryLines(parsed(importResult));

    // Assert
    expect(lines).toEqual(importResultLines);
  });

  it("summaryLines omits empty flag, ignored-file, and column lists", () => {
    // Arrange
    const result = {
      ...importResult,
      flags: {},
      ignored_files: [],
      unrecognized_columns: [],
    };

    // Act
    const lines = summaryLines(parsed(result));

    // Assert
    expect(lines).toEqual(importResultLines.slice(0, 8));
  });

  it.each([
    ["a missing count", { ...importResult, orders_imported: undefined }],
    ["a non-numeric count", { ...importResult, flagged_order_count: "8" }],
    ["a non-object flags value", { ...importResult, flags: [] }],
    ["a non-numeric flag count", { ...importResult, flags: { x: "1" } }],
    ["a non-array ignored_files", { ...importResult, ignored_files: "a.csv" }],
    [
      "a non-string unrecognized column",
      { ...importResult, unrecognized_columns: [1] },
    ],
  ])("parseAmazonImportResult returns null for %s", (_case, result) => {
    // Act
    const summary = parseAmazonImportResult(result);

    // Assert
    expect(summary).toBeNull();
  });

  it("errorLocationLines locates a value error by file, column, and row", () => {
    // Act
    const lines = errorLocationLines(valueError);

    // Assert
    expect(lines).toEqual([
      "File: Retail.OrderHistory.1.csv",
      "Column: Unit Price",
      "Row: 4",
    ]);
  });

  it("errorLocationLines lists the missing and unexpected columns of a header error", () => {
    // Act
    const lines = errorLocationLines(headerError);

    // Assert
    expect(lines).toEqual([
      "File: Retail.OrderHistory.1.csv",
      "Missing columns: Order ID, Unit Price",
      "Unexpected columns: Synthetic Total",
    ]);
  });

  it("errorLocationLines names the row and check of an order error", () => {
    // Act
    const lines = errorLocationLines(orderError);

    // Assert
    expect(lines).toEqual([
      "File: Retail.OrderHistory.1.csv",
      "Row: 2",
      "Check: positivity",
    ]);
  });

  it("errorLocationLines is empty without data or with empty column lists", () => {
    // Arrange
    const noData = { code: -32003, message: "io_error" };
    const emptyLists = {
      code: -32004,
      message: "input_parse_error",
      data: { missing_columns: [], unexpected_columns: "x", row: null },
    };

    // Act
    const lines = [
      ...errorLocationLines(noData),
      ...errorLocationLines(emptyLists),
    ];

    // Assert
    expect(lines).toEqual([]);
  });
});
