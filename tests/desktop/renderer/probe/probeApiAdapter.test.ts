import type { ProbeNotification } from "../../../../desktop/renderer/probe/probeApi";
import {
  createProbeApiAdapter,
  REQUEST_NOT_SENT_MESSAGE,
} from "../../../../desktop/renderer/probe/probeApiAdapter";
import {
  QDX_DIALOG_OPTIONS,
  REPORT_DIALOG_OPTIONS,
} from "../../../../desktop/renderer/probe/probeParams";
import type {
  OpenFileOptions,
  QuickenHelperApi,
  SaveFileOptions,
  SidecarStatus,
} from "../../../../desktop/shared/ipc/bridge-api";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";

/** A bridge whose dialogs resolve to the given values and record their options. */
function bridgeWithDialogs(
  openResult: string[] | null,
  saveResult: string | null,
): {
  fake: FakeQuickenHelperApi;
  bridge: QuickenHelperApi;
  openFile: jest.Mock<Promise<string[] | null>, [OpenFileOptions]>;
  saveFile: jest.Mock<Promise<string | null>, [SaveFileOptions]>;
} {
  const fake = new FakeQuickenHelperApi();
  const openFile = jest.fn<Promise<string[] | null>, [OpenFileOptions]>(() =>
    Promise.resolve(openResult),
  );
  const saveFile = jest.fn<Promise<string | null>, [SaveFileOptions]>(() =>
    Promise.resolve(saveResult),
  );
  const bridge: QuickenHelperApi = {
    invoke: fake.invoke,
    onNotification: fake.onNotification,
    onStatus: fake.onStatus,
    getStatus: fake.getStatus,
    openFile,
    saveFile,
    retailerSync: fake.retailerSync,
    onRetailerSyncStatus: fake.onRetailerSyncStatus,
  };
  return { fake, bridge, openFile, saveFile };
}

describe("createProbeApiAdapter invoke", () => {
  it("forwards the method and params and returns the outcome unchanged", async () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    fake.invoke.mockResolvedValueOnce({ ok: true, result: { task_id: "t9" } });
    const api = createProbeApiAdapter(fake);

    // Act
    const outcome = await api.invoke("probe.run", { qdx_path: "in.qdx" });

    // Assert
    expect(fake.invoke).toHaveBeenCalledWith("probe.run", {
      qdx_path: "in.qdx",
    });
    expect(outcome).toEqual({ ok: true, result: { task_id: "t9" } });
  });

  it("maps a rejected invocation to internal error -32603", async () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    fake.invoke.mockRejectedValueOnce(new Error("closed"));
    const api = createProbeApiAdapter(fake);

    // Act
    const outcome = await api.invoke("task.cancel", { task_id: "t1" });

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32603, message: REQUEST_NOT_SENT_MESSAGE },
    });
  });
});

describe("createProbeApiAdapter notifications", () => {
  it("maps progress, success, and failure notifications", () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    const received: ProbeNotification[] = [];
    const stop = createProbeApiAdapter(fake).onNotification((notification) => {
      received.push(notification);
    });

    // Act
    fake.emitNotification({
      method: "task.progress",
      params: { task_id: "t1", fraction: 0.5, message: "Reading" },
    });
    fake.emitNotification({
      method: "task.finished",
      params: { task_id: "t1", outcome: "succeeded", result: { a: 1 } },
    });
    fake.emitNotification({
      method: "task.finished",
      params: {
        task_id: "t1",
        outcome: "failed",
        error: { code: -32603, message: "bad archive" },
      },
    });
    stop();

    // Assert
    expect(received).toEqual([
      { kind: "progress", taskId: "t1", fraction: 0.5, message: "Reading" },
      {
        kind: "finished",
        taskId: "t1",
        outcome: "succeeded",
        result: { a: 1 },
      },
      {
        kind: "finished",
        taskId: "t1",
        outcome: "failed",
        error: { code: -32603, message: "bad archive" },
      },
    ]);
    expect(fake.notificationListeners.size).toBe(0);
  });
});

describe("createProbeApiAdapter dialogs", () => {
  it("returns the first chosen input path and passes the options", async () => {
    // Arrange
    const { bridge, openFile } = bridgeWithDialogs(["C:\\data\\in.qdx"], null);
    const api = createProbeApiAdapter(bridge);

    // Act
    const path = await api.selectInputFile(QDX_DIALOG_OPTIONS);

    // Assert
    expect(path).toBe("C:\\data\\in.qdx");
    expect(openFile).toHaveBeenCalledWith(QDX_DIALOG_OPTIONS);
  });

  it.each([
    ["a dismissed dialog", null],
    ["an empty selection", []],
  ])("returns null for %s", async (_label, openResult) => {
    // Arrange
    const { bridge } = bridgeWithDialogs(openResult, null);

    // Act
    const path =
      await createProbeApiAdapter(bridge).selectInputFile(QDX_DIALOG_OPTIONS);

    // Assert
    expect(path).toBeNull();
  });

  it("returns the chosen output path and passes the options", async () => {
    // Arrange
    const { bridge, saveFile } = bridgeWithDialogs(null, "C:\\out\\report.txt");
    const api = createProbeApiAdapter(bridge);

    // Act
    const path = await api.selectOutputFile(REPORT_DIALOG_OPTIONS);

    // Assert
    expect(path).toBe("C:\\out\\report.txt");
    expect(saveFile).toHaveBeenCalledWith(REPORT_DIALOG_OPTIONS);
  });
});

describe("createProbeApiAdapter status", () => {
  const cases: [SidecarStatus, string][] = [
    [{ state: "ready", protocolVersion: "1.0", sidecarVersion: "0" }, "ready"],
    [{ state: "degraded", missedPings: 1 }, "ready"],
    [{ state: "fatal", reason: "python_not_resolved", detail: "" }, "fatal"],
    [{ state: "starting", attempt: 1 }, "starting"],
    [{ state: "stopped" }, "starting"],
  ];

  it.each(cases)("maps the status %j to %s", async (status, expected) => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    fake.status = status;

    // Act
    const mapped = await createProbeApiAdapter(fake).getStatus();

    // Assert
    expect(mapped).toBe(expected);
  });

  it("reports fatal when the status cannot be read", async () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    fake.getStatus.mockRejectedValueOnce(new Error("closed"));

    // Act
    const mapped = await createProbeApiAdapter(fake).getStatus();

    // Assert
    expect(mapped).toBe("fatal");
  });

  it("uses only the allowed bridge members and subscribes to status once", async () => {
    // Arrange
    const { fake, bridge } = bridgeWithDialogs(["in.qdx"], "report.txt");
    const accessed = new Set<string>();
    const recording = new Proxy(bridge, {
      get(target, member, receiver): unknown {
        accessed.add(String(member));
        return Reflect.get(target, member, receiver);
      },
    });
    const statuses: string[] = [];
    const api = createProbeApiAdapter(recording);

    // Act
    const stopStatus = api.onStatusChange((status) => {
      statuses.push(status);
    });
    const stopNotifications = api.onNotification(() => undefined);
    await api.invoke("probe.run", { qdx_path: "in.qdx" });
    await api.getStatus();
    await api.selectInputFile(QDX_DIALOG_OPTIONS);
    await api.selectOutputFile(REPORT_DIALOG_OPTIONS);
    const listenersWhileSubscribed = fake.statusListeners.size;
    fake.emitStatus({
      state: "fatal",
      reason: "python_not_resolved",
      detail: "",
    });
    stopStatus();
    stopNotifications();

    // Assert
    expect([...accessed].sort()).toEqual([
      "getStatus",
      "invoke",
      "onNotification",
      "onStatus",
      "openFile",
      "saveFile",
    ]);
    expect(listenersWhileSubscribed).toBe(1);
    expect(statuses).toEqual(["fatal"]);
    expect(fake.statusListeners.size).toBe(0);
  });
});
