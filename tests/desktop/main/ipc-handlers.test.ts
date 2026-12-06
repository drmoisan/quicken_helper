import { FakeIpcMain } from "../support/fake-ipc-main";
import { createIpcHarness, readyStatus } from "../support/ipc-handlers-harness";
import { registerIpcHandlers } from "../../../desktop/main/ipc-handlers";
import type { SidecarStatus } from "../../../desktop/shared/ipc/bridge-api";
import {
  CHANNEL_GET_STATUS,
  CHANNEL_INVOKE,
  CHANNEL_OPEN_FILE,
  CHANNEL_RETAILER_SYNC,
  CHANNEL_SAVE_FILE,
} from "../../../desktop/shared/ipc/channels";
import type { RetailerSyncStatus } from "../../../desktop/shared/retailer-sync/sync-command";
import { initialSyncState } from "../../../desktop/shared/retailer-sync/sync-state";

const idleTarget: RetailerSyncStatus = {
  ...initialSyncState,
  retailer: "target",
};
const idleWalmart: RetailerSyncStatus = {
  ...initialSyncState,
  retailer: "walmart",
};

const untrustedOutcome = {
  ok: false,
  error: {
    code: -32600,
    message: "invalid request",
    data: { reason: "untrusted_sender" },
  },
};

describe("registerIpcHandlers invoke and status", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("rejects an untrusted sender on CHANNEL_INVOKE", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.untrusted(CHANNEL_INVOKE, "convert.run", {});

    // Assert
    expect(outcome).toEqual(untrustedOutcome);
    expect(harness.request).not.toHaveBeenCalled();
  });

  it("rejects an untrusted sender on CHANNEL_GET_STATUS", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.untrusted(CHANNEL_GET_STATUS);

    // Assert
    expect(outcome).toEqual(untrustedOutcome);
    expect(harness.getStatus).not.toHaveBeenCalled();
  });

  it("checks the sender before the method", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.untrusted(
      CHANNEL_INVOKE,
      "system.shutdown",
      5,
    );

    // Assert
    expect(outcome).toEqual(untrustedOutcome);
  });

  it("rejects a method outside the allowlist with -32601", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcomes = await Promise.all(
      [
        "system.shutdown",
        "system.handshake",
        "system.ping",
        "orders.sync.submit",
        "orders.sync.login_secret",
      ].map((method) => harness.trusted(CHANNEL_INVOKE, method, {})),
    );

    // Assert
    expect(outcomes).toHaveLength(5);
    for (const outcome of outcomes) {
      expect(outcome).toEqual({
        ok: false,
        error: { code: -32601, message: "method not found" },
      });
    }
    expect(harness.request).not.toHaveBeenCalled();
  });

  it("rejects an unknown method name with -32601", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcomes = await Promise.all([
      harness.trusted(CHANNEL_INVOKE, "unknown.method", {}),
      harness.trusted(CHANNEL_INVOKE, 42, {}),
    ]);

    // Assert
    expect(outcomes).toEqual([
      { ok: false, error: { code: -32601, message: "method not found" } },
      { ok: false, error: { code: -32601, message: "method not found" } },
    ]);
    expect(harness.request).not.toHaveBeenCalled();
  });

  it("rejects params null, an array, and a string with -32602 and accepts {}", async () => {
    // Arrange
    const harness = createIpcHarness();
    const invalid = [null, [], "text"];

    // Act
    const rejected = await Promise.all(
      invalid.map((params) =>
        harness.trusted(CHANNEL_INVOKE, "convert.run", params),
      ),
    );
    const accepted = await harness.trusted(CHANNEL_INVOKE, "convert.run", {});

    // Assert
    for (const outcome of rejected) {
      expect(outcome).toEqual({
        ok: false,
        error: { code: -32602, message: "invalid params" },
      });
    }
    expect(accepted).toEqual({ ok: true, result: { task_id: "t" } });
    expect(harness.request).toHaveBeenCalledTimes(1);
  });

  it("rejects with -32002 outside ready and degraded", async () => {
    // Arrange
    const statuses: SidecarStatus[] = [
      { state: "stopped" },
      { state: "starting", attempt: 1 },
      { state: "handshaking", attempt: 1 },
      { state: "restarting", attempt: 1, reason: "process_exit" },
      { state: "fatal", reason: "restart_limit_reached", detail: "d" },
      { state: "stopping" },
    ];

    // Act
    const results = await Promise.all(
      statuses.map(async (status) => {
        const harness = createIpcHarness({ status });
        const outcome = await harness.trusted(
          CHANNEL_INVOKE,
          "convert.run",
          {},
        );
        return { outcome, requests: harness.request.mock.calls.length };
      }),
    );

    // Assert
    results.forEach((result, index) => {
      expect(result.outcome).toEqual({
        ok: false,
        error: {
          code: -32002,
          message: "invalid_state",
          data: { state: statuses.at(index)?.state },
        },
      });
      expect(result.requests).toBe(0);
    });
  });

  it("returns the client outcome unchanged in ready", async () => {
    // Arrange
    const harness = createIpcHarness();
    const success = { ok: true, result: { pairs: [] } };
    const failure = {
      ok: false,
      error: {
        code: -32005,
        message: "task_not_found",
        data: { task_id: "x" },
      },
    };
    harness.request
      .mockResolvedValueOnce(success)
      .mockResolvedValueOnce(failure);

    // Act
    const first = await harness.trusted(
      CHANNEL_INVOKE,
      "match.transactions.list",
      {},
    );
    const second = await harness.trusted(CHANNEL_INVOKE, "task.cancel", {
      task_id: "x",
    });

    // Assert
    expect(first).toBe(success);
    expect(second).toBe(failure);
  });

  it("allows a call in degraded state", async () => {
    // Arrange
    const harness = createIpcHarness({
      status: { state: "degraded", missedPings: 1 },
    });

    // Act
    const outcome = await harness.trusted(CHANNEL_INVOKE, "convert.run", {});

    // Assert
    expect(outcome).toEqual({ ok: true, result: { task_id: "t" } });
    expect(harness.request).toHaveBeenCalledTimes(1);
  });

  it("registers exactly the five renderer-to-main channels", () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const channels = [...harness.ipcMain.channels].sort();

    // Assert
    expect(channels).toEqual(
      [
        CHANNEL_INVOKE,
        CHANNEL_GET_STATUS,
        CHANNEL_OPEN_FILE,
        CHANNEL_SAVE_FILE,
        CHANNEL_RETAILER_SYNC,
      ].sort(),
    );
  });

  it("issues requests with the default requestTimeoutMs", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    await harness.trusted(CHANNEL_INVOKE, "convert.run", { input_path: "a" });

    // Assert
    expect(harness.request).toHaveBeenCalledWith(
      "convert.run",
      { input_path: "a" },
      { timeoutMs: 30000 },
    );
  });

  it("issues requests with the configured requestTimeoutMs", async () => {
    // Arrange
    const harness = createIpcHarness({ requestTimeoutMs: 1234 });

    // Act
    await harness.trusted(CHANNEL_INVOKE, "convert.run", {});

    // Assert
    expect(harness.request).toHaveBeenCalledWith(
      "convert.run",
      {},
      { timeoutMs: 1234 },
    );
  });

  it("returns the lifecycle status on CHANNEL_GET_STATUS", async () => {
    // Arrange
    const stopped = createIpcHarness({ status: { state: "stopped" } });
    const ready = createIpcHarness();

    // Act
    const outcomes = [
      await stopped.trusted(CHANNEL_GET_STATUS),
      await ready.trusted(CHANNEL_GET_STATUS),
    ];

    // Assert
    expect(outcomes).toEqual([
      { ok: true, result: { state: "stopped" } },
      { ok: true, result: readyStatus },
    ]);
  });

  it("handlers resolve and never reject", async () => {
    // Arrange
    const ipcMain = new FakeIpcMain();
    const thrower = (): never => {
      throw new Error("unexpected");
    };
    registerIpcHandlers({
      ipcMain,
      isTrustedSender: () => true,
      client: { request: jest.fn(thrower) },
      lifecycle: { getStatus: () => readyStatus },
      dialogs: { openFile: jest.fn(thrower), saveFile: jest.fn(thrower) },
      retailerControllers: {
        target: { dispatch: thrower, status: idleTarget },
        walmart: { dispatch: thrower, status: idleWalmart },
      },
    });
    const harness = createIpcHarness({ status: { state: "stopped" } });

    // Act
    const outcomes = await Promise.all([
      ipcMain.invoke(
        CHANNEL_INVOKE,
        { sender: 1, senderFrame: null },
        "convert.run",
        {},
      ),
      ipcMain.invoke(CHANNEL_GET_STATUS, { sender: 1, senderFrame: null }),
      harness.trusted(CHANNEL_INVOKE, "nope", {}),
      harness.untrusted(CHANNEL_OPEN_FILE, {}),
      harness.trusted(CHANNEL_SAVE_FILE, null),
      ipcMain.invoke(
        CHANNEL_RETAILER_SYNC,
        { sender: 1, senderFrame: null },
        { action: "start", retailer: "target" },
      ),
      harness.trusted(CHANNEL_RETAILER_SYNC, null),
    ]);

    // Assert
    expect(outcomes[0]).toMatchObject({
      ok: false,
      error: {
        code: -32603,
        data: { reason: "handler_failed", detail: "unexpected" },
      },
    });
    for (const outcome of outcomes) {
      expect(outcome).toHaveProperty("ok");
    }
  });

  it("records a non-Error throw as text", async () => {
    // Arrange
    const ipcMain = new FakeIpcMain();
    registerIpcHandlers({
      ipcMain,
      isTrustedSender: () => true,
      client: {
        request: () => {
          // eslint-disable-next-line @typescript-eslint/only-throw-error -- the test covers a collaborator that throws a non-Error value.
          throw "broken";
        },
      },
      lifecycle: { getStatus: () => readyStatus },
      dialogs: { openFile: jest.fn(), saveFile: jest.fn() },
      retailerControllers: {
        target: { dispatch: jest.fn(), status: idleTarget },
        walmart: { dispatch: jest.fn(), status: idleWalmart },
      },
    });

    // Act
    const outcome = await ipcMain.invoke(
      CHANNEL_INVOKE,
      { sender: 1, senderFrame: null },
      "convert.run",
      {},
    );

    // Assert
    expect(outcome).toMatchObject({ error: { data: { detail: "broken" } } });
  });
});
