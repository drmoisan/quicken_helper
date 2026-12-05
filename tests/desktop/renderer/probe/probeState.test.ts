import type { ProbeNotification } from "../../../../desktop/renderer/probe/probeApi";
import {
  BUSY_TEXT,
  COULD_NOT_START_TEXT,
  describeRequestError,
  describeStatus,
  FAILED_TEXT,
  FATAL_TEXT,
  INITIAL_STATE,
  isActive,
  MALFORMED_TEXT,
  probeReducer,
  QDX_REQUIRED_TEXT,
  STARTING_TEXT,
  type ProbeAction,
  type ProbeState,
} from "../../../../desktop/renderer/probe/probeState";
import { progress, RESULT_WITHOUT_OUTPUT, succeeded } from "./fakeProbeApi";

/** A ready state with a QDX path typed. */
const READY: ProbeState = {
  ...INITIAL_STATE,
  status: "ready",
  form: { ...INITIAL_STATE.form, qdxPath: "in.qdx" },
};

/** Apply the actions in order, starting from `state`. */
function run(state: ProbeState, ...actions: ProbeAction[]): ProbeState {
  return actions.reduce(probeReducer, state);
}

/** A finished notification with an outcome and an optional error message. */
function finished(
  taskId: string,
  outcome: "failed" | "cancelled",
  message?: string,
): ProbeAction {
  const notification: ProbeNotification = {
    kind: "finished",
    taskId,
    outcome,
    ...(message === undefined ? {} : { error: { code: -32603, message } }),
  };
  return { type: "finished", notification };
}

const SUBMIT: ProbeAction = { type: "submit" };
const STARTED: ProbeAction = { type: "started", taskId: "t1" };
const RUNNING = run(READY, SUBMIT, STARTED);

describe("probeReducer submit and edit", () => {
  it("enters starting for a typed QDX path and clears the previous run", () => {
    // Arrange
    const previous: ProbeState = {
      ...READY,
      phase: "succeeded",
      result: RESULT_WITHOUT_OUTPUT,
      errorText: "old",
    };

    // Act
    const next = probeReducer(previous, SUBMIT);

    // Assert
    expect(next.phase).toBe("starting");
    expect(next.result).toBeNull();
    expect(next.errorText).toBeNull();
  });

  it("shows the required message for a blank QDX path and stays idle", () => {
    // Arrange
    const state: ProbeState = { ...INITIAL_STATE, status: "ready" };

    // Act
    const next = probeReducer(state, SUBMIT);

    // Assert
    expect(next.phase).toBe("idle");
    expect(next.errorText).toBe(QDX_REQUIRED_TEXT);
  });

  it("ignores submit while active or while the service is not ready", () => {
    // Arrange
    const notReady: ProbeState = { ...READY, status: "starting" };

    // Act
    const whileActive = probeReducer(RUNNING, SUBMIT);
    const whileNotReady = probeReducer(notReady, SUBMIT);

    // Assert
    expect(whileActive).toBe(RUNNING);
    expect(whileNotReady).toBe(notReady);
  });

  it("applies an edit when idle and ignores it while active", () => {
    // Arrange
    const edit: ProbeAction = { type: "edit", patch: { outPath: "C:\\out" } };

    // Act
    const edited = probeReducer(READY, edit);
    const ignored = probeReducer(RUNNING, edit);

    // Assert
    expect(edited.form).toEqual({
      qdxPath: "in.qdx",
      dataModelPath: "",
      outPath: "C:\\out",
    });
    expect(ignored).toBe(RUNNING);
  });
});

describe("probeReducer task notifications", () => {
  it("records progress of the running task and ignores another task", () => {
    // Arrange
    const own = progress("t1", 0.5, "Reading");
    const other = progress("t2", 0.9, "Other");

    // Act
    const next = run(
      RUNNING,
      { type: "progress", notification: other },
      { type: "progress", notification: own },
    );

    // Assert
    expect(next.fraction).toBe(0.5);
    expect(next.message).toBe("Reading");
  });

  it("ignores a notification when no task has started", () => {
    // Arrange
    const note = progress("t1", 0.5, "Reading");
    const done = succeeded("t1", RESULT_WITHOUT_OUTPUT);

    // Act
    const afterProgress = probeReducer(READY, {
      type: "progress",
      notification: note,
    });
    const afterFinished = probeReducer(READY, {
      type: "finished",
      notification: done,
    });

    // Assert
    expect(afterProgress).toBe(READY);
    expect(afterFinished).toBe(READY);
  });

  it("replays notifications that arrived before the task id", () => {
    // Arrange
    const starting = probeReducer(READY, SUBMIT);

    // Act
    const next = run(
      starting,
      { type: "progress", notification: progress("t1", 0.2, "Early") },
      { type: "progress", notification: progress("t9", 0.9, "Other") },
      {
        type: "finished",
        notification: succeeded("t1", RESULT_WITHOUT_OUTPUT),
      },
      STARTED,
    );

    // Assert
    expect(next.phase).toBe("succeeded");
    expect(next.message).toBe("Early");
    expect(next.result).toEqual(RESULT_WITHOUT_OUTPUT);
    expect(next.buffered).toEqual([]);
  });

  it("ignores started unless a request is starting", () => {
    // Arrange / Act
    const next = probeReducer(READY, STARTED);

    // Assert
    expect(next).toBe(READY);
  });

  it("ends as succeeded with the validated result, also after a cancel request", () => {
    // Arrange
    const done: ProbeAction = {
      type: "finished",
      notification: succeeded("t1", RESULT_WITHOUT_OUTPUT),
    };

    // Act
    const next = run(RUNNING, { type: "cancel_requested" }, done);

    // Assert
    expect(next.phase).toBe("succeeded");
    expect(next.taskId).toBeNull();
    expect(next.result).toEqual(RESULT_WITHOUT_OUTPUT);
  });

  it("fails with the malformed-result message for an unreadable result", () => {
    // Arrange
    const done: ProbeAction = {
      type: "finished",
      notification: succeeded("t1", { report_text: 3 }),
    };

    // Act
    const next = probeReducer(RUNNING, done);

    // Assert
    expect(next.phase).toBe("failed");
    expect(next.errorText).toBe(MALFORMED_TEXT);
    expect(next.result).toBeNull();
  });

  it.each([
    ["the error message", "bad archive", "bad archive"],
    ["the generic text for an empty message", "", FAILED_TEXT],
    ["the generic text without an error", undefined, FAILED_TEXT],
  ])("fails with %s", (_label, message, expected) => {
    // Arrange / Act
    const next = probeReducer(RUNNING, finished("t1", "failed", message));

    // Assert
    expect(next.phase).toBe("failed");
    expect(next.errorText).toBe(expected);
  });

  it("ends as cancelled and ignores the finish of another task", () => {
    // Arrange
    const cancelling = probeReducer(RUNNING, { type: "cancel_requested" });

    // Act
    const unchanged = probeReducer(cancelling, finished("t2", "cancelled"));
    const next = probeReducer(cancelling, finished("t1", "cancelled"));

    // Assert
    expect(cancelling.phase).toBe("cancelling");
    expect(unchanged).toBe(cancelling);
    expect(next.phase).toBe("cancelled");
    expect(next.errorText).toBeNull();
  });

  it("ignores a cancel request when no task is running", () => {
    // Arrange / Act
    const next = probeReducer(READY, { type: "cancel_requested" });

    // Assert
    expect(next).toBe(READY);
  });
});

describe("probeReducer request failure and status", () => {
  it("returns to idle with the not_found message naming the path", () => {
    // Arrange
    const starting = probeReducer(READY, SUBMIT);
    const error = {
      code: -32003,
      message: "io error",
      data: { path: "C:\\data\\missing.qdx", reason: "not_found" },
    };

    // Act
    const next = probeReducer(starting, {
      type: "request_failed",
      error,
      qdxPath: "in.qdx",
    });

    // Assert
    expect(next.phase).toBe("idle");
    expect(next.errorText).toBe("QDX not found: C:\\data\\missing.qdx");
  });

  it("ignores a request failure unless a request is starting", () => {
    // Arrange / Act
    const next = probeReducer(RUNNING, {
      type: "request_failed",
      error: null,
      qdxPath: "in.qdx",
    });

    // Assert
    expect(next).toBe(RUNNING);
  });

  it("fails a started task on a fatal status and keeps an idle state idle", () => {
    // Arrange
    const fatal: ProbeAction = { type: "status_changed", status: "fatal" };

    // Act
    const failed = probeReducer(RUNNING, fatal);
    const idle = probeReducer(READY, fatal);

    // Assert
    expect(failed.phase).toBe("failed");
    expect(failed.errorText).toBe(FATAL_TEXT);
    expect(failed.taskId).toBeNull();
    expect(idle.phase).toBe("idle");
    expect(idle.status).toBe("fatal");
  });
});

describe("describeRequestError", () => {
  it.each([
    ["no error", null, COULD_NOT_START_TEXT],
    ["a busy sidecar", { code: -32007, message: "busy" }, BUSY_TEXT],
    [
      "a not_found error without a path",
      { code: -32003, message: "io", data: { reason: "not_found" } },
      "QDX not found: in.qdx",
    ],
    [
      "another io error",
      { code: -32003, message: "denied", data: { reason: "PermissionError" } },
      "denied",
    ],
    ["an io error without data", { code: -32003, message: "io" }, "io"],
    [
      "a not_found reason under another code",
      { code: -32602, message: "invalid", data: { reason: "not_found" } },
      "invalid",
    ],
    ["an empty message", { code: -32603, message: "" }, COULD_NOT_START_TEXT],
  ])("describes %s", (_label, error, expected) => {
    // Arrange / Act
    const text = describeRequestError(error, "in.qdx");

    // Assert
    expect(text).toBe(expected);
  });
});

describe("describeStatus and isActive", () => {
  it("returns the text of a blocking status and null when ready", () => {
    // Arrange / Act
    const texts = (["starting", "fatal", "ready"] as const).map(describeStatus);

    // Assert
    expect(texts).toEqual([STARTING_TEXT, FATAL_TEXT, null]);
  });

  it("is active while starting, running, or cancelling", () => {
    // Arrange
    const phases = [
      "idle",
      "starting",
      "running",
      "cancelling",
      "succeeded",
      "failed",
      "cancelled",
    ] as const;

    // Act
    const active = phases.filter(isActive);

    // Assert
    expect(active).toEqual(["starting", "running", "cancelling"]);
  });
});
