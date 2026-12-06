import { parseAmazonImportResult } from "../../../../../desktop/renderer/orders/amazon/amazonImportApi";
import {
  PARTIAL_IMPORT_NOTE,
  UNREADABLE_RESULT_TEXT,
  amazonImportReducer,
  initialAmazonImportState,
  type AmazonImportState,
} from "../../../../../desktop/renderer/orders/amazon/amazonImportState";
import {
  cancelledError,
  importResult,
  importResultLines,
  valueError,
} from "./amazonImportFixtures";

const shownState: AmazonImportState = {
  statusLines: ["Orders imported: 1"],
  alert: { severity: "error", text: "earlier" },
};

describe("amazonImportReducer", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("started clears the lines and the alert", () => {
    // Act
    const next = amazonImportReducer(shownState, { type: "started" });

    // Assert
    expect(next).toEqual(initialAmazonImportState);
  });

  it("succeeded shows the summary lines and no alert", () => {
    // Arrange
    const summary = parseAmazonImportResult(importResult);
    if (summary === null) {
      throw new Error("The fixture result was expected to be readable.");
    }

    // Act
    const next = amazonImportReducer(shownState, {
      type: "succeeded",
      summary,
    });

    // Assert
    expect(next).toEqual({ statusLines: importResultLines, alert: null });
  });

  it("unreadableResult shows an error alert", () => {
    // Act
    const next = amazonImportReducer(shownState, { type: "unreadableResult" });

    // Assert
    expect(next).toEqual({
      statusLines: [],
      alert: { severity: "error", text: UNREADABLE_RESULT_TEXT },
    });
  });

  it("failed shows the error, its location, and the partial-import note", () => {
    // Act
    const next = amazonImportReducer(initialAmazonImportState, {
      type: "failed",
      error: valueError,
    });

    // Assert
    expect(next.statusLines).toEqual([
      "File: Retail.OrderHistory.1.csv",
      "Column: Unit Price",
      "Row: 4",
      PARTIAL_IMPORT_NOTE,
    ]);
    expect(next.alert).toEqual({
      severity: "error",
      text: "input_parse_error: Retail.OrderHistory.1.csv: column Unit Price, row 4: not an amount",
    });
  });

  it("failed for a cancelled task shows Cancelled. and the partial-import note", () => {
    // Act
    const next = amazonImportReducer(initialAmazonImportState, {
      type: "failed",
      error: cancelledError,
    });

    // Assert
    expect(next).toEqual({
      statusLines: [PARTIAL_IMPORT_NOTE],
      alert: { severity: "info", text: "Cancelled." },
    });
  });

  it("cancelFailed shows the cancel error and keeps the lines", () => {
    // Act
    const next = amazonImportReducer(shownState, {
      type: "cancelFailed",
      error: { code: -32603, message: "internal error" },
    });

    // Assert
    expect(next).toEqual({
      statusLines: shownState.statusLines,
      alert: {
        severity: "error",
        text: "Internal error (code -32603): internal error",
      },
    });
  });

  it("the partial-import note states that saved orders remain and a re-import completes", () => {
    // Assert
    expect(PARTIAL_IMPORT_NOTE).toBe(
      "Orders already saved remain saved. Importing the same export again completes the import.",
    );
  });
});
