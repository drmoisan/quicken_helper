/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, within } from "@testing-library/react";
import type { Root } from "react-dom/client";

import { mountApp } from "../../../desktop/renderer/mount";

describe("mountApp", () => {
  let container: HTMLElement;
  let root: Root | undefined;

  beforeEach(() => {
    container = document.createElement("div");
    document.body.appendChild(container);
  });

  afterEach(() => {
    act(() => {
      root?.unmount();
    });
    root = undefined;
    container.remove();
    jest.resetAllMocks();
  });

  it("throws when the container is null", () => {
    // Arrange
    const missingContainer = null;

    // Act
    const mountMissing = (): Root => mountApp(missingContainer);

    // Assert
    expect(mountMissing).toThrow("#root");
  });

  it("renders the app into the container", () => {
    // Arrange
    const host = container;

    // Act
    act(() => {
      root = mountApp(host);
    });

    // Assert
    const heading = within(host).getByRole("heading", {
      level: 1,
      name: "Quicken Helper",
    });
    expect(heading).toBeInTheDocument();
  });
});
