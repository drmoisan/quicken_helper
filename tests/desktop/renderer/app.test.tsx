/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { FakeQuickenHelperApi } from "../support/fake-quicken-helper-api";
import { flushPromises } from "../support/fake-scheduler";
import { App } from "../../../desktop/renderer/app";

describe("App", () => {
  let container: HTMLElement;

  beforeEach(() => {
    container = document.createElement("div");
    document.body.appendChild(container);
  });

  afterEach(() => {
    cleanup();
    container.remove();
    Reflect.deleteProperty(window, "quickenHelper");
    jest.resetAllMocks();
  });

  it("renders the title as a heading", () => {
    // Arrange
    const title = "Quicken Helper";

    // Act
    render(<App title={title} />, { container });

    // Assert
    const heading = screen.getByRole("heading", { level: 1, name: title });
    expect(screen.getByRole("main")).toContainElement(heading);
  });

  it("renders the Merge view with a fake client", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    Reflect.set(window, "quickenHelper", api);

    // Act
    render(<App title="Quicken Helper" />, { container });
    await act(flushPromises);

    // Assert
    const merge = screen.getByRole("region", { name: "Merge" });
    expect(screen.getByRole("main")).toContainElement(merge);
    expect(screen.getByRole("tab", { name: "Transactions" })).toBeVisible();
    expect(screen.getByRole("tab", { name: "Categories" })).toBeDisabled();
    // One listener is the status store that the banner and the Merge port share (MD19);
    // the other belongs to the Convert view's adapter, which the root also renders.
    expect(api.statusListeners.size).toBe(2);
  });

  it("renders the Orders view inside the Merge provider", async () => {
    // Arrange
    const api = new FakeQuickenHelperApi();
    Reflect.set(window, "quickenHelper", api);

    // Act
    render(<App title="Quicken Helper" />, { container });
    await act(flushPromises);

    // Assert
    const orders = screen.getByRole("region", { name: "Orders" });
    expect(screen.getByRole("main")).toContainElement(orders);
    // The Orders view reads status through the shared Merge port, so no listener is added.
    expect(api.statusListeners.size).toBe(2);
  });
});
