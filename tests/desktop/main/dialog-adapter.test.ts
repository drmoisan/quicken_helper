import { createFileDialogs } from "../../../desktop/main/dialog-adapter";
import type { DialogPort } from "../../../desktop/main/ports";

/** A dialog port whose two methods are Jest mocks. */
function createPort(): {
  port: DialogPort;
  showOpenDialog: jest.Mock;
  showSaveDialog: jest.Mock;
} {
  const showOpenDialog = jest.fn(() =>
    Promise.resolve({ canceled: false, filePaths: ["a.qif"] }),
  );
  const showSaveDialog = jest.fn(() =>
    Promise.resolve({ canceled: false, filePath: "out.qif" }),
  );
  return {
    port: { showOpenDialog, showSaveDialog },
    showOpenDialog,
    showSaveDialog,
  };
}

describe("createFileDialogs", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("maps open options including multiple to multiSelections", async () => {
    // Arrange
    const { port, showOpenDialog } = createPort();
    const dialogs = createFileDialogs(port);

    // Act
    const paths = await dialogs.openFile({
      title: "Open QIF",
      defaultPath: "C:/data",
      filters: [
        { name: "QIF", extensions: ["qif", 7] },
        { name: 3, extensions: [] },
        "bad",
      ],
      multiple: true,
    });
    await dialogs.openFile({ multiple: "yes", title: 5, filters: "qif" });

    // Assert
    expect(paths).toEqual(["a.qif"]);
    expect(showOpenDialog).toHaveBeenNthCalledWith(1, {
      title: "Open QIF",
      defaultPath: "C:/data",
      filters: [{ name: "QIF", extensions: ["qif"] }],
      properties: ["openFile", "multiSelections"],
    });
    expect(showOpenDialog).toHaveBeenNthCalledWith(2, {
      properties: ["openFile"],
    });
  });

  it("maps save options", async () => {
    // Arrange
    const { port, showSaveDialog } = createPort();
    const dialogs = createFileDialogs(port);

    // Act
    const selected = await dialogs.saveFile({
      title: "Save",
      defaultPath: "merged.qif",
      filters: [{ name: "QIF", extensions: ["qif"] }],
      multiple: true,
    });

    // Assert
    expect(selected).toBe("out.qif");
    expect(showSaveDialog).toHaveBeenCalledWith({
      title: "Save",
      defaultPath: "merged.qif",
      filters: [{ name: "QIF", extensions: ["qif"] }],
    });
  });

  it("returns null for a canceled open", async () => {
    // Arrange
    const { port, showOpenDialog } = createPort();
    showOpenDialog.mockResolvedValueOnce({ canceled: true, filePaths: [] });
    const dialogs = createFileDialogs(port);

    // Act
    const paths = await dialogs.openFile({});

    // Assert
    expect(paths).toBeNull();
  });

  it("returns null for a canceled save", async () => {
    // Arrange
    const { port, showSaveDialog } = createPort();
    showSaveDialog
      .mockResolvedValueOnce({ canceled: true, filePath: "" })
      .mockResolvedValueOnce({ canceled: false });
    const dialogs = createFileDialogs(port);

    // Act
    const results = [await dialogs.saveFile({}), await dialogs.saveFile({})];

    // Assert
    expect(results).toEqual([null, null]);
  });
});
