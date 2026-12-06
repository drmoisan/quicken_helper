import type {
  ReviewRow,
  ReviewRowsListResult,
} from "../../../../desktop/shared/protocol/v1-review";
import {
  initialReviewViewState,
  isRowsListResult,
  reviewReducer,
  UNREADABLE_LIST_ALERT,
  type ReviewViewState,
} from "../../../../desktop/renderer/review/reviewReducer";

/** Build a row with defaults; `overrides` replaces any field. */
function row(key: string, overrides: Partial<ReviewRow> = {}): ReviewRow {
  return {
    transaction_key: key,
    date: "2025-03-04",
    payee: "Example Store",
    amount: "-42.10",
    review_state: "pending",
    flag_reasons: [],
    splits: [],
    items: [],
    ...overrides,
  };
}

/** A state holding rows `txn-0001` and `txn-0002`. */
function listedState(): ReviewViewState {
  return reviewReducer(initialReviewViewState, {
    type: "listLoaded",
    result: {
      split_mode: "per_item",
      rows: [row("txn-0001"), row("txn-0002")],
    },
  });
}

describe("reviewReducer", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("starts with no rows, no split mode, and no alert", () => {
    // Arrange
    const state = initialReviewViewState;

    // Act
    const snapshot = {
      rows: state.rows,
      splitMode: state.splitMode,
      expanded: [...state.expanded],
      running: state.running,
      alert: state.alert,
    };

    // Assert
    expect(snapshot).toEqual({
      rows: [],
      splitMode: null,
      expanded: [],
      running: false,
      alert: null,
    });
  });

  it("replaces the rows and the split mode with a list result", () => {
    // Arrange
    const state = initialReviewViewState;

    // Act
    const next = reviewReducer(state, {
      type: "listLoaded",
      result: { split_mode: "per_item", rows: [row("txn-0001")] },
    });

    // Assert
    expect(next.rows.map((current) => current.transaction_key)).toEqual([
      "txn-0001",
    ]);
    expect(next.splitMode).toBe("per_item");
  });

  it("empties the list and sets the alert for a result without rows", () => {
    // Arrange
    const state = listedState();
    const malformed = { task_id: "t" };

    // Act
    const next = reviewReducer(state, {
      type: "listLoaded",
      result: malformed,
    });

    // Assert
    expect(next.rows).toEqual([]);
    expect(next.alert).toEqual(UNREADABLE_LIST_ALERT);
    expect(next.splitMode).toBe("per_item");
  });

  it("accepts only an object with a row array and a string split mode", () => {
    // Arrange
    const valid: ReviewRowsListResult = { split_mode: "per_item", rows: [] };
    const values: unknown[] = [
      valid,
      { split_mode: "per_item", rows: "x" },
      { rows: [] },
      null,
      [1],
    ];

    // Act
    const results = values.map((value) => isRowsListResult(value));

    // Assert
    expect(results).toEqual([true, false, false, false, false]);
  });

  it("replaces only the row with the same transaction key", () => {
    // Arrange
    const state = listedState();
    const approved = row("txn-0002", { review_state: "approved" });

    // Act
    const next = reviewReducer(state, { type: "rowUpdated", row: approved });

    // Assert
    expect(next.rows.map((current) => current.review_state)).toEqual([
      "pending",
      "approved",
    ]);
  });

  it("toggles a row open and closed by transaction key", () => {
    // Arrange
    const state = listedState();

    // Act
    const opened = reviewReducer(state, {
      type: "rowToggled",
      transactionKey: "txn-0001",
    });
    const closed = reviewReducer(opened, {
      type: "rowToggled",
      transactionKey: "txn-0001",
    });

    // Assert
    expect([...opened.expanded]).toEqual(["txn-0001"]);
    expect([...closed.expanded]).toEqual([]);
  });

  it("records the split mode and a status line", () => {
    // Arrange
    const state = initialReviewViewState;

    // Act
    const moded = reviewReducer(state, {
      type: "splitModeSet",
      splitMode: "per_category_tag",
    });
    const reported = reviewReducer(moded, {
      type: "statusReported",
      line: "Built 1, unchanged 0, flagged 0.",
    });

    // Assert
    expect(reported.splitMode).toBe("per_category_tag");
    expect(reported.statusLines).toEqual(["Built 1, unchanged 0, flagged 0."]);
  });

  it("sets running and clears the alert on start, and clears running on end", () => {
    // Arrange
    const state: ReviewViewState = {
      ...initialReviewViewState,
      alert: UNREADABLE_LIST_ALERT,
    };

    // Act
    const started = reviewReducer(state, { type: "taskStarted" });
    const ended = reviewReducer(started, { type: "taskEnded" });

    // Assert
    expect(started.running).toBe(true);
    expect(started.alert).toBeNull();
    expect(ended.running).toBe(false);
  });

  it("shows a cancellation as a status line without an alert", () => {
    // Arrange
    const state = initialReviewViewState;

    // Act
    const next = reviewReducer(state, {
      type: "failed",
      error: { code: -32006, message: "task_cancelled" },
    });

    // Assert
    expect(next.statusLines).toEqual(["Cancelled."]);
    expect(next.alert).toBeNull();
  });

  it("ignores -32005 while cancelling and alerts every other error", () => {
    // Arrange
    const state = initialReviewViewState;

    // Act
    const ignored = reviewReducer(state, {
      type: "failed",
      error: { code: -32005, message: "task_not_found" },
      cancelling: true,
    });
    const alerted = reviewReducer(state, {
      type: "failed",
      error: { code: -32003, message: "io_error" },
    });

    // Assert
    expect(ignored).toBe(state);
    expect(alerted.alert).toEqual({ severity: "error", text: "io_error" });
  });
});
