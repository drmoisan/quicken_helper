import {
  errorOutcome,
  JsonRpcClient,
} from "../../../desktop/main/json-rpc-client";
import type { InvokeOutcome } from "../../../desktop/shared/ipc/bridge-api";
import { ERROR_MESSAGES } from "../../../desktop/shared/protocol/v1-methods";
import {
  createFakeLogger,
  type FakeLogger,
} from "../support/fake-child-process";
import {
  FakeScheduler,
  flushPromises,
  trackPromise,
} from "../support/fake-scheduler";

describe("JsonRpcClient", () => {
  let scheduler: FakeScheduler;
  let logger: FakeLogger;
  let written: string[];
  let client: JsonRpcClient;

  beforeEach(() => {
    scheduler = new FakeScheduler();
    logger = createFakeLogger();
    written = [];
    client = new JsonRpcClient({
      write: (line) => written.push(line),
      timers: scheduler,
      logger,
    });
  });

  afterEach(() => {
    jest.restoreAllMocks();
    jest.resetAllMocks();
  });

  /** Parse the id of the written line at `index`. */
  function writtenId(index: number): unknown {
    const parsed: unknown = JSON.parse(written.at(index) ?? "null");
    return typeof parsed === "object" && parsed !== null && "id" in parsed
      ? parsed.id
      : undefined;
  }

  /** Track the outcome of a request promise. */
  function track(promise: Promise<InvokeOutcome<unknown>>): {
    readonly outcome: InvokeOutcome<unknown> | undefined;
  } {
    const tracked = trackPromise(promise);
    return {
      get outcome() {
        return tracked.value;
      },
    };
  }

  it("assigns increasing integer request ids", () => {
    // Arrange
    const options = { timeoutMs: 1000 };

    // Act
    void client.request("system.ping", {}, options);
    void client.request("task.cancel", { task_id: "t" }, options);
    void client.request("system.ping", {}, options);

    // Assert
    const ids = [writtenId(0), writtenId(1), writtenId(2)];
    expect(written).toHaveLength(3);
    expect(ids.every((id) => Number.isInteger(id))).toBe(true);
    expect(ids).toEqual([1, 2, 3]);
    expect(written[1]).toBe(
      '{"jsonrpc":"2.0","id":2,"method":"task.cancel","params":{"task_id":"t"}}\n',
    );
  });

  it("correlates out-of-order responses by id", async () => {
    // Arrange
    const first = track(client.request("a.one", {}, { timeoutMs: 1000 }));
    const second = track(client.request("a.two", {}, { timeoutMs: 1000 }));

    // Act
    client.handleLine('{"jsonrpc":"2.0","id":2,"result":{"n":2}}');
    client.handleLine('{"jsonrpc":"2.0","id":1,"result":{"n":1}}');
    await flushPromises();

    // Assert
    expect(first.outcome).toEqual({ ok: true, result: { n: 1 } });
    expect(second.outcome).toEqual({ ok: true, result: { n: 2 } });
    expect(client.pendingCount).toBe(0);
  });

  it("times out at timeoutMs and not before", async () => {
    // Arrange
    const pending = track(client.request("a.slow", {}, { timeoutMs: 500 }));

    // Act
    scheduler.advanceBy(499);
    await flushPromises();
    const before = pending.outcome;
    scheduler.advanceBy(1);
    await flushPromises();

    // Assert
    expect(before).toBeUndefined();
    expect(pending.outcome).toEqual({
      ok: false,
      error: {
        code: -32603,
        message: "internal error",
        data: { reason: "request_timeout", method: "a.slow" },
      },
    });
  });

  it("passes a sidecar error response through unchanged", async () => {
    // Arrange
    const pending = track(client.request("a.fail", {}, { timeoutMs: 1000 }));
    const error = { code: -32003, message: "io_error", data: { detail: "x" } };

    // Act
    client.handleLine(JSON.stringify({ jsonrpc: "2.0", id: 1, error }));
    await flushPromises();

    // Assert
    expect(pending.outcome).toEqual({ ok: false, error });
  });

  it("logs malformed lines at warn and drops them", () => {
    // Arrange
    const line = "{not json";

    // Act
    client.handleLine(line);
    client.handleLine('{"jsonrpc":"2.0","result":{}}');

    // Assert
    // Only the line length is logged, never the line text (risk K8).
    expect(logger.warn).toHaveBeenCalledWith(
      "Dropped a malformed sidecar line.",
      { length: line.length },
    );
    expect(logger.warn).toHaveBeenCalledWith(
      "Dropped an unrecognized sidecar message.",
      { length: '{"jsonrpc":"2.0","result":{}}'.length },
    );
    expect(JSON.stringify(logger.warn.mock.calls)).not.toContain("not json");
    expect(JSON.stringify(logger.warn.mock.calls)).not.toContain("result");
  });

  it("logs unknown ids at warn and drops them", () => {
    // Arrange
    void client.request("a.one", {}, { timeoutMs: 1000 });

    // Act
    client.handleLine('{"jsonrpc":"2.0","id":99,"result":{}}');
    client.handleLine('{"jsonrpc":"2.0","id":"1","result":{}}');

    // Assert
    expect(logger.warn).toHaveBeenCalledTimes(2);
    expect(logger.warn).toHaveBeenCalledWith(
      "Dropped a sidecar response with an unknown id.",
      { id: 99 },
    );
    expect(client.pendingCount).toBe(1);
  });

  it("dispatches notifications", () => {
    // Arrange
    const received: unknown[] = [];
    const unsubscribe = client.onNotification((notification) =>
      received.push(notification),
    );
    const line =
      '{"jsonrpc":"2.0","method":"task.progress","params":{"task_id":"t"}}';

    // Act
    client.handleLine(line);
    unsubscribe();
    client.handleLine(line);

    // Assert
    expect(received).toEqual([
      { jsonrpc: "2.0", method: "task.progress", params: { task_id: "t" } },
    ]);
  });

  it("rejectAll resolves every pending request with sidecar_exited", async () => {
    // Arrange
    const first = track(client.request("a.one", {}, { timeoutMs: 1000 }));
    const second = track(client.request("a.two", {}, { timeoutMs: 1000 }));

    // Act
    client.rejectAll("sidecar_exited");
    await flushPromises();
    scheduler.advanceBy(1000);

    // Assert
    expect(first.outcome).toEqual(
      errorOutcome(-32603, { reason: "sidecar_exited", method: "a.one" }),
    );
    expect(second.outcome).toMatchObject({
      ok: false,
      error: { code: -32603, data: { reason: "sidecar_exited" } },
    });
    expect(client.pendingCount).toBe(0);
  });

  it("resolves with write_failed when the writer throws", async () => {
    // Arrange
    const failing = new JsonRpcClient({
      write: () => {
        throw new Error("EPIPE");
      },
      timers: scheduler,
      logger,
    });

    // Act
    const outcome = await failing.request("a.one", {}, { timeoutMs: 1000 });

    // Assert
    expect(outcome).toEqual(
      errorOutcome(-32603, {
        reason: "write_failed",
        method: "a.one",
        detail: "EPIPE",
      }),
    );
  });

  it("records a non-Error write failure as text", async () => {
    // Arrange
    const failing = new JsonRpcClient({
      write: () => {
        // eslint-disable-next-line @typescript-eslint/only-throw-error -- the test covers a writer that throws a non-Error value.
        throw "closed";
      },
      timers: scheduler,
      logger,
    });

    // Act
    const outcome = await failing.request("a.one", {}, { timeoutMs: 1000 });

    // Assert
    expect(outcome).toMatchObject({ error: { data: { detail: "closed" } } });
  });

  it("ignores a timeout that fires after the response settled the request", async () => {
    // Arrange
    const late: (() => void)[] = [];
    const uncancellable = new JsonRpcClient({
      write: () => undefined,
      timers: {
        // A timer whose cancel has no effect, as when a timeout races the response.
        schedule: (callback) => {
          late.push(callback);
          return { cancel: () => undefined };
        },
      },
      logger,
    });
    const pending = track(
      uncancellable.request("a.one", {}, { timeoutMs: 10 }),
    );
    uncancellable.handleLine('{"jsonrpc":"2.0","id":1,"result":{"n":1}}');

    // Act
    for (const callback of late) {
      callback();
    }
    await flushPromises();

    // Assert
    expect(pending.outcome).toEqual({ ok: true, result: { n: 1 } });
    expect(uncancellable.pendingCount).toBe(0);
  });

  it("errorOutcome falls back to internal error for a code without a message", () => {
    // Arrange
    jest.spyOn(ERROR_MESSAGES, "get").mockReturnValueOnce(undefined);

    // Act
    const outcome = errorOutcome(-32601);

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32601, message: "internal error" },
    });
  });

  it("errorOutcome omits data when none is given", () => {
    // Arrange
    const code = -32601;

    // Act
    const outcome = errorOutcome(code);

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32601, message: "method not found" },
    });
  });
});
