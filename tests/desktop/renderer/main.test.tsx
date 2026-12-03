/**
 * @jest-environment jsdom
 */
jest.mock("../../../desktop/renderer/mount");

describe("renderer entry point", () => {
  afterEach(() => {
    document.getElementById("root")?.remove();
    jest.resetAllMocks();
  });

  it("mounts the app into the root element", async () => {
    // Arrange
    const rootElement = document.createElement("div");
    rootElement.id = "root";
    document.body.appendChild(rootElement);
    let mountedInto: unknown[][] = [];

    // Act: import the entry in an isolated registry, so its side effect runs in this test.
    await jest.isolateModulesAsync(async () => {
      const mount = await import("../../../desktop/renderer/mount");
      await import("../../../desktop/renderer/main");
      mountedInto = jest.mocked(mount.mountApp).mock.calls;
    });

    // Assert: exactly one call, whose only argument is the root element itself.
    expect(mountedInto).toHaveLength(1);
    expect(mountedInto[0]).toHaveLength(1);
    expect(mountedInto[0]?.[0]).toBe(rootElement);
  });
});
