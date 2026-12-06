import { createConvertApiAdapter } from "../../../../desktop/renderer/convert/convertApiAdapter";
import type { ConvertNotification } from "../../../../desktop/renderer/convert/convertApi";
import {
  INPUT_DIALOG_OPTIONS,
  outputDialogOptions,
} from "../../../../desktop/renderer/convert/convertParams";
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
  return { bridge, openFile, saveFile };
}

describe("createConvertApiAdapter invoke", () => {
  it("forwards the method and params and returns the outcome unchanged", async () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    fake.invoke.mockResolvedValueOnce({ ok: true, result: { task_id: "t9" } });
    const api = createConvertApiAdapter(fake);

    // Act
    const outcome = await api.invoke("convert.run", { input_path: "i" });

    // Assert
    expect(fake.invoke).toHaveBeenCalledWith("convert.run", {
      input_path: "i",
    });
    expect(outcome).toEqual({ ok: true, result: { task_id: "t9" } });
  });

  it("returns a failed outcome with its error", async () => {
    const fake = new FakeQuickenHelperApi();
    fake.invoke.mockResolvedValueOnce({
      ok: false,
      error: { code: -32007, message: "busy" },
    });
    const outcome = await createConvertApiAdapter(fake).invoke("task.cancel", {
      task_id: "t",
    });
    expect(outcome).toEqual({
      ok: false,
      error: { code: -32007, message: "busy" },
    });
  });
});

describe("createConvertApiAdapter notifications", () => {
  it("maps progress, success, failure, and cancelled notifications", () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    const received: ConvertNotification[] = [];
    createConvertApiAdapter(fake).onNotification((note) => {
      received.push(note);
    });

    // Act
    fake.emitNotification({
      method: "task.progress",
      params: { task_id: "a", fraction: 0.5, message: "half" },
    });
    fake.emitNotification({
      method: "task.finished",
      params: {
        task_id: "a",
        outcome: "succeeded",
        result: { output_path: "o" },
      },
    });
    fake.emitNotification({
      method: "task.finished",
      params: {
        task_id: "b",
        outcome: "failed",
        error: { code: -32003, message: "io_error" },
      },
    });
    fake.emitNotification({
      method: "task.finished",
      params: {
        task_id: "c",
        outcome: "cancelled",
        error: { code: -32006, message: "task_cancelled" },
      },
    });

    // Assert
    expect(received).toEqual([
      { kind: "progress", taskId: "a", fraction: 0.5, message: "half" },
      {
        kind: "finished",
        taskId: "a",
        outcome: "succeeded",
        result: { output_path: "o" },
      },
      {
        kind: "finished",
        taskId: "b",
        outcome: "failed",
        error: { code: -32003, message: "io_error" },
      },
      {
        kind: "finished",
        taskId: "c",
        outcome: "cancelled",
        error: { code: -32006, message: "task_cancelled" },
      },
    ]);
  });

  it("stops forwarding after unsubscribe", () => {
    // Arrange
    const fake = new FakeQuickenHelperApi();
    const listener = jest.fn();
    const unsubscribe = createConvertApiAdapter(fake).onNotification(listener);

    // Act
    unsubscribe();
    fake.emitNotification({
      method: "task.progress",
      params: { task_id: "a", fraction: null, message: "" },
    });

    // Assert
    expect(listener).not.toHaveBeenCalled();
    expect(fake.notificationListeners.size).toBe(0);
  });
});

describe("createConvertApiAdapter dialogs", () => {
  it("opens the input dialog with the Tk title and filters and returns the first path", async () => {
    // Arrange
    const { bridge, openFile } = bridgeWithDialogs(
      ["C:\\a.qif", "C:\\b.qif"],
      null,
    );

    // Act
    const path =
      await createConvertApiAdapter(bridge).selectInputFile(
        INPUT_DIALOG_OPTIONS,
      );

    // Assert
    expect(path).toBe("C:\\a.qif");
    expect(openFile).toHaveBeenCalledWith({
      title: "Select input file",
      filters: [
        { name: "QIF / QFX files", extensions: ["qif", "qfx", "ofx"] },
        { name: "QIF files", extensions: ["qif"] },
        { name: "QFX/OFX files", extensions: ["qfx", "ofx"] },
        { name: "All files", extensions: ["*"] },
      ],
    });
  });

  it("returns null for a cancelled input dialog", async () => {
    const { bridge } = bridgeWithDialogs(null, null);
    const path =
      await createConvertApiAdapter(bridge).selectInputFile(
        INPUT_DIALOG_OPTIONS,
      );
    expect(path).toBeNull();
  });

  it("returns null for an input dialog that returns no path", async () => {
    const { bridge } = bridgeWithDialogs([], null);
    const path =
      await createConvertApiAdapter(bridge).selectInputFile(
        INPUT_DIALOG_OPTIONS,
      );
    expect(path).toBeNull();
  });

  it("opens the CSV output dialog and drops the default extension", async () => {
    // Arrange
    const { bridge, saveFile } = bridgeWithDialogs(null, "C:\\o.csv");

    // Act
    const path = await createConvertApiAdapter(bridge).selectOutputFile(
      outputDialogOptions("csv"),
    );

    // Assert
    expect(path).toBe("C:\\o.csv");
    expect(saveFile).toHaveBeenCalledWith({
      title: "Select output file",
      filters: [
        { name: "CSV files", extensions: ["csv"] },
        { name: "All files", extensions: ["*"] },
      ],
    });
  });

  it("passes null through for a cancelled output dialog", async () => {
    const { bridge, saveFile } = bridgeWithDialogs(null, null);
    const path = await createConvertApiAdapter(bridge).selectOutputFile(
      outputDialogOptions("qif"),
    );
    expect(path).toBeNull();
    expect(saveFile).toHaveBeenCalledWith({
      title: "Select output file",
      filters: [
        { name: "QIF files", extensions: ["qif"] },
        { name: "All files", extensions: ["*"] },
      ],
    });
  });
});

describe("createConvertApiAdapter status", () => {
  const cases: readonly [SidecarStatus, string][] = [
    [{ state: "ready", protocolVersion: "1.0", sidecarVersion: "0" }, "ready"],
    [{ state: "degraded", missedPings: 1 }, "ready"],
    [{ state: "fatal", reason: "restart_limit_reached", detail: "d" }, "fatal"],
    [{ state: "stopped" }, "starting"],
    [{ state: "starting", attempt: 1 }, "starting"],
    [{ state: "restarting", attempt: 1, reason: "process_exit" }, "starting"],
  ];

  test.each(cases)(
    "maps the bridge status %j to %s",
    async (status, expected) => {
      // Arrange
      const fake = new FakeQuickenHelperApi();
      fake.status = status;
      const api = createConvertApiAdapter(fake);
      const listener = jest.fn();

      // Act
      const initial = await api.getStatus();
      api.onStatusChange(listener);
      fake.emitStatus(status);

      // Assert
      expect(initial).toBe(expected);
      expect(listener).toHaveBeenCalledWith(expected);
    },
  );

  it("reports fatal when the status cannot be read", async () => {
    const fake = new FakeQuickenHelperApi();
    fake.getStatus.mockRejectedValueOnce(new Error("no bridge"));
    expect(await createConvertApiAdapter(fake).getStatus()).toBe("fatal");
  });

  it("stops forwarding status after unsubscribe", () => {
    const fake = new FakeQuickenHelperApi();
    const listener = jest.fn();
    const unsubscribe = createConvertApiAdapter(fake).onStatusChange(listener);
    unsubscribe();
    fake.emitStatus({ state: "stopped" });
    expect(listener).not.toHaveBeenCalled();
  });
});
