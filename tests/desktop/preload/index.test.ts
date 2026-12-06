const mockExposeInMainWorld = jest.fn<undefined, [string, unknown]>();
const mockIpcRenderer = {
  invoke: jest.fn(),
  on: jest.fn(),
  removeListener: jest.fn(),
};

jest.mock("electron", () => ({
  contextBridge: {
    exposeInMainWorld: (key: string, api: unknown) => {
      mockExposeInMainWorld(key, api);
    },
  },
  ipcRenderer: mockIpcRenderer,
}));

describe("desktop preload entry", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("exposes quickenHelper once", async () => {
    // Arrange
    const expectedMembers = [
      "getStatus",
      "invoke",
      "onNotification",
      "onRetailerSyncStatus",
      "onStatus",
      "openFile",
      "retailerSync",
      "saveFile",
    ];

    // Act
    await jest.isolateModulesAsync(async () => {
      await import("../../../desktop/preload/index");
    });

    // Assert
    expect(mockExposeInMainWorld).toHaveBeenCalledTimes(1);
    const [key, api] = mockExposeInMainWorld.mock.calls.at(0) ?? [];
    expect(key).toBe("quickenHelper");
    expect(Object.keys(api ?? {}).sort()).toEqual(expectedMembers);
  });
});
