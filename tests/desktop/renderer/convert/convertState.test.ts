import type { ConvertNotification } from "../../../../desktop/renderer/convert/convertApi";
import {
  buildLog,
  convertReducer,
  INITIAL_STATE,
  isActive,
  outputPathOf,
  type ConvertAction,
  type ConvertState,
} from "../../../../desktop/renderer/convert/convertState";
import { describeError } from "../../../../desktop/renderer/convert/convertErrors";

type Progress = Extract<ConvertNotification, { kind: "progress" }>;
type Finished = Extract<ConvertNotification, { kind: "finished" }>;

function reduce(
  actions: readonly ConvertAction[],
  from: ConvertState = INITIAL_STATE,
): ConvertState {
  return actions.reduce(convertReducer, from);
}

function progress(
  taskId: string,
  message = "",
  fraction: number | null = null,
): Progress {
  return { kind: "progress", taskId, fraction, message };
}

function succeeded(taskId: string, result: Finished["result"] = {}): Finished {
  return { kind: "finished", taskId, outcome: "succeeded", result };
}

function failed(
  taskId: string,
  error: NonNullable<Finished["error"]>,
): Finished {
  return { kind: "finished", taskId, outcome: "failed", error };
}

const FILLED: readonly ConvertAction[] = [
  { type: "edit", patch: { inputPath: "in.qif" } },
  { type: "edit", patch: { outputPath: "out.csv" } },
];

function startedRun(): ConvertState {
  return reduce([
    ...FILLED,
    { type: "submit" },
    { type: "started", taskId: "t1" },
  ]);
}

describe("edit", () => {
  it("stores form text untrimmed", () => {
    const state = reduce([{ type: "edit", patch: { inputPath: " a " } }]);
    expect(state.form.inputPath).toBe(" a ");
  });

  it("derives the output path when the output format changes", () => {
    // Arrange / Act
    const state = reduce([
      { type: "edit", patch: { inputPath: "C:\\d\\in.qif" } },
      { type: "edit", patch: { outputFormat: "qif" } },
      { type: "edit", patch: { outputFormat: "csv" } },
    ]);

    // Assert
    expect(state.form.outputPath).toBe("C:\\d\\in.csv");
  });

  it("clears the dialog flag when a derived path replaces the output", () => {
    const state = reduce([
      { type: "edit", patch: { outputPath: "o.csv" }, fromDialog: true },
      { type: "edit", patch: { outputFormat: "qif" } },
    ]);
    expect(state.form.outputPath).toBe("o.qif");
    expect(state.form.outputFromDialog).toBe(false);
  });

  it("keeps the dialog flag when the format change leaves the path alone", () => {
    const state = reduce([
      { type: "edit", patch: { outputPath: "o.txt" }, fromDialog: true },
      { type: "edit", patch: { outputFormat: "qif" } },
    ]);
    expect(state.form.outputPath).toBe("o.txt");
    expect(state.form.outputFromDialog).toBe(true);
  });

  it("does not derive when the format value is unchanged", () => {
    const state = reduce([
      { type: "edit", patch: { inputPath: "in.qif" } },
      { type: "edit", patch: { outputFormat: "csv" } },
    ]);
    expect(state.form.outputPath).toBe("");
  });

  it("sets the dialog flag for a dialog path and clears it for typed text", () => {
    const chosen = reduce([
      { type: "edit", patch: { outputPath: "o.csv" }, fromDialog: true },
    ]);
    const typed = reduce(
      [{ type: "edit", patch: { outputPath: "p.csv" } }],
      chosen,
    );
    expect(chosen.form.outputFromDialog).toBe(true);
    expect(typed.form.outputFromDialog).toBe(false);
  });

  it("is ignored while a task is active", () => {
    const state = startedRun();
    expect(
      convertReducer(state, { type: "edit", patch: { inputPath: "x" } }),
    ).toBe(state);
  });

  it("clears a field error and its banner", () => {
    const blocked = reduce([{ type: "submit" }]);
    const state = reduce(
      [{ type: "edit", patch: { inputPath: "i" } }],
      blocked,
    );
    expect(blocked.fieldError?.field).toBe("input_path");
    expect(state.fieldError).toBeNull();
    expect(state.errorText).toBeNull();
  });

  it("keeps a failure banner on an unrelated edit", () => {
    const failedState = reduce([
      ...FILLED,
      { type: "submit" },
      {
        type: "request_failed",
        presentation: describeError({ code: -32603, message: "x" }, "response"),
      },
    ]);
    const state = reduce(
      [{ type: "edit", patch: { dateFrom: "d" } }],
      failedState,
    );
    expect(state.errorText).toBe(failedState.errorText);
  });
});

describe("submit", () => {
  it("rejects an empty input path with the exact message and starts nothing", () => {
    const state = reduce([{ type: "submit" }]);
    expect(state.phase).toBe("idle");
    expect(state.requestId).toBe(0);
    expect(state.fieldError).toEqual({
      field: "input_path",
      message: "Please select a valid input QIF file.",
    });
  });

  it("rejects an empty output path", () => {
    const state = reduce([
      { type: "edit", patch: { inputPath: "i" } },
      { type: "submit" },
    ]);
    expect(state.fieldError?.message).toBe("Please choose an output file.");
  });

  it("starts a request and clears the previous log", () => {
    // Arrange
    const done = reduce([
      ...FILLED,
      { type: "submit" },
      { type: "started", taskId: "t1" },
      { type: "progress", notification: progress("t1", "Loading") },
      { type: "finished", notification: succeeded("t1") },
    ]);

    // Act
    const state = reduce([{ type: "submit" }], done);

    // Assert
    expect(done.progressLines).toEqual(["Loading"]);
    expect(state.phase).toBe("starting");
    expect(state.requestId).toBe(2);
    expect(state.overwrite).toBe(false);
    expect(state.progressLines).toEqual([]);
    expect(state.result).toBeNull();
    expect(buildLog(state)).toEqual([]);
  });

  it("is ignored while active or when the service is not ready", () => {
    const running = startedRun();
    const notReady = reduce([
      ...FILLED,
      { type: "status_changed", status: "starting" },
      { type: "submit" },
    ]);
    expect(convertReducer(running, { type: "submit" })).toBe(running);
    expect(notReady.phase).toBe("idle");
    expect(notReady.requestId).toBe(0);
  });
});

describe("started, progress, and buffering", () => {
  it("enters running with the task id", () => {
    const state = startedRun();
    expect(state.phase).toBe("running");
    expect(state.taskId).toBe("t1");
  });

  it("ignores started outside the starting phase", () => {
    const state = reduce([{ type: "started", taskId: "t" }]);
    expect(state.phase).toBe("idle");
  });

  it("buffers early notifications and replays those of the task", () => {
    // Arrange
    const state = reduce([
      ...FILLED,
      { type: "submit" },
      { type: "progress", notification: progress("t1", "early", 0.1) },
      { type: "progress", notification: progress("other", "foreign", 0.9) },
      { type: "started", taskId: "t1" },
    ]);

    // Assert
    expect(state.progressLines).toEqual(["early"]);
    expect(state.fraction).toBe(0.1);
    expect(state.buffered).toEqual([]);
  });

  it("replays an early finish and ends the run", () => {
    const state = reduce([
      ...FILLED,
      { type: "submit" },
      { type: "finished", notification: succeeded("t1") },
      { type: "finished", notification: succeeded("zz") },
      { type: "started", taskId: "t1" },
    ]);
    expect(state.phase).toBe("succeeded");
  });

  it("records fraction, message, and non-empty progress lines", () => {
    const state = reduce(
      [
        { type: "progress", notification: progress("t1", "", null) },
        { type: "progress", notification: progress("t1", "Step 2", 0.5) },
      ],
      startedRun(),
    );
    expect(state.fraction).toBe(0.5);
    expect(state.message).toBe("Step 2");
    expect(state.progressLines).toEqual(["Step 2"]);
  });

  it("ignores progress of a stale task id in running and cancelling", () => {
    const running = startedRun();
    const cancelling = reduce([{ type: "cancel_requested" }], running);
    const stale = {
      type: "progress",
      notification: progress("old", "x"),
    } as const;
    expect(convertReducer(running, stale)).toBe(running);
    expect(convertReducer(cancelling, stale)).toBe(cancelling);
  });

  it("ignores progress when no task is active", () => {
    const state = reduce([
      { type: "progress", notification: progress("t1", "x") },
    ]);
    expect(state).toBe(INITIAL_STATE);
  });
});

describe("finished", () => {
  it("ignores a finish of a stale task id and one when idle", () => {
    const running = startedRun();
    expect(
      convertReducer(running, {
        type: "finished",
        notification: succeeded("old"),
      }),
    ).toBe(running);
    expect(
      convertReducer(INITIAL_STATE, {
        type: "finished",
        notification: succeeded("t1"),
      }),
    ).toBe(INITIAL_STATE);
  });

  it("ends as succeeded and keeps stats errors as warnings", () => {
    const state = reduce(
      [
        {
          type: "finished",
          notification: succeeded("t1", {
            output_path: "o.csv",
            stats: { errors: ["bad line"] },
          }),
        },
      ],
      startedRun(),
    );
    expect(state.phase).toBe("succeeded");
    expect(state.warnings).toEqual(["bad line"]);
    expect(state.taskId).toBeNull();
  });

  it("treats a success with no result as an empty result", () => {
    const note: Finished = {
      kind: "finished",
      taskId: "t1",
      outcome: "succeeded",
    };
    const state = reduce(
      [{ type: "finished", notification: note }],
      startedRun(),
    );
    expect(state.phase).toBe("succeeded");
    expect(state.warnings).toEqual([]);
  });

  it("resolves a cancel request followed by succeeded to succeeded", () => {
    const state = reduce(
      [
        { type: "cancel_requested" },
        { type: "finished", notification: succeeded("t1") },
      ],
      startedRun(),
    );
    expect(state.phase).toBe("succeeded");
  });

  it("ends as failed with the banner text of the error", () => {
    const state = reduce(
      [
        {
          type: "finished",
          notification: failed("t1", {
            code: -32003,
            message: "io_error",
            data: { detail: "disk full", step: "write" },
          }),
        },
      ],
      startedRun(),
    );
    expect(state.phase).toBe("failed");
    expect(state.errorText).toBe("Conversion failed at step write: disk full");
    expect(buildLog(state)).toEqual([
      "ERROR: Conversion failed at step write: disk full",
    ]);
  });

  it("ends as cancelled for a cancelled outcome and for a -32006 failure", () => {
    const outcome: Finished = {
      kind: "finished",
      taskId: "t1",
      outcome: "cancelled",
    };
    const viaOutcome = reduce(
      [{ type: "finished", notification: outcome }],
      startedRun(),
    );
    const viaCode = reduce(
      [
        {
          type: "finished",
          notification: failed("t1", {
            code: -32006,
            message: "task_cancelled",
          }),
        },
      ],
      startedRun(),
    );
    expect(viaOutcome.phase).toBe("cancelled");
    expect(viaCode.phase).toBe("cancelled");
    expect(buildLog(viaOutcome)).toEqual(["Conversion cancelled."]);
  });
});

describe("cancel_requested", () => {
  it("moves running to cancelling and is ignored elsewhere", () => {
    const cancelling = reduce([{ type: "cancel_requested" }], startedRun());
    expect(cancelling.phase).toBe("cancelling");
    expect(convertReducer(INITIAL_STATE, { type: "cancel_requested" })).toBe(
      INITIAL_STATE,
    );
  });
});

describe("overwrite flow", () => {
  const prompting = (): ConvertState =>
    reduce([
      ...FILLED,
      { type: "submit" },
      { type: "overwrite_requested", prompt: "Exists. Overwrite?" },
    ]);

  it("requests confirmation from starting", () => {
    const state = prompting();
    expect(state.phase).toBe("confirming_overwrite");
    expect(state.overwritePrompt).toBe("Exists. Overwrite?");
    expect(isActive(state.phase)).toBe(true);
  });

  it("confirms into a new request with overwrite true", () => {
    const state = reduce([{ type: "overwrite_confirmed" }], prompting());
    expect(state.phase).toBe("starting");
    expect(state.overwrite).toBe(true);
    expect(state.requestId).toBe(2);
    expect(state.overwritePrompt).toBeNull();
  });

  it("declines into idle with no message", () => {
    const state = reduce([{ type: "overwrite_declined" }], prompting());
    expect(state.phase).toBe("idle");
    expect(state.errorText).toBeNull();
    expect(state.overwritePrompt).toBeNull();
  });

  it("ignores the three actions outside their phase", () => {
    expect(
      convertReducer(INITIAL_STATE, {
        type: "overwrite_requested",
        prompt: "p",
      }),
    ).toBe(INITIAL_STATE);
    expect(convertReducer(INITIAL_STATE, { type: "overwrite_confirmed" })).toBe(
      INITIAL_STATE,
    );
    expect(convertReducer(INITIAL_STATE, { type: "overwrite_declined" })).toBe(
      INITIAL_STATE,
    );
  });
});

describe("request_failed", () => {
  const starting = (): ConvertState => reduce([...FILLED, { type: "submit" }]);
  const present = (code: number, data?: unknown) =>
    describeError({ code, message: "m", data }, "response");

  it("returns to idle with an input field error", () => {
    const state = reduce(
      [
        {
          type: "request_failed",
          presentation: present(-32602, { field: "input_path" }),
        },
      ],
      starting(),
    );
    expect(state.phase).toBe("idle");
    expect(state.fieldError).toEqual({
      field: "input_path",
      message: "Please select a valid input QIF file.",
    });
  });

  it("returns to idle with an output field error", () => {
    const state = reduce(
      [
        {
          type: "request_failed",
          presentation: present(-32602, { field: "output_path" }),
        },
      ],
      starting(),
    );
    expect(state.fieldError?.field).toBe("output_path");
  });

  it("fails with the banner text for other errors", () => {
    const state = reduce(
      [{ type: "request_failed", presentation: present(-32007) }],
      starting(),
    );
    expect(state.phase).toBe("failed");
    expect(state.errorText).toBe(
      "Another operation is running. Try again when it finishes.",
    );
  });

  it("ends as cancelled for -32006 and idle for an ignored error", () => {
    const cancelled = reduce(
      [{ type: "request_failed", presentation: present(-32006) }],
      starting(),
    );
    const ignored = reduce(
      [{ type: "request_failed", presentation: present(-32005) }],
      starting(),
    );
    expect(cancelled.phase).toBe("cancelled");
    expect(ignored.phase).toBe("idle");
  });

  it("is ignored outside starting", () => {
    expect(
      convertReducer(INITIAL_STATE, {
        type: "request_failed",
        presentation: present(-32603),
      }),
    ).toBe(INITIAL_STATE);
  });
});

describe("status_changed", () => {
  it("fails a running or cancelling task on fatal", () => {
    const running = reduce(
      [{ type: "status_changed", status: "fatal" }],
      startedRun(),
    );
    const cancelling = reduce(
      [{ type: "status_changed", status: "fatal" }],
      reduce([{ type: "cancel_requested" }], startedRun()),
    );
    expect(running.phase).toBe("failed");
    expect(running.errorText).toBe(
      "The conversion service is not available. Restart the application.",
    );
    expect(cancelling.phase).toBe("failed");
    expect(running.status).toBe("fatal");
  });

  it("leaves the form values unchanged for starting or fatal while idle", () => {
    const filled = reduce(FILLED);
    const starting = reduce(
      [{ type: "status_changed", status: "starting" }],
      filled,
    );
    const fatal = reduce([{ type: "status_changed", status: "fatal" }], filled);
    expect(starting.form).toBe(filled.form);
    expect(fatal.form).toBe(filled.form);
    expect(fatal.phase).toBe("idle");
    expect(starting.status).toBe("starting");
  });
});

describe("buildLog and outputPathOf", () => {
  const fullResult = {
    output_path: "o.csv",
    transactions_written: 3,
    stats: {
      lines_read: 10,
      transactions_parsed: 4,
      transactions_skipped: 1,
      errors: ["w1", "w2"],
    },
  };

  function finishedWith(
    result: Finished["result"],
    edits: readonly ConvertAction[] = [],
  ): ConvertState {
    return reduce([
      ...FILLED,
      ...edits,
      { type: "submit" },
      { type: "started", taskId: "t1" },
      { type: "progress", notification: progress("t1", "Loading", 0.2) },
      { type: "finished", notification: succeeded("t1", result) },
    ]);
  }

  it("lists progress, summary, warnings, filter count, and the flattened writer line", () => {
    expect(buildLog(finishedWith(fullResult))).toEqual([
      "Loading",
      "Parsed 4 transactions (lines=10, skipped=1).",
      "Parse warnings:",
      "- w1",
      "- w2",
      "Transactions after filters: 3",
      "Writing CSV (flattened) → o.csv",
    ]);
  });

  it.each([
    [
      { csvProfile: "quicken-windows" as const },
      "Writing CSV (Quicken Windows profile) → o.csv",
    ],
    [
      { csvProfile: "quicken-mac" as const },
      "Writing CSV (Quicken Mac/Mint profile) → o.csv",
    ],
    [{ explodeSplits: true }, "Writing CSV (exploded splits) → o.csv"],
    [
      { outputFormat: "qif" as const, outputPath: "o.qif" },
      "Writing QIF → o.csv",
    ],
  ])("selects the writer line for %j", (patch, expected) => {
    const state = finishedWith(fullResult, [{ type: "edit", patch }]);
    expect(buildLog(state).at(-1)).toBe(expected);
  });

  it("omits only the lines whose fields are missing", () => {
    const state = finishedWith({ output_path: "o.csv", stats: null });
    expect(buildLog(state)).toEqual([
      "Loading",
      "Writing CSV (flattened) → o.csv",
    ]);
  });

  it("omits the summary line when a stats field is missing", () => {
    const state = finishedWith({
      stats: { lines_read: 1 },
      transactions_written: 2,
    });
    expect(buildLog(state)).toEqual([
      "Loading",
      "Transactions after filters: 2",
      "Writing CSV (flattened) → out.csv",
    ]);
  });

  it("uses the submitted output path when the result has none", () => {
    const state = finishedWith({});
    expect(outputPathOf(state)).toBe("out.csv");
    expect(state.phase).toBe("succeeded");
  });

  it("returns an empty path before any run", () => {
    expect(outputPathOf(INITIAL_STATE)).toBe("");
    expect(buildLog(INITIAL_STATE)).toEqual([]);
  });

  it("omits the writer line when no form was submitted", () => {
    // Arrange
    const state: ConvertState = {
      ...INITIAL_STATE,
      phase: "succeeded",
      result: { transactions_written: 1 },
    };

    // Act / Assert
    expect(buildLog(state)).toEqual(["Transactions after filters: 1"]);
  });
});
