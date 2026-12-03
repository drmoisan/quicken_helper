/**
 * @jest-environment jsdom
 */
import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";

import { flushPromises } from "../../support/fake-scheduler";
import { MergeApiProvider } from "../../../../desktop/renderer/merge/mergeApi";
import type { TaskError } from "../../../../desktop/shared/protocol/v1-methods";
import {
  createActionRunner,
  useSidecarTask,
  type RunnerAction,
  type SidecarTask,
  type TaskOutcome,
} from "../../../../desktop/renderer/merge/useSidecarTask";
import {
  createFakeMergeApi,
  type FakeMergeApi,
  type ScriptedFinish,
} from "./fakeMergeApi";

/** Render the hook inside a provider for `api`. */
function renderTask(api: FakeMergeApi) {
  return renderHook(() => useSidecarTask(), {
    wrapper: ({ children }: { children: ReactNode }) => (
      <MergeApiProvider api={api}>{children}</MergeApiProvider>
    ),
  });
}

/** Start a task and let the invoke response settle; returns the tracked outcome. */
async function startTask(
  hook: { current: SidecarTask },
  method: "session.load_qif" | "match.transactions.run" = "session.load_qif",
): Promise<{ outcome: TaskOutcome | undefined }> {
  const tracked: { outcome: TaskOutcome | undefined } = { outcome: undefined };
  act(() => {
    const started =
      method === "session.load_qif"
        ? hook.current.start(method, { path: "data/bank.qif" })
        : hook.current.start(method, {});
    void started.then((outcome) => {
      tracked.outcome = outcome;
      return undefined;
    });
  });
  await act(flushPromises);
  return tracked;
}

const succeeded: ScriptedFinish = {
  outcome: "succeeded",
  result: { transaction_count: 2 },
};

describe("useSidecarTask", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("subscribes before invoke", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("session.load_qif");
    const { result } = renderTask(api);

    // Act
    await startTask(result);

    // Assert
    expect(api.events.slice(0, 2)).toEqual([
      "subscribe",
      "invoke:session.load_qif",
    ]);
    expect(api.paramsOf("session.load_qif")).toEqual([
      { path: "data/bank.qif" },
    ]);
    expect(result.current.state.taskId).toBe("task-1");
  });

  it("replays progress and finished received before the task_id response", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("session.load_qif", {
      progress: [{ fraction: 0.5, message: "Parsing" }],
      finish: succeeded,
    });
    const { result } = renderTask(api);

    // Act
    const tracked = await startTask(result);

    // Assert
    expect(tracked.outcome).toEqual({ task_id: "task-1", ...succeeded });
    expect(result.current.state.running).toBe(false);
  });

  it("ignores notifications for other task ids", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("session.load_qif", { taskId: "mine" });
    const { result } = renderTask(api);
    let settled = false;

    // Act: one notification of another task arrives before the response, one after.
    act(() => {
      void result.current
        .start("session.load_qif", { path: "a.qif" })
        .then(() => {
          settled = true;
          return undefined;
        });
      api.finish("other", succeeded);
    });
    await act(flushPromises);
    act(() => {
      api.progress("other", 0.4, "other live");
      api.finish("other", succeeded);
    });
    await act(flushPromises);

    // Assert
    expect(settled).toBe(false);
    expect(result.current.state).toEqual({
      taskId: "mine",
      fraction: null,
      message: "",
      running: true,
    });
  });

  it("reports determinate and indeterminate progress", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const taskId = api.task("session.load_qif");
    const { result } = renderTask(api);
    await startTask(result);

    // Act
    act(() => {
      api.progress(taskId, 0.25, "Reading");
    });
    const determinate = result.current.state;
    act(() => {
      api.progress(taskId, null, "Matching");
    });
    const indeterminate = result.current.state;

    // Assert
    expect(determinate).toEqual({
      taskId,
      fraction: 0.25,
      message: "Reading",
      running: true,
    });
    expect(indeterminate).toEqual({
      taskId,
      fraction: null,
      message: "Matching",
      running: true,
    });
  });

  it("resolves succeeded, failed, and cancelled outcomes", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const failedError = { code: -32003, message: "io_error" };
    const cancelledError = { code: -32006, message: "task_cancelled" };
    api.task("session.load_qif", { finish: succeeded });
    api.task("session.load_qif", {
      finish: { outcome: "failed", error: failedError },
    });
    api.task("session.load_qif", {
      finish: { outcome: "cancelled", error: cancelledError },
    });
    const { result } = renderTask(api);

    // Act
    const first = await startTask(result);
    const second = await startTask(result);
    const third = await startTask(result);

    // Assert
    expect(first.outcome?.outcome).toBe("succeeded");
    expect(second.outcome).toMatchObject({
      outcome: "failed",
      error: failedError,
    });
    expect(third.outcome).toMatchObject({
      outcome: "cancelled",
      error: cancelledError,
    });
  });

  it("resolves failed when invoke rejects", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.fail("session.load_qif", { code: -32007, message: "busy" });
    api.reject("match.transactions.run", new Error("bridge lost"));
    const { result } = renderTask(api);

    // Act
    const errorOutcome = await startTask(result);
    const rejected = await startTask(result, "match.transactions.run");

    // Assert
    expect(errorOutcome.outcome).toEqual({
      outcome: "failed",
      error: { code: -32007, message: "busy" },
    });
    expect(rejected.outcome).toEqual({
      outcome: "failed",
      error: { code: -32603, message: "bridge lost" },
    });
    expect(api.unsubscribeCount()).toBe(2);
  });

  it("cancel sends task.cancel with the active task id", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const taskId = api.task("session.load_qif");
    api.respond("task.cancel", { task_id: taskId, cancel_requested: true });
    const { result } = renderTask(api);
    await startTask(result);

    // Act
    let cancelError: unknown = "unset";
    await act(async () => {
      cancelError = await result.current.cancel();
    });

    // Assert
    expect(api.paramsOf("task.cancel")).toEqual([{ task_id: taskId }]);
    expect(cancelError).toBeNull();
  });

  it("cancel without a task sends nothing", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const { result } = renderTask(api);

    // Act
    let cancelError: unknown = "unset";
    await act(async () => {
      cancelError = await result.current.cancel();
    });

    // Assert
    expect(api.calls).toEqual([]);
    expect(cancelError).toBeNull();
  });

  it("cancel ignores task_not_found", async () => {
    // Arrange
    const api = createFakeMergeApi();
    api.task("session.load_qif");
    api.fail("task.cancel", { code: -32005, message: "task_not_found" });
    api.fail("task.cancel", { code: -32603, message: "internal error" });
    const { result } = renderTask(api);
    await startTask(result);

    // Act
    const errors: unknown[] = [];
    await act(async () => {
      errors.push(await result.current.cancel());
      errors.push(await result.current.cancel());
    });

    // Assert
    expect(errors).toEqual([null, { code: -32603, message: "internal error" }]);
  });

  it("unsubscribes on finish and on unmount", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const first = api.task("session.load_qif");
    api.task("session.load_qif", { finish: succeeded });
    const { result, unmount } = renderTask(api);
    await startTask(result);
    act(() => {
      api.finish(first, succeeded);
    });
    const afterFinish = api.unsubscribeCount();

    // Act: unmount before the second task's response settles.
    act(() => {
      void result.current.start("session.load_qif", { path: "b.qif" });
    });
    unmount();
    await act(flushPromises);

    // Assert
    expect(afterFinish).toBe(1);
    expect(api.unsubscribeCount()).toBe(2);
    expect(api.listenerCount()).toBe(0);
  });

  it("keeps one subscription when onNotification returns nothing", async () => {
    // Arrange
    const api = createFakeMergeApi({ returnsNoUnsubscribe: true });
    api.task("session.load_qif", { finish: succeeded });
    const second = api.task("match.transactions.run");
    const { result } = renderTask(api);

    // Act
    const firstOutcome = await startTask(result);
    act(() => {
      api.progress("idle", 0.1, "no task");
    });
    const secondOutcome = await startTask(result, "match.transactions.run");
    act(() => {
      api.progress(second, 0.5, "Matching");
      api.finish(second, succeeded);
    });
    await act(flushPromises);

    // Assert
    expect(api.events.filter((event) => event === "subscribe")).toHaveLength(1);
    expect(firstOutcome.outcome?.outcome).toBe("succeeded");
    expect(secondOutcome.outcome?.outcome).toBe("succeeded");
    expect(api.listenerCount()).toBe(1);
  });
});

/** A task hook stub whose `start` and `cancel` resolve the given values. */
function stubTask(
  outcome: TaskOutcome,
  cancelError: TaskError | null = null,
): SidecarTask {
  return {
    state: { taskId: null, fraction: null, message: "", running: false },
    start: jest.fn().mockResolvedValue(outcome),
    cancel: jest.fn().mockResolvedValue(cancelError),
  };
}

/** Build a runner over `api` and `task` that records its dispatches and refreshes. */
function recordingRunner(api: FakeMergeApi, task: SidecarTask) {
  const actions: RunnerAction[] = [];
  const refreshList = jest.fn().mockResolvedValue(undefined);
  const runner = createActionRunner(
    api,
    task,
    (action) => {
      actions.push(action);
    },
    refreshList,
  );
  return { runner, actions, refreshList };
}

describe("createActionRunner", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("runAction dispatches taskStarted and taskEnded around the operation", async () => {
    // Arrange
    const { runner, actions } = recordingRunner(
      createFakeMergeApi(),
      stubTask({ outcome: "succeeded", result: {} }),
    );
    const order: string[] = [];

    // Act
    runner.runAction(async () => {
      order.push(`operation after ${String(actions.length)} action`);
      await Promise.resolve();
    });
    await flushPromises();

    // Assert
    expect(order).toEqual(["operation after 1 action"]);
    expect(actions).toEqual([{ type: "taskStarted" }, { type: "taskEnded" }]);
  });

  it("callOrFail resolves the result, or dispatches the error and refreshes on invalid params", async () => {
    // Arrange
    const api = createFakeMergeApi();
    const { runner, actions, refreshList } = recordingRunner(
      api,
      stubTask({ outcome: "succeeded", result: {} }),
    );
    const invalid = { code: -32602, message: "invalid params" };
    api.respond("match.transactions.pair", { pairs: [] });
    api.fail("match.transactions.pair", invalid);
    api.fail("match.transactions.pair", { code: -32007, message: "busy" });
    const params = { bank_index: 1, excel_index: 0 };

    // Act
    const ok = await runner.callOrFail("match.transactions.pair", params);
    const failed = await runner.callOrFail("match.transactions.pair", params);
    const busy = await runner.callOrFail("match.transactions.pair", params);

    // Assert
    expect(ok).toEqual({ pairs: [] });
    expect([failed, busy]).toEqual([null, null]);
    expect(actions.map((action) => action.type)).toEqual(["failed", "failed"]);
    expect(refreshList).toHaveBeenCalledTimes(1);
  });

  it("runTask resolves the task result, or null after dispatching the error", async () => {
    // Arrange
    const error = { code: -32003, message: "io_error" };
    const success = recordingRunner(
      createFakeMergeApi(),
      stubTask({ outcome: "succeeded", result: { pair_count: 1 } }),
    );
    const failure = recordingRunner(
      createFakeMergeApi(),
      stubTask({ outcome: "failed", error }),
    );

    // Act
    const result = await success.runner.runTask("match.transactions.run", {});
    const missing = await failure.runner.runTask("match.transactions.run", {});

    // Assert
    expect(result).toEqual({ pair_count: 1 });
    expect(missing).toBeNull();
    expect(failure.actions).toEqual([{ type: "failed", error }]);
    expect(failure.refreshList).not.toHaveBeenCalled();
  });

  it("cancel dispatches only a cancel error, marked as cancelling", async () => {
    // Arrange
    const error = { code: -32603, message: "internal error" };
    const quiet = recordingRunner(
      createFakeMergeApi(),
      stubTask({ outcome: "succeeded", result: {} }, null),
    );
    const failing = recordingRunner(
      createFakeMergeApi(),
      stubTask({ outcome: "succeeded", result: {} }, error),
    );

    // Act
    quiet.runner.cancel();
    failing.runner.cancel();
    await flushPromises();

    // Assert
    expect(quiet.actions).toEqual([]);
    expect(failing.actions).toEqual([
      { type: "failed", error, cancelling: true },
    ]);
  });
});
