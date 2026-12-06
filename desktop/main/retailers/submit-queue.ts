/**
 * Submission of one retailer's captures to the sidecar (spec `### Controller rules`). The
 * queue sends `orders.sync.submit`, retries a -32007 busy reply through the injected
 * Timers up to a fixed attempt limit, waits for the task's `task.finished`, and reports
 * the outcome to the sync state machine as `submit_succeeded`, `submit_busy`, or
 * `submit_failed`. It logs the retailer, the outcome, and counts only.
 */
import {
  isJsonObject,
  type JsonRpcNotification,
} from "../../shared/protocol/json-rpc";
import {
  ErrorCode,
  type SyncSubmitParams,
} from "../../shared/protocol/v1-methods";
import type {
  SubmitFailureReason,
  SyncEvent,
} from "../../shared/retailer-sync/sync-state";
import type { RequestSender } from "../json-rpc-client";
import type { Logger, Timers } from "../ports";

/** Milliseconds between busy retries. */
export const SUBMIT_RETRY_INTERVAL_MS = 2_000;

/** The number of submit requests sent before a busy sidecar counts as unavailable. */
export const SUBMIT_MAX_ATTEMPTS = 5;

/** The timeout of one `orders.sync.submit` request. */
export const SUBMIT_REQUEST_TIMEOUT_MS = 30_000;

/** The longest wait for the submit task's `task.finished` notification. */
export const SUBMIT_TASK_TIMEOUT_MS = 10 * 60_000;

/** Collaborators of one submission. */
export interface SubmitQueueDeps {
  readonly sender: RequestSender;
  /** Registers a sidecar notification listener and returns its removal function. */
  readonly onNotification: (
    listener: (notification: JsonRpcNotification) => void,
  ) => () => void;
  readonly timers: Timers;
  readonly logger: Logger;
  /** Receives the reducer events of the submission. */
  readonly dispatch: (event: SyncEvent) => void;
  readonly params: SyncSubmitParams;
}

/** The fields of a `task.finished` notification the queue reads. */
interface FinishedTask {
  readonly succeeded: boolean;
  readonly result: unknown;
  readonly errorCode: unknown;
}

/** Read one key of an unknown object. */
function field(value: unknown, key: string): unknown {
  return isJsonObject(value)
    ? new Map(Object.entries(value)).get(key)
    : undefined;
}

/** Read a non-negative integer count, or zero when the value is not one. */
function count(value: unknown): number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0
    ? value
    : 0;
}

/** Wait `delayMs` through the injected Timers. */
function delay(timers: Timers, delayMs: number): Promise<void> {
  return new Promise((resolve) => {
    timers.schedule(resolve, delayMs);
  });
}

/**
 * Collect `task.finished` notifications from the moment of subscription, so a task that
 * finishes before its request resolves is not missed.
 */
function createFinishedWatcher(deps: SubmitQueueDeps): {
  wait(taskId: string): Promise<FinishedTask | null>;
  close(): void;
} {
  const finished = new Map<string, FinishedTask>();
  let waiting: {
    taskId: string;
    resolve: (task: FinishedTask | null) => void;
  } | null = null;
  const unsubscribe = deps.onNotification((notification) => {
    const taskId = field(notification.params, "task_id");
    if (notification.method !== "task.finished" || typeof taskId !== "string") {
      return;
    }
    const task: FinishedTask = {
      succeeded: field(notification.params, "outcome") === "succeeded",
      result: field(notification.params, "result"),
      errorCode: field(field(notification.params, "error"), "code"),
    };
    // A waiter for this task settles at once; any other task is kept for a later wait.
    if (waiting?.taskId === taskId) {
      waiting.resolve(task);
      waiting = null;
    } else {
      finished.set(taskId, task);
    }
  });
  return {
    wait: (taskId) => {
      const early = finished.get(taskId);
      if (early !== undefined) {
        return Promise.resolve(early);
      }
      return new Promise((resolve) => {
        const timer = deps.timers.schedule(() => {
          waiting = null;
          resolve(null);
        }, SUBMIT_TASK_TIMEOUT_MS);
        waiting = {
          taskId,
          resolve: (task) => {
            timer.cancel();
            resolve(task);
          },
        };
      });
    },
    close: unsubscribe,
  };
}

/** Map a finished task to its reducer event. */
function finishedEvent(
  task: FinishedTask | null,
  capturedAt: string,
): SyncEvent {
  if (task === null) {
    return { type: "submit_failed", reason: "sidecar_unavailable" };
  }
  if (task.succeeded) {
    return {
      type: "submit_succeeded",
      result: {
        orders_created: count(field(task.result, "orders_created")),
        orders_updated: count(field(task.result, "orders_updated")),
      },
      at: capturedAt,
    };
  }
  // -32004 is an unknown payload shape; every other failure means the sidecar could not
  // complete the submission.
  const reason: SubmitFailureReason =
    task.errorCode === ErrorCode.inputParseError
      ? "unknown_shape"
      : "sidecar_unavailable";
  return { type: "submit_failed", reason };
}

/** Send the request, retrying busy replies; resolve with the task identifier or null. */
async function requestTask(deps: SubmitQueueDeps): Promise<string | null> {
  // Each attempt sends one request; a busy reply waits one interval before the next.
  for (let attempt = 1; attempt <= SUBMIT_MAX_ATTEMPTS; attempt += 1) {
    const outcome = await deps.sender.request(
      "orders.sync.submit",
      deps.params,
      { timeoutMs: SUBMIT_REQUEST_TIMEOUT_MS },
    );
    if (outcome.ok) {
      const taskId = field(outcome.result, "task_id");
      return typeof taskId === "string" ? taskId : null;
    }
    if (outcome.error.code !== ErrorCode.busy) {
      return null;
    }
    deps.dispatch({ type: "submit_busy" });
    if (attempt < SUBMIT_MAX_ATTEMPTS) {
      await delay(deps.timers, SUBMIT_RETRY_INTERVAL_MS);
    }
  }
  return null;
}

/**
 * Submit the captures of one sync and report the outcome as reducer events.
 *
 * @param deps The sender, notification source, timers, logger, dispatch, and params.
 * @returns Resolves after the final event was dispatched; never rejects.
 */
export async function submitCaptures(deps: SubmitQueueDeps): Promise<void> {
  const watcher = createFinishedWatcher(deps);
  try {
    const taskId = await requestTask(deps);
    let event: SyncEvent;
    if (taskId === null) {
      event = { type: "submit_failed", reason: "sidecar_unavailable" };
    } else {
      deps.dispatch({ type: "submit_started" });
      event = finishedEvent(
        await watcher.wait(taskId),
        deps.params.captured_at,
      );
    }
    deps.logger.info("Retailer submit finished.", {
      retailer: deps.params.retailer,
      captures: deps.params.captures.length,
      outcome: event.type === "submit_failed" ? event.reason : event.type,
    });
    deps.dispatch(event);
  } finally {
    watcher.close();
  }
}
