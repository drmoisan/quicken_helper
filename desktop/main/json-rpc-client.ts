import type { InvokeOutcome } from "../shared/ipc/bridge-api";
import {
  isNotification,
  isResponse,
  type JsonRpcNotification,
  type JsonRpcResponse,
} from "../shared/protocol/json-rpc";
import {
  ERROR_MESSAGES,
  ErrorCode,
  type ErrorCodeValue,
} from "../shared/protocol/v1-methods";
import type { Logger, TimerHandle, Timers } from "./ports";

/** Per-request options. */
export interface RequestOptions {
  /** Milliseconds before the request resolves with the `request_timeout` outcome. */
  readonly timeoutMs: number;
}

/** Why the shell failed a request with -32603 instead of forwarding a sidecar answer. */
export type InternalErrorReason =
  "request_timeout" | "sidecar_exited" | "write_failed";

/** Anything that can send a sidecar request; the IPC handlers depend on this only. */
export interface RequestSender {
  request(
    method: string,
    params: unknown,
    options: RequestOptions,
  ): Promise<InvokeOutcome<unknown>>;
}

/** Collaborators of a JsonRpcClient. */
export interface JsonRpcClientDeps {
  /** Writes one complete NDJSON line to the sidecar standard input. */
  readonly write: (line: string) => void;
  readonly timers: Timers;
  readonly logger: Logger;
}

/**
 * Build a shell error outcome with the fixed D4 message of `code`.
 *
 * @param code The D4 error code.
 * @param data Optional structured detail, for example `{ reason }`.
 * @returns The failed InvokeOutcome.
 */
export function errorOutcome(
  code: ErrorCodeValue,
  data?: unknown,
): InvokeOutcome<never> {
  const message = ERROR_MESSAGES.get(code) ?? "internal error";
  return data === undefined
    ? { ok: false, error: { code, message } }
    : { ok: false, error: { code, message, data } };
}

interface PendingRequest {
  readonly method: string;
  readonly timer: TimerHandle;
  readonly resolve: (outcome: InvokeOutcome<unknown>) => void;
}

/**
 * JSON-RPC 2.0 client over newline-delimited JSON.
 *
 * It assigns increasing integer ids, correlates responses by id, resolves every request
 * with an InvokeOutcome and never rejects, times requests out through the injected
 * Timers, logs and drops malformed lines and unknown ids, and dispatches notifications.
 */
export class JsonRpcClient implements RequestSender {
  private readonly deps: JsonRpcClientDeps;
  private readonly pending = new Map<number, PendingRequest>();
  private readonly listeners = new Set<
    (notification: JsonRpcNotification) => void
  >();
  private nextId = 1;

  /**
   * @param deps The line writer, timers, and logger.
   */
  constructor(deps: JsonRpcClientDeps) {
    this.deps = deps;
  }

  /** The number of requests still waiting for a response. */
  get pendingCount(): number {
    return this.pending.size;
  }

  /**
   * Send one request and resolve with its outcome.
   *
   * @param method The method name.
   * @param params The request parameters.
   * @param options The request timeout.
   * @returns The sidecar result or error, or a shell -32603 outcome; never rejects.
   */
  request(
    method: string,
    params: unknown,
    options: RequestOptions,
  ): Promise<InvokeOutcome<unknown>> {
    const id = this.nextId;
    this.nextId += 1;
    return new Promise((resolve) => {
      const timer = this.deps.timers.schedule(() => {
        this.settle(
          id,
          errorOutcome(ErrorCode.internalError, {
            reason: "request_timeout",
            method,
          }),
        );
      }, options.timeoutMs);
      this.pending.set(id, { method, timer, resolve });
      try {
        this.deps.write(
          `${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`,
        );
      } catch (error) {
        // The sidecar input is closed or broken; the request cannot be delivered.
        this.settle(
          id,
          errorOutcome(ErrorCode.internalError, {
            reason: "write_failed",
            method,
            detail: error instanceof Error ? error.message : String(error),
          }),
        );
      }
    });
  }

  /**
   * Handle one line read from the sidecar standard output.
   *
   * @param line One NDJSON line without its line ending.
   */
  handleLine(line: string): void {
    let message: unknown;
    try {
      message = JSON.parse(line);
    } catch {
      // Only the length is logged: a line can hold a login secret (risk K8).
      this.deps.logger.warn("Dropped a malformed sidecar line.", {
        length: line.length,
      });
      return;
    }
    // Responses settle a pending request, notifications go to listeners, and any other
    // message shape is logged and dropped.
    if (isResponse(message)) {
      this.handleResponse(message);
    } else if (isNotification(message)) {
      for (const listener of this.listeners) {
        listener(message);
      }
    } else {
      this.deps.logger.warn("Dropped an unrecognized sidecar message.", {
        length: line.length,
      });
    }
  }

  /**
   * Register a notification listener.
   *
   * @param listener Receives each notification.
   * @returns A function that removes the listener.
   */
  onNotification(
    listener: (notification: JsonRpcNotification) => void,
  ): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /**
   * Resolve every pending request with -32603 and the given reason.
   *
   * @param reason The reason recorded in `data.reason`, for example `sidecar_exited`.
   */
  rejectAll(reason: InternalErrorReason): void {
    // Copy the ids first, because settle removes entries from the map.
    for (const [id, pending] of [...this.pending]) {
      this.settle(
        id,
        errorOutcome(ErrorCode.internalError, {
          reason,
          method: pending.method,
        }),
      );
    }
  }

  /** Settle the pending request of a response, or log and drop an unknown id. */
  private handleResponse(response: JsonRpcResponse): void {
    const id = response.id;
    if (typeof id !== "number" || !this.pending.has(id)) {
      this.deps.logger.warn("Dropped a sidecar response with an unknown id.", {
        id,
      });
      return;
    }
    // A sidecar error response passes through unchanged (code, message, and data).
    this.settle(
      id,
      "error" in response
        ? { ok: false, error: response.error }
        : { ok: true, result: response.result },
    );
  }

  /** Resolve and forget one pending request; a second settle has no effect. */
  private settle(id: number, outcome: InvokeOutcome<unknown>): void {
    const pending = this.pending.get(id);
    if (pending === undefined) {
      return;
    }
    this.pending.delete(id);
    pending.timer.cancel();
    pending.resolve(outcome);
  }
}
