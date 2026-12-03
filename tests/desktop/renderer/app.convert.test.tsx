/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { App } from "../../../desktop/renderer/app";
import { FakeQuickenHelperApi } from "../support/fake-quicken-helper-api";

// The renderer application entry mounts the Convert view when the bridge is present.
describe("App Convert view", () => {
  afterEach(() => {
    cleanup();
    Reflect.deleteProperty(window, "quickenHelper");
    jest.resetAllMocks();
  });

  it("renders the Convert form and the Run button over the bridge", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    api.status = {
      state: "ready",
      protocolVersion: "1.0",
      sidecarVersion: "0.1.0",
    };
    Reflect.set(window, "quickenHelper", api);

    // Act
    render(<App title="Quicken Helper" />);
    await act(async () => {
      await Promise.resolve();
    });

    // Assert
    expect(screen.getByLabelText("Input file")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Run Conversion" }),
    ).toBeEnabled();
  });

  it("renders no Convert form outside the desktop shell", () => {
    // Arrange / Act
    render(<App title="Quicken Helper" />);

    // Assert
    expect(screen.queryByLabelText("Input file")).toBeNull();
    expect(screen.queryByRole("button", { name: "Run Conversion" })).toBeNull();
  });
});
