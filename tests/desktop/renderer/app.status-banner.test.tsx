/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { FakeQuickenHelperApi } from "../support/fake-quicken-helper-api";
import { flushPromises } from "../support/fake-scheduler";
import { createSidecarStatusStore } from "../../../desktop/renderer/api/sidecar-status-store";
import { App } from "../../../desktop/renderer/app";

describe("App status banner", () => {
  afterEach(() => {
    cleanup();
    Reflect.deleteProperty(window, "quickenHelper");
    jest.resetAllMocks();
  });

  it("renders the banner when a store is supplied", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.status = { state: "degraded", missedPings: 1 };
    const store = createSidecarStatusStore(api);

    // Act
    render(<App title="Quicken Helper" statusStore={store} />);
    await act(flushPromises);

    // Assert
    const banner = screen.getByRole("status");
    expect(screen.getByRole("main")).toContainElement(banner);
    expect(banner).toHaveAttribute("data-state", "degraded");
  });

  it("renders the banner when the bridge is present", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.status = {
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
    };
    Reflect.set(window, "quickenHelper", api);

    // Act
    const view = render(<App title="Quicken Helper" />);
    await act(flushPromises);
    const listenersWhileMounted = api.statusListeners.size;
    view.unmount();

    // Assert
    // One listener for the banner store and one each for the mounted Convert, QDX Probe,
    // and Grocery Report views.
    expect(listenersWhileMounted).toBe(4);
    expect(api.statusListeners.size).toBe(0);
  });

  it("updates the banner on a status change", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    Reflect.set(window, "quickenHelper", api);
    render(<App title="Quicken Helper" />);
    await act(flushPromises);

    // Act
    act(() => {
      api.emitStatus({
        state: "ready",
        protocolVersion: "1.0",
        sidecarVersion: "0.1.0",
      });
    });

    // Assert
    expect(screen.getByRole("status")).toHaveAttribute("data-state", "ready");
  });

  it("renders no banner outside the desktop shell", () => {
    // Arrange
    const title = "Quicken Helper";

    // Act
    render(<App title={title} />);

    // Assert
    expect(screen.queryByRole("status")).toBeNull();
  });
});
