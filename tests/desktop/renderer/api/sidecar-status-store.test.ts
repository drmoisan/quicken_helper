/**
 * @jest-environment jsdom
 */
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import { flushPromises } from "../../support/fake-scheduler";
import { createSidecarStatusStore } from "../../../../desktop/renderer/api/sidecar-status-store";

describe("createSidecarStatusStore", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("initial snapshot comes from getStatus", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.status = { state: "handshaking", attempt: 1 };
    const store = createSidecarStatusStore(api);
    const before = store.getSnapshot();

    // Act
    await flushPromises();

    // Assert
    expect(before).toBeNull();
    expect(store.getSnapshot()).toEqual({ state: "handshaking", attempt: 1 });
  });

  it("updates on onStatus", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const store = createSidecarStatusStore(api);
    const onChange = jest.fn();
    store.subscribe(onChange);

    // Act
    api.emitStatus({ state: "degraded", missedPings: 1 });
    await flushPromises();

    // Assert
    expect(store.getSnapshot()).toEqual({ state: "degraded", missedPings: 1 });
    expect(onChange).toHaveBeenCalledTimes(1);
  });

  it("dispose unsubscribes", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const store = createSidecarStatusStore(api);
    const onChange = jest.fn();
    store.subscribe(onChange);

    // Act
    store.dispose();
    api.emitStatus({ state: "degraded", missedPings: 1 });
    await flushPromises();

    // Assert
    expect(api.statusListeners.size).toBe(0);
    expect(store.getSnapshot()).toBeNull();
    expect(onChange).not.toHaveBeenCalled();
  });

  it("stops notifying a subscriber after its unsubscribe", () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    const store = createSidecarStatusStore(api);
    const onChange = jest.fn();
    const unsubscribe = store.subscribe(onChange);

    // Act
    unsubscribe();
    api.emitStatus({ state: "stopped" });

    // Assert
    expect(onChange).not.toHaveBeenCalled();
    expect(store.getSnapshot()).toEqual({ state: "stopped" });
  });

  it("records a failed getStatus as unavailable", async () => {
    // Arrange
    const withError = new FakeQuickenHelperApi();
    withError.getStatus.mockRejectedValueOnce(
      new Error("quicken-helper:get-status failed"),
    );
    const withText = new FakeQuickenHelperApi();
    withText.getStatus.mockRejectedValueOnce("bridge closed");
    const stores = [withError, withText].map((api) =>
      createSidecarStatusStore(api),
    );

    // Act
    await flushPromises();

    // Assert
    expect(stores.map((store) => store.getSnapshot())).toEqual([
      { state: "unavailable", detail: "quicken-helper:get-status failed" },
      { state: "unavailable", detail: "bridge closed" },
    ]);
  });

  it("keeps a pushed status over a later getStatus result or failure", async () => {
    // Arrange
    const resolving = new FakeQuickenHelperApi();
    const failing = new FakeQuickenHelperApi();
    failing.getStatus.mockRejectedValueOnce(new Error("late"));
    const stores = [resolving, failing].map((api) =>
      createSidecarStatusStore(api),
    );

    // Act
    resolving.emitStatus({ state: "starting", attempt: 1 });
    failing.emitStatus({ state: "starting", attempt: 1 });
    await flushPromises();

    // Assert
    expect(stores.map((store) => store.getSnapshot())).toEqual([
      { state: "starting", attempt: 1 },
      { state: "starting", attempt: 1 },
    ]);
  });
});
