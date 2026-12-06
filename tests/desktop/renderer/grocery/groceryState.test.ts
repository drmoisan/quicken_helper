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
const STORAGE_ERROR = { code: -32002, message: "storage is not available" };
const REPORT_LOADED: GroceryAction = { type: "report_loaded", report: REPORT };
const OVERRIDES_LOADED: GroceryAction = {
  type: "overrides_loaded",
  overrides: OVERRIDES,
};
/** The view after the first ready status: both start-up reads are requested. */
const OPENED = groceryReducer(INITIAL_STATE, READY);
/** The view after both start-up reads were answered: the analysis start is requested. */
const STARTING = run(OPENED, REPORT_LOADED, OVERRIDES_LOADED);
const RUNNING = groceryReducer(STARTING, STARTED);

/** The three answers of the report read: a result, an error, and a busy answer. */
const REPORT_ANSWERS: readonly GroceryAction[] = [
  REPORT_LOADED,
  { type: "report_failed", error: STORAGE_ERROR },
  { type: "report_failed", error: BUSY },
];
/** The three answers of the override status read. */
const OVERRIDES_ANSWERS: readonly GroceryAction[] = [
  OVERRIDES_LOADED,
  { type: "overrides_failed", error: STORAGE_ERROR },
  { type: "overrides_failed", error: BUSY },
];
/** Every pair of one report answer and one override status answer, in both orders. */
const ANSWER_PAIRS: readonly (readonly [GroceryAction, GroceryAction])[] =
  REPORT_ANSWERS.flatMap((report) =>
    OVERRIDES_ANSWERS.flatMap(
      (overrides): (readonly [GroceryAction, GroceryAction])[] => [
        [report, overrides],
        [overrides, report],
      ],
    ),
  );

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
    expect(OPENED.phase).toBe("opening");
    expect(OPENED.analysisRequests).toBe(0);
    expect(OPENED.reportRequests).toBe(1);
    expect(OPENED.overridesRequests).toBe(1);
    expect(again.phase).toBe("opening");
    expect(again.reportRequests).toBe(1);
    expect(again.status).toBe("ready");
  });

  it("starts the analysis only after both start-up reads are answered", () => {
    // Arrange / Act
    const afterFirst = ANSWER_PAIRS.map(([first]) =>
      groceryReducer(OPENED, first),
    );
    const afterBoth = ANSWER_PAIRS.map(([first, second]) =>
      run(OPENED, first, second),
    );

    // Assert
    expect(ANSWER_PAIRS).toHaveLength(18);
    expect(afterFirst.map((state) => state.phase)).toEqual(
      ANSWER_PAIRS.map(() => "opening"),
    );
    expect(afterFirst.map((state) => state.analysisRequests)).toEqual(
      ANSWER_PAIRS.map(() => 0),
    );
    expect(afterBoth.map((state) => state.phase)).toEqual(
      ANSWER_PAIRS.map(() => "starting"),
    );
    expect(afterBoth.map((state) => state.analysisRequests)).toEqual(
      ANSWER_PAIRS.map(() => 1),
    );
  });

  it("a later report answer starts no second analysis", () => {
    // Arrange / Act
    const whileStarting = groceryReducer(STARTING, REPORT_LOADED);
    const whileRunning = run(
      RUNNING,
      { type: "report_failed", error: BUSY },
      OVERRIDES_LOADED,
    );

    // Assert
    expect(whileStarting.phase).toBe("starting");
    expect(whileStarting.analysisRequests).toBe(1);
    expect(whileRunning.phase).toBe("running");
    expect(whileRunning.analysisRequests).toBe(1);
  });

  it("waits after a busy analysis start and starts again when a task ends", () => {
    // Arrange
    const waiting = groceryReducer(STARTING, {
      type: "analysis_rejected",
      error: BUSY,
    });

    // Act
    const restarted = groceryReducer(waiting, finished("task-9", "succeeded"));
    const running = groceryReducer(restarted, STARTED);

    // Assert
    expect(waiting.phase).toBe("waiting");
    expect(waiting.errorText).toBeNull();
    expect(waiting.analysisRequests).toBe(1);
    expect(restarted.phase).toBe("starting");
    expect(restarted.analysisRequests).toBe(2);
    expect(restarted.reportRequests).toBe(1);
    expect(running.phase).toBe("running");
  });

  it("replays a buffered task end into the waiting phase", () => {
    // Arrange / Act
    const restarted = run(STARTING, finished("task-9", "succeeded"), {
      type: "analysis_rejected",
      error: BUSY,
    });

    // Assert
    expect(restarted.phase).toBe("starting");
    expect(restarted.buffered).toEqual([]);
    expect(restarted.analysisRequests).toBe(2);
    expect(restarted.errorText).toBeNull();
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
      STARTING,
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
    const rejected: GroceryAction = {
      type: "analysis_rejected",
      error: STORAGE_ERROR,
    };

    // Act
    const failed = groceryReducer(STARTING, rejected);
    const lateRejection = groceryReducer(RUNNING, rejected);
    const lateStart = groceryReducer(failed, STARTED);

    // Assert
    expect(failed.phase).toBe("failed");
    expect(failed.errorText).toBe("storage is not available");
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
