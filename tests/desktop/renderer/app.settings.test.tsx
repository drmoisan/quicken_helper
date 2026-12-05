/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { App } from "../../../desktop/renderer/app";
import { FakeQuickenHelperApi } from "../support/fake-quicken-helper-api";

// The application root mounts the settings view after the Merge view inside the shell.
describe("App settings view", () => {
  afterEach(() => {
    cleanup();
    Reflect.deleteProperty(window, "quickenHelper");
    jest.resetAllMocks();
  });

  it("renders the settings view over the bridge", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    Reflect.set(window, "quickenHelper", api);

    // Act
    render(<App title="Quicken Helper" />);
    await act(async () => {
      await Promise.resolve();
    });

    // Assert
    expect(
      screen.getByRole("heading", { name: "Settings" }),
    ).toBeInTheDocument();
    expect(api.invoke).toHaveBeenCalledWith("categories.definition.status", {});
  });

  it("renders no settings view outside the shell", () => {
    // Arrange / Act
    render(<App title="Quicken Helper" />);

    // Assert
    expect(
      screen.queryByRole("heading", { name: "Settings" }),
    ).not.toBeInTheDocument();
  });
});
