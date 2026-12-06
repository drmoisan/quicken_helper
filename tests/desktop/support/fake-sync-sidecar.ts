import type {
  RequestOptions,
  RequestSender,
} from "../../../desktop/main/json-rpc-client";
import type { InvokeOutcome } from "../../../desktop/shared/ipc/bridge-api";
import type { JsonRpcNotification } from "../../../desktop/shared/protocol/json-rpc";

/** One recorded sidecar request. */
export interface RecordedRequest {
  readonly method: string;
  readonly params: unknown;
  readonly options: RequestOptions;
}

/** A reply rule: the outcome for one method, used for every request of that method. */
export type ReplyFor = (
  method: string,
  params: unknown,
) => InvokeOutcome<unknown>;

/**
 * Fake sidecar for the sync engine: records requests, answers with a reply function or a
 * queue per method, and lets a test deliver `task.finished` notifications.
 */
export class FakeSyncSidecar implements RequestSender {
  readonly requests: RecordedRequest[] = [];
  private readonly queued = new Map<string, InvokeOutcome<unknown>[]>();
  private readonly listeners = new Set<
    (notification: JsonRpcNotification) => void
  >();
  private nextTask = 1;

  /** Queue replies for a method; the last queued reply repeats. */
  reply(method: string, ...outcomes: InvokeOutcome<unknown>[]): void {
    this.queued.set(method, outcomes);
  }

  request(
    method: string,
    params: unknown,
    options: RequestOptions,
  ): Promise<InvokeOutcome<unknown>> {
    this.requests.push({ method, params, options });
    const queue = this.queued.get(method);
    if (queue !== undefined && queue.length > 0) {
      const outcome = queue.length > 1 ? queue.shift() : queue[0];
      if (outcome !== undefined) {
        return Promise.resolve(outcome);
      }
    }
    // A submit without a queued reply starts a numbered task.
    if (method === "orders.sync.submit") {
      const taskId = `task-${String(this.nextTask)}`;
      this.nextTask += 1;
      return Promise.resolve({ ok: true, result: { task_id: taskId } });
    }
    return Promise.resolve({
      ok: false,
      error: { code: -32601, message: "method not found" },
    });
  }

  /** Register a notification listener, as `JsonRpcClient.onNotification` does. */
  readonly onNotification = (
    listener: (notification: JsonRpcNotification) => void,
  ): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  /** The number of registered notification listeners. */
  get listenerCount(): number {
    return this.listeners.size;
  }

  /** Deliver a `task.finished` notification. */
  finish(params: Record<string, unknown>): void {
    for (const listener of [...this.listeners]) {
      listener({ jsonrpc: "2.0", method: "task.finished", params });
    }
  }

  /** Deliver a succeeded `task.finished` with the given counts. */
  succeed(taskId: string, created: number, updated: number): void {
    this.finish({
      task_id: taskId,
      outcome: "succeeded",
      result: {
        retailer: "target",
        orders_parsed: created + updated,
        orders_created: created,
        orders_updated: updated,
        orders_unchanged: 0,
        orders_before_start_date: 0,
        orders_not_imported: 0,
        not_imported: [],
      },
    });
  }

  /** The methods requested so far. */
  get methods(): string[] {
    return this.requests.map((request) => request.method);
  }
}

/** A busy reply. */
export const BUSY: InvokeOutcome<unknown> = {
  ok: false,
  error: { code: -32007, message: "busy" },
};
