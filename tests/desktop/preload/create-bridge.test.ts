import { FakeIpcRenderer } from "../support/fake-ipc-renderer";
import { createBridge } from "../../../desktop/preload/create-bridge";
import type {
  ProtocolNotification,
  SidecarStatus,
} from "../../../desktop/shared/ipc/bridge-api";
import {
  CHANNEL_GET_STATUS,
  CHANNEL_INVOKE,
  CHANNEL_NOTIFICATION,
  CHANNEL_OPEN_FILE,
  CHANNEL_SAVE_FILE,
  CHANNEL_STATUS,
} from "../../../desktop/shared/ipc/channels";

const failure = {
  ok: false,
  error: { code: -32603, message: "internal error", data: { reason: "x" } },
};

/** A bridge over a fresh fake ipcRenderer. */
function setup(): {
  ipc: FakeIpcRenderer;
  bridge: ReturnType<typeof createBridge>;
} {
  const ipc = new FakeIpcRenderer();
  return { ipc, bridge: createBridge(ipc) };
}

describe("createBridge", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("exposes exactly the six members", () => {
    // Arrange
    const { bridge } = setup();

    // Act
    const members = Object.keys(bridge).sort();

    // Assert
    expect(members).toEqual(
      [
        "invoke",
        "onNotification",
        "onStatus",
        "getStatus",
        "openFile",
        "saveFile",
      ].sort(),
    );
  });

  it("invoke returns the CHANNEL_INVOKE outcome unchanged", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    const success = { ok: true, result: { task_id: "t" } };

    // Act
    ipc.reply(CHANNEL_INVOKE, success);
    const first = await bridge.invoke("convert.run", { input_path: "a" });
    ipc.reply(CHANNEL_INVOKE, failure);
    const second = await bridge.invoke("convert.run", {});

    // Assert
    expect(first).toBe(success);
    expect(second).toBe(failure);
    expect(ipc.invokeCalls.at(0)).toEqual({
      channel: CHANNEL_INVOKE,
      args: ["convert.run", { input_path: "a" }],
    });
  });

  it("invoke rejects a malformed reply", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    ipc.reply(CHANNEL_INVOKE, { ok: "yes" });

    // Act
    const result = bridge.invoke("convert.run", {});

    // Assert
    await expect(result).rejects.toThrow(
      `${CHANNEL_INVOKE} returned a malformed reply.`,
    );
  });

  it("getStatus resolves the CHANNEL_GET_STATUS result", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    const status: SidecarStatus = { state: "degraded", missedPings: 1 };
    ipc.reply(CHANNEL_GET_STATUS, { ok: true, result: status });

    // Act
    const result = await bridge.getStatus();

    // Assert
    expect(result).toEqual(status);
    expect(ipc.invokeCalls).toEqual([
      { channel: CHANNEL_GET_STATUS, args: [] },
    ]);
  });

  it("getStatus rejects with the error code", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    ipc.reply(CHANNEL_GET_STATUS, failure);

    // Act
    const result = bridge.getStatus();

    // Assert
    await expect(result).rejects.toThrow(
      `${CHANNEL_GET_STATUS} failed with code -32603: internal error`,
    );
  });

  it("getStatus rejects a malformed reply or result", async () => {
    // Arrange
    const { ipc, bridge } = setup();

    // Act
    ipc.reply(CHANNEL_GET_STATUS, "text");
    const reply = bridge.getStatus();
    ipc.reply(CHANNEL_GET_STATUS, { ok: false, error: { code: "x" } });
    const error = bridge.getStatus();
    ipc.reply(CHANNEL_GET_STATUS, { ok: true, result: { state: "unknown" } });
    const result = bridge.getStatus();

    // Assert
    await expect(reply).rejects.toThrow("returned a malformed reply.");
    await expect(error).rejects.toThrow("returned a malformed reply.");
    await expect(result).rejects.toThrow("returned a malformed result.");
  });

  it("openFile resolves the CHANNEL_OPEN_FILE result including null", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    const options = { title: "Open", multiple: true };

    // Act
    ipc.reply(CHANNEL_OPEN_FILE, { ok: true, result: ["a.qif", "b.qif"] });
    const selected = await bridge.openFile(options);
    ipc.reply(CHANNEL_OPEN_FILE, { ok: true, result: null });
    const canceled = await bridge.openFile({});

    // Assert
    expect(selected).toEqual(["a.qif", "b.qif"]);
    expect(canceled).toBeNull();
    expect(ipc.invokeCalls.at(0)).toEqual({
      channel: CHANNEL_OPEN_FILE,
      args: [options],
    });
  });

  it("openFile rejects with the error code", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    ipc.reply(CHANNEL_OPEN_FILE, failure);

    // Act
    const result = bridge.openFile({});

    // Assert
    await expect(result).rejects.toThrow(
      `${CHANNEL_OPEN_FILE} failed with code -32603: internal error`,
    );
  });

  it("openFile rejects a result that is not a path list", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    ipc.reply(CHANNEL_OPEN_FILE, { ok: true, result: ["a.qif", 3] });

    // Act
    const result = bridge.openFile({});

    // Assert
    await expect(result).rejects.toThrow("returned a malformed result.");
  });

  it("saveFile resolves the CHANNEL_SAVE_FILE result including null", async () => {
    // Arrange
    const { ipc, bridge } = setup();

    // Act
    ipc.reply(CHANNEL_SAVE_FILE, { ok: true, result: "out.qif" });
    const selected = await bridge.saveFile({ title: "Save" });
    ipc.reply(CHANNEL_SAVE_FILE, { ok: true, result: null });
    const canceled = await bridge.saveFile({});

    // Assert
    expect(selected).toBe("out.qif");
    expect(canceled).toBeNull();
  });

  it("saveFile rejects with the error code", async () => {
    // Arrange
    const { ipc, bridge } = setup();
    ipc.reply(CHANNEL_SAVE_FILE, {
      ok: false,
      error: { code: -32602, message: "invalid params" },
    });

    // Act
    const result = bridge.saveFile({});

    // Assert
    await expect(result).rejects.toThrow(
      `${CHANNEL_SAVE_FILE} failed with code -32602: invalid params`,
    );
  });

  it("onNotification passes only the CHANNEL_NOTIFICATION payload", () => {
    // Arrange
    const { ipc, bridge } = setup();
    const listener = jest.fn<undefined, [ProtocolNotification]>();
    const payload = {
      method: "task.progress",
      params: { task_id: "t", fraction: 0.5 },
    };
    bridge.onNotification(listener);

    // Act
    ipc.emit(CHANNEL_NOTIFICATION, payload);

    // Assert
    expect(listener.mock.calls).toEqual([[payload]]);
  });

  it("onStatus passes only the CHANNEL_STATUS payload", () => {
    // Arrange
    const { ipc, bridge } = setup();
    const listener = jest.fn<undefined, [SidecarStatus]>();
    bridge.onStatus(listener);

    // Act
    ipc.emit(CHANNEL_STATUS, { state: "ready" });

    // Assert
    expect(listener.mock.calls).toEqual([[{ state: "ready" }]]);
  });

  it("drops a listener payload that does not have the channel shape", () => {
    // Arrange
    const { ipc, bridge } = setup();
    const onNotification = jest.fn<undefined, [ProtocolNotification]>();
    const onStatus = jest.fn<undefined, [SidecarStatus]>();
    bridge.onNotification(onNotification);
    bridge.onStatus(onStatus);

    // Act
    ipc.emit(CHANNEL_NOTIFICATION, { method: "system.debug", params: {} });
    ipc.emit(CHANNEL_NOTIFICATION, { method: "task.progress", params: 1 });
    ipc.emit(CHANNEL_NOTIFICATION, "text");
    ipc.emit(CHANNEL_STATUS, { state: "unknown" });

    // Assert
    expect(onNotification).not.toHaveBeenCalled();
    expect(onStatus).not.toHaveBeenCalled();
  });

  it("unsubscribe removes the same wrapper", () => {
    // Arrange
    const { ipc, bridge } = setup();
    const offNotification = bridge.onNotification(jest.fn());
    const offStatus = bridge.onStatus(jest.fn());
    const notificationWrapper = ipc.listenersOf(CHANNEL_NOTIFICATION).at(0);
    const statusWrapper = ipc.listenersOf(CHANNEL_STATUS).at(0);

    // Act
    offNotification();
    offStatus();

    // Assert
    expect(ipc.removed).toEqual([
      { channel: CHANNEL_NOTIFICATION, listener: notificationWrapper },
      { channel: CHANNEL_STATUS, listener: statusWrapper },
    ]);
    expect(ipc.listenersOf(CHANNEL_NOTIFICATION)).toEqual([]);
    expect(ipc.listenersOf(CHANNEL_STATUS)).toEqual([]);
  });
});
