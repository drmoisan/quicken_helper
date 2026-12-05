import type { GroceryTaskFinished } from "../../../../desktop/renderer/grocery/groceryApi";
import {
  ANALYSIS_FAILED_TEXT,
  BUSY_TEXT,
  CORRECTION_APPLIED_TEXT,
  CORRECTION_UNCHANGED_TEXT,
  describeError,
  FATAL_TEXT,
  groceryReducer,
  INITIAL_STATE,
  MALFORMED_ANALYSIS_TEXT,
  REQUEST_FAILED_TEXT,
  type GroceryAction,
  type GroceryState,
} from "../../../../desktop/renderer/grocery/groceryState";
import {
  CORRECTION,
  DISABLED_SUMMARY,
  OVERRIDES,
  REPORT,
  SUMMARY,
} from "./groceryFixtures";

/** Apply the actions in order, starting from `state`. */
function run(state: GroceryState, ...actions: GroceryAction[]): GroceryState {
  return actions.reduce(groceryReducer, state);
}

/** A `task_finished` action. */
function finished(
  taskId: string,
  outcome: GroceryTaskFinished["outcome"],
  detail: Partial<GroceryTaskFinished> = {},
): GroceryAction {
  return { type: "task_finished", finished: { taskId, outcome, ...detail } };
}

const READY: GroceryAction = { type: "status_changed", status: "ready" };
const STARTED: GroceryAction = { type: "analysis_started", taskId: "task-1" };
const BUSY = { code: -32007, message: "busy" };
const OPENED = groceryReducer(INITIAL_STATE, READY);
const RUNNING = groceryReducer(OPENED, STARTED);

describe("groceryReducer analysis start and finish", () => {
  it("opens once on the first ready status", () => {
    // Arrange / Act
    const again = run(
      OPENED,
      { type: "status_changed", status: "starting" },
      READY,
    );

    // Assert
    expect(INITIAL_STATE.analysisRequests).toBe(0);
    expect(OPENED.phase).toBe("starting");
    expect(OPENED.analysisRequests).toBe(1);
    expect(OPENED.reportRequests).toBe(1);
    expect(OPENED.overridesRequests).toBe(1);
    expect(again.analysisRequests).toBe(1);
    expect(again.status).toBe("ready");
  });

  it("runs the started task and completes with its summary", () => {
    // Arrange / Act
    const done = groceryReducer(
      RUNNING,
      finished("task-1", "succeeded", { result: SUMMARY }),
    );

    // Assert
    expect(RUNNING.phase).toBe("running");
    expect(RUNNING.taskId).toBe("task-1");
    expect(done.phase).toBe("completed");
    expect(done.taskId).toBeNull();
    expect(done.summary).toEqual(SUMMARY);
    expect(done.reportRequests).toBe(2);
    expect(done.overridesRequests).toBe(1);
  });

  it("ends as disabled without a further report request", () => {
    // Arrange / Act
    const done = groceryReducer(
      RUNNING,
      finished("task-1", "succeeded", { result: DISABLED_SUMMARY }),
    );

    // Assert
    expect(done.phase).toBe("disabled");
    expect(done.summary).toEqual(DISABLED_SUMMARY);
    expect(done.reportRequests).toBe(1);
  });

  it.each([
    [
      "the error message",
      { error: { code: -32603, message: "storage" } },
      "storage",
    ],
    [
      "the generic text for an empty message",
      { error: { code: -32603, message: "" } },
      ANALYSIS_FAILED_TEXT,
    ],
    ["the generic text without an error", {}, ANALYSIS_FAILED_TEXT],
  ])("fails with %s", (_label, detail, expected) => {
    // Arrange / Act
    const done = groceryReducer(RUNNING, finished("task-1", "failed", detail));

    // Assert
    expect(done.phase).toBe("failed");
    expect(done.errorText).toBe(expected);
    expect(done.reportRequests).toBe(1);
  });

  it("fails with the malformed text for an unreadable summary", () => {
    // Arrange / Act
    const done = groceryReducer(
      RUNNING,
      finished("task-1", "succeeded", { result: { status: "completed" } }),
    );

    // Assert
    expect(done.phase).toBe("failed");
    expect(done.errorText).toBe(MALFORMED_ANALYSIS_TEXT);
    expect(done.summary).toBeNull();
  });

  it("replays a task end that arrived before the task id", () => {
    // Arrange / Act
    const done = run(
      OPENED,
      finished("task-1", "succeeded", { result: SUMMARY }),
      STARTED,
    );

    // Assert
    expect(done.phase).toBe("completed");
    expect(done.buffered).toEqual([]);
    expect(done.reportRequests).toBe(2);
  });

  it("fails when the request is rejected and ignores a late response", () => {
    // Arrange
    const rejected: GroceryAction = { type: "analysis_rejected", error: BUSY };

    // Act
    const failed = groceryReducer(OPENED, rejected);
    const lateRejection = groceryReducer(RUNNING, rejected);
    const lateStart = groceryReducer(failed, STARTED);

    // Assert
    expect(failed.phase).toBe("failed");
    expect(failed.errorText).toBe(BUSY_TEXT);
    expect(lateRejection).toBe(RUNNING);
    expect(lateStart).toBe(failed);
  });

  it("fails a running analysis on a fatal status and keeps another phase", () => {
    // Arrange
    const fatal: GroceryAction = { type: "status_changed", status: "fatal" };

    // Act
    const failed = groceryReducer(RUNNING, fatal);
    const beforeOpen = groceryReducer(INITIAL_STATE, fatal);

    // Assert
    expect(failed.phase).toBe("failed");
    expect(failed.errorText).toBe(FATAL_TEXT);
    expect(beforeOpen.phase).toBe("idle");
    expect(beforeOpen.status).toBe("fatal");
  });
});

describe("groceryReducer report and override status", () => {
  it("stores a loaded report", () => {
    // Arrange / Act
    const next = groceryReducer(RUNNING, {
      type: "report_loaded",
      report: REPORT,
    });

    // Assert
    expect(next.report).toBe(REPORT);
  });

  it("retries grocery.report.get after the running task finishes on -32007", () => {
    // Arrange
    const waiting = groceryReducer(RUNNING, {
      type: "report_failed",
      error: BUSY,
    });

    // Act
    const afterOtherTask = groceryReducer(
      waiting,
      finished("task-9", "succeeded"),
    );
    const afterOwnTask = groceryReducer(
      waiting,
      finished("task-1", "succeeded", { result: SUMMARY }),
    );

    // Assert
    expect(waiting.reportWaiting).toBe(true);
    expect(waiting.errorText).toBeNull();
    expect(waiting.reportRequests).toBe(1);
    expect(afterOtherTask.reportWaiting).toBe(false);
    expect(afterOtherTask.reportRequests).toBe(2);
    expect(afterOtherTask.phase).toBe("running");
    expect(afterOwnTask.reportWaiting).toBe(false);
    expect(afterOwnTask.reportRequests).toBe(2);
  });

  it("shows another report error and sends no retry", () => {
    // Arrange
    const error = { code: -32002, message: "storage is not available" };

    // Act
    const next = run(
      RUNNING,
      { type: "report_failed", error },
      finished("task-9", "succeeded"),
    );

    // Assert
    expect(next.errorText).toBe("storage is not available");
    expect(next.reportRequests).toBe(1);
  });

  it("stores the override status and retries it after a busy answer", () => {
    // Arrange
    const waiting = groceryReducer(RUNNING, {
      type: "overrides_failed",
      error: BUSY,
    });

    // Act
    const released = groceryReducer(waiting, finished("task-1", "cancelled"));
    const loaded = groceryReducer(released, {
      type: "overrides_loaded",
      overrides: OVERRIDES,
    });
    const failed = groceryReducer(RUNNING, {
      type: "overrides_failed",
      error: { code: -32003, message: "" },
    });

    // Assert
    expect(waiting.overridesWaiting).toBe(true);
    expect(released.overridesWaiting).toBe(false);
    expect(released.overridesRequests).toBe(2);
    expect(loaded.overrides).toBe(OVERRIDES);
    expect(failed.errorText).toBe(REQUEST_FAILED_TEXT);
    expect(failed.overridesWaiting).toBe(false);
  });
});

describe("groceryReducer corrections", () => {
  it("tracks a submitted correction and reports that it was saved", () => {
    // Arrange
    const submitted = groceryReducer(RUNNING, {
      type: "correction_submitted",
      description: "Seasonal Snack Mix",
    });

    // Act
    const applied = groceryReducer(submitted, {
      type: "correction_done",
      outcome: CORRECTION,
    });
    const unchanged = groceryReducer(submitted, {
      type: "correction_done",
      outcome: { ...CORRECTION, applied: false },
    });

    // Assert
    expect(submitted.correcting).toBe("Seasonal Snack Mix");
    expect(applied.correcting).toBeNull();
    expect(applied.notice).toBe(CORRECTION_APPLIED_TEXT);
    expect(unchanged.notice).toBe(CORRECTION_UNCHANGED_TEXT);
  });

  it("shows the error of a failed correction", () => {
    // Arrange
    const submitted = groceryReducer(RUNNING, {
      type: "correction_submitted",
      description: "Seasonal Snack Mix",
    });

    // Act
    const failed = groceryReducer(submitted, {
      type: "correction_failed",
      error: BUSY,
    });

    // Assert
    expect(failed.correcting).toBeNull();
    expect(failed.errorText).toBe(BUSY_TEXT);
    expect(failed.notice).toBeNull();
  });
});

describe("describeError", () => {
  it("returns the busy text, the message, or the generic text", () => {
    // Arrange
    const errors = [
      BUSY,
      { code: -32602, message: "description must not be empty" },
      { code: -32603, message: "" },
    ];

    // Act
    const texts = errors.map(describeError);

    // Assert
    expect(texts).toEqual([
      BUSY_TEXT,
      "description must not be empty",
      REQUEST_FAILED_TEXT,
    ]);
  });
});
