/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, render, screen } from "@testing-library/react";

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
});
