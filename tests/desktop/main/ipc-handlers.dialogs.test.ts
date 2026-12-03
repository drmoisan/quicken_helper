import { createIpcHarness } from "../support/ipc-handlers-harness";
import {
  CHANNEL_OPEN_FILE,
  CHANNEL_SAVE_FILE,
} from "../../../desktop/shared/ipc/channels";

const untrustedOutcome = {
  ok: false,
  error: {
    code: -32600,
    message: "invalid request",
    data: { reason: "untrusted_sender" },
  },
};

describe("registerIpcHandlers dialogs", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("rejects an untrusted sender on CHANNEL_OPEN_FILE", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.untrusted(CHANNEL_OPEN_FILE, {});

    // Assert
    expect(outcome).toEqual(untrustedOutcome);
    expect(harness.openFile).not.toHaveBeenCalled();
  });

  it("rejects an untrusted sender on CHANNEL_SAVE_FILE", async () => {
    // Arrange
    const harness = createIpcHarness();

    // Act
    const outcome = await harness.untrusted(CHANNEL_SAVE_FILE, {});

    // Assert
    expect(outcome).toEqual(untrustedOutcome);
    expect(harness.saveFile).not.toHaveBeenCalled();
  });

  it("returns selected paths or null on CHANNEL_OPEN_FILE", async () => {
    // Arrange
    const harness = createIpcHarness();
    harness.openFile
      .mockResolvedValueOnce(["a.qif", "b.qif"])
      .mockResolvedValueOnce(null);
    const options = { title: "Open", multiple: true };

    // Act
    const selected = await harness.trusted(CHANNEL_OPEN_FILE, options);
    const canceled = await harness.trusted(CHANNEL_OPEN_FILE, {});

    // Assert
    expect(selected).toEqual({ ok: true, result: ["a.qif", "b.qif"] });
    expect(canceled).toEqual({ ok: true, result: null });
    expect(harness.openFile).toHaveBeenCalledWith(options);
  });

  it("returns the selected path or null on CHANNEL_SAVE_FILE", async () => {
    // Arrange
    const harness = createIpcHarness();
    harness.saveFile
      .mockResolvedValueOnce("out.qif")
      .mockResolvedValueOnce(null);

    // Act
    const selected = await harness.trusted(CHANNEL_SAVE_FILE, {
      title: "Save",
    });
    const canceled = await harness.trusted(CHANNEL_SAVE_FILE, {});

    // Assert
    expect(selected).toEqual({ ok: true, result: "out.qif" });
    expect(canceled).toEqual({ ok: true, result: null });
  });

  it("rejects non-object dialog options with -32602", async () => {
    // Arrange
    const harness = createIpcHarness();
    const invalid = [null, ["a"], "options"];

    // Act
    const outcomes = await Promise.all(
      invalid.flatMap((options) => [
        harness.trusted(CHANNEL_OPEN_FILE, options),
        harness.trusted(CHANNEL_SAVE_FILE, options),
      ]),
    );

    // Assert
    for (const outcome of outcomes) {
      expect(outcome).toEqual({
        ok: false,
        error: { code: -32602, message: "invalid params" },
      });
    }
    expect(harness.openFile).not.toHaveBeenCalled();
    expect(harness.saveFile).not.toHaveBeenCalled();
  });

  it("returns -32603 dialog_failed when the dialog port rejects", async () => {
    // Arrange
    const harness = createIpcHarness();
    harness.openFile.mockRejectedValueOnce(new Error("no window"));
    harness.saveFile.mockRejectedValueOnce("closed");

    // Act
    const outcomes = [
      await harness.trusted(CHANNEL_OPEN_FILE, {}),
      await harness.trusted(CHANNEL_SAVE_FILE, {}),
    ];

    // Assert
    expect(outcomes).toEqual([
      {
        ok: false,
        error: {
          code: -32603,
          message: "internal error",
          data: { reason: "dialog_failed", detail: "no window" },
        },
      },
      {
        ok: false,
        error: {
          code: -32603,
          message: "internal error",
          data: { reason: "dialog_failed", detail: "closed" },
        },
      },
    ]);
  });
});
