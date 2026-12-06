/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { ProbeViewHost } from "../../../../desktop/renderer/probe/ProbeViewHost";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";

afterEach(() => {
  cleanup();
  Reflect.deleteProperty(window, "quickenHelper");
  jest.resetAllMocks();
});

describe("ProbeViewHost", () => {
  it("renders nothing outside the desktop shell", () => {
    // Arrange / Act
    const { container } = render(<ProbeViewHost />);

    // Assert
    expect(container).toBeEmptyDOMElement();
  });

  it("renders the Probe view over the bridge with one status listener", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    Reflect.set(window, "quickenHelper", bridge);

    // Act
    render(<ProbeViewHost />);
    await act(async () => {
      await Promise.resolve();
    });

    // Assert
    expect(
      screen.getByRole("region", { name: "QDX Probe" }),
    ).toBeInTheDocument();
    expect(bridge.statusListeners.size).toBe(1);
    expect(bridge.invoke).not.toHaveBeenCalled();
  });
});
