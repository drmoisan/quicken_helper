import { useCallback, useEffect, useRef, useState } from "react";

import type { ProtocolNotification } from "../../shared/ipc/bridge-api";
import type { RendererMethod } from "../../shared/ipc/channels";
import {
  ErrorCode,
  type MethodMap,
  type TaskError,
} from "../../shared/protocol/v1-methods";
import { callMethod, useMergeApi, type MergeApi } from "./mergeApi";
import type { TaskResult } from "./rowFormat";

/** The long-running methods the Merge views and the Orders source panels start. */
export type TaskMethod =
  | "session.load_qif"
  | "session.load_excel"
  | "session.save"
  | "match.transactions.run"
  | "match.categories.run"
  | "orders.match.run"
  | "orders.receipts.import"
  | "orders.amazon.import"
  | "review.splits.build";

/** How a task ended: its result, or the error of a failed or cancelled task. */
export type TaskOutcome =
  | { readonly outcome: "succeeded"; readonly result: TaskResult }
  | { readonly outcome: "failed" | "cancelled"; readonly error: TaskError };

/** The progress state of the current task. */
export interface SidecarTaskState {
  readonly taskId: string | null;
  readonly fraction: number | null;
  readonly message: string;
  readonly running: boolean;
}

/** The task hook's interface. */
export interface SidecarTask {
  readonly state: SidecarTaskState;
  /** Start a task; resolves when `task.finished` arrives or the call fails. */
  readonly start: <M extends TaskMethod>(
    method: M,
    params: MethodMap[M]["params"],
  ) => Promise<TaskOutcome>;
  /** Cancel the current task; resolves the cancel error, or null (-32005 is ignored). */
  readonly cancel: () => Promise<TaskError | null>;
}

interface ActiveTask {
  taskId: string | null;
  readonly buffer: ProtocolNotification[];
  readonly resolve: (outcome: TaskOutcome) => void;
  unsubscribe: (() => void) | undefined;
}

const idleState: SidecarTaskState = {
  taskId: null,
  fraction: null,
  message: "",
  running: false,
};

/**
 * Run one sidecar task at a time (MD8, MD17, MD18). The hook subscribes before it calls
 * `invoke`, buffers notifications that arrive before the `{ task_id }` response, and
 * replays them once the id is known. When `onNotification` returns no unsubscribe
 * function, one subscription is kept for the component lifetime and filtered by task id.
 *
 * @returns The task state, `start`, and `cancel`.
 */
export function useSidecarTask(): SidecarTask {
  const api = useMergeApi();
  const [state, setState] = useState<SidecarTaskState>(idleState);
  const active = useRef<ActiveTask | null>(null);
  const lifetimeSubscription = useRef(false);

  const finish = useCallback((task: ActiveTask, outcome: TaskOutcome) => {
    // A task replaced or abandoned on unmount no longer owns the hook state.
    if (active.current !== task) {
      return;
    }
    active.current = null;
    task.unsubscribe?.();
    setState(idleState);
    task.resolve(outcome);
  }, []);

  const deliver = useCallback(
    (task: ActiveTask, notification: ProtocolNotification) => {
      if (notification.params.task_id !== task.taskId) {
        return;
      }
      if (notification.method === "task.progress") {
        setState({
          taskId: task.taskId,
          fraction: notification.params.fraction,
          message: notification.params.message,
          running: true,
        });
        return;
      }
      finish(task, notification.params);
    },
    [finish],
  );

  const dispatch = useCallback(
    (notification: ProtocolNotification) => {
      const task = active.current;
      if (task === null) {
        return;
      }
      if (task.taskId === null) {
        task.buffer.push(notification);
        return;
      }
      deliver(task, notification);
    },
    [deliver],
  );

  const start = useCallback(
    <M extends TaskMethod>(
      method: M,
      params: MethodMap[M]["params"],
    ): Promise<TaskOutcome> =>
      new Promise<TaskOutcome>((resolve) => {
        const task: ActiveTask = {
          taskId: null,
          buffer: [],
          resolve,
          unsubscribe: undefined,
        };
        active.current = task;
        setState({ ...idleState, running: true });
        if (!lifetimeSubscription.current) {
          task.unsubscribe = api.onNotification(dispatch);
          lifetimeSubscription.current = task.unsubscribe === undefined;
        }
        const run = async (): Promise<void> => {
          const outcome = await callMethod(api, method, params);
          if (!outcome.ok) {
            finish(task, { outcome: "failed", error: outcome.error });
            return;
          }
          task.taskId = outcome.result.task_id;
          setState((current) => ({ ...current, taskId: task.taskId }));
          // Replay in arrival order; notifications of other tasks are dropped.
          for (const notification of task.buffer.splice(0)) {
            deliver(task, notification);
          }
        };
        void run();
      }),
    [api, deliver, dispatch, finish],
  );

  const cancel = useCallback(async (): Promise<TaskError | null> => {
    const taskId = active.current?.taskId ?? null;
    if (taskId === null) {
      return null;
    }
    const outcome = await callMethod(api, "task.cancel", { task_id: taskId });
    return outcome.ok || outcome.error.code === ErrorCode.taskNotFound
      ? null
      : outcome.error;
  }, [api]);

  useEffect(
    () => () => {
      const task = active.current;
      active.current = null;
      task?.unsubscribe?.();
    },
    [],
  );

  return { state, start, cancel };
}

/** The view actions the action runner dispatches; both view reducers accept them. */
export type RunnerAction =
  | { readonly type: "taskStarted" }
  | { readonly type: "taskEnded" }
  | {
      readonly type: "failed";
      readonly error: TaskError;
      readonly cancelling?: boolean;
    };

/** The user-action helpers that both Merge views share. */
export interface ActionRunner {
  /** Run one user action with every control disabled until it ends. */
  readonly runAction: (operation: () => Promise<void>) => void;
  /** Call a direct method; on error show it and resolve null. */
  readonly callOrFail: <M extends RendererMethod>(
    method: M,
    params: MethodMap[M]["params"],
  ) => Promise<MethodMap[M]["result"] | null>;
  /** Run a task to its end; on failure or cancellation show the error and resolve null. */
  readonly runTask: <M extends TaskMethod>(
    method: M,
    params: MethodMap[M]["params"],
  ) => Promise<TaskResult | null>;
  /** Cancel the current task; a cancel error is shown, -32005 is not. */
  readonly cancel: () => void;
}

/**
 * Build the action helpers of a Merge view over its port, task hook, and reducer. A D4
 * error is dispatched as `failed`; invalid params (-32602) also re-requests the list
 * through `refreshList` (spec D4 table).
 *
 * @param api The port.
 * @param task The view's task hook.
 * @param dispatch The view reducer's dispatch.
 * @param refreshList Re-requests the view's list and dispatches the result.
 * @returns The helpers.
 */
export function createActionRunner(
  api: MergeApi,
  task: SidecarTask,
  dispatch: (action: RunnerAction) => void,
  refreshList: () => Promise<void>,
): ActionRunner {
  const handleError = async (error: TaskError): Promise<void> => {
    dispatch({ type: "failed", error });
    if (error.code === ErrorCode.invalidParams) {
      await refreshList();
    }
  };
  return {
    runAction: (operation) => {
      const run = async (): Promise<void> => {
        dispatch({ type: "taskStarted" });
        try {
          await operation();
        } finally {
          dispatch({ type: "taskEnded" });
        }
      };
      void run();
    },
    callOrFail: async (method, params) => {
      const outcome = await callMethod(api, method, params);
      if (outcome.ok) {
        return outcome.result;
      }
      await handleError(outcome.error);
      return null;
    },
    runTask: async (method, params) => {
      const outcome = await task.start(method, params);
      if (outcome.outcome === "succeeded") {
        return outcome.result;
      }
      await handleError(outcome.error);
      return null;
    },
    cancel: () => {
      const request = async (): Promise<void> => {
        const error = await task.cancel();
        if (error !== null) {
          dispatch({ type: "failed", error, cancelling: true });
        }
      };
      void request();
    },
  };
}
