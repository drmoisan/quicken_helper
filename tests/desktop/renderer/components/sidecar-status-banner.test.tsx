/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, render, screen } from "@testing-library/react";

import type {
  SidecarStatusStore,
  StatusSnapshot,
} from "../../../../desktop/renderer/api/sidecar-status-store";
import {
  describeStatus,
  SidecarStatusBanner,
} from "../../../../desktop/renderer/components/sidecar-status-banner";

/** A store that always reports `status`. */
function fixedStore(status: StatusSnapshot | null): SidecarStatusStore {
  return {
    subscribe: () => () => undefined,
    getSnapshot: () => status,
    dispose: () => undefined,
  };
}

describe("SidecarStatusBanner", () => {
  afterEach(() => {
    cleanup();
    jest.resetAllMocks();
  });

  it("renders starting", () => {
    // Arrange
    const store = fixedStore({ state: "starting", attempt: 2 });

    // Act
    render(<SidecarStatusBanner store={store} />);

    // Assert
    expect(screen.getByRole("status")).toHaveTextContent(
      "Starting the sidecar (attempt 2).",
    );
  });

  it("renders ready", () => {
    // Arrange
    const store = fixedStore({
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
    });

    // Act
    render(<SidecarStatusBanner store={store} />);

    // Assert
    expect(screen.getByRole("status")).toHaveTextContent(
      "The sidecar is ready (protocol 1.0, sidecar 0.1.0).",
    );
  });

  it("renders degraded", () => {
    // Arrange
    const store = fixedStore({ state: "degraded", missedPings: 1 });

    // Act
    render(<SidecarStatusBanner store={store} />);

    // Assert
    expect(screen.getByRole("status")).toHaveAttribute(
      "data-state",
      "degraded",
    );
    expect(screen.getByRole("status")).toHaveTextContent(
      "The sidecar is not responding",
    );
  });

  it("renders restarting", () => {
    // Arrange
    const store = fixedStore({
      state: "restarting",
      attempt: 1,
      reason: "process_exit",
    });

    // Act
    render(<SidecarStatusBanner store={store} />);

    // Assert
    expect(screen.getByRole("status")).toHaveTextContent(
      "Restarting the sidecar (attempt 1, reason process_exit). Running tasks were cancelled.",
    );
  });

  it("renders fatal with its reason", () => {
    // Arrange
    const store = fixedStore({
      state: "fatal",
      reason: "restart_limit_reached",
      detail: "Last failure: process_exit.",
    });

    // Act
    render(<SidecarStatusBanner store={store} />);

    // Assert
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The sidecar stopped (reason restart_limit_reached): Last failure: process_exit.",
    );
  });

  it("renders the connecting and unavailable states", () => {
    // Arrange
    const stores = [
      fixedStore(null),
      fixedStore({ state: "unavailable", detail: "no bridge reply" }),
    ];

    // Act
    for (const store of stores) {
      render(<SidecarStatusBanner store={store} />);
    }

    // Assert
    expect(screen.getByRole("status")).toHaveAttribute(
      "data-state",
      "connecting",
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      "The sidecar status is unavailable: no bridge reply",
    );
  });

  it("describes the stopped, stopping, and handshaking states", () => {
    // Arrange
    const statuses: StatusSnapshot[] = [
      { state: "stopped" },
      { state: "stopping" },
      { state: "handshaking", attempt: 3 },
    ];

    // Act
    const texts = statuses.map(describeStatus);

    // Assert
    expect(texts).toEqual([
      "The sidecar is stopped.",
      "The sidecar is stopping.",
      "Starting the sidecar (attempt 3).",
    ]);
  });
});
