/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, render, screen, within } from "@testing-library/react";

import { OverrideStatusPanel } from "../../../../desktop/renderer/grocery/OverrideStatusPanel";
import { OVERRIDES } from "./groceryFixtures";

afterEach(() => {
  cleanup();
});

describe("OverrideStatusPanel", () => {
  it("states that the status is not loaded before it arrives", () => {
    // Arrange / Act
    render(<OverrideStatusPanel status={null} />);

    // Assert
    expect(
      screen.getByText("The override table status is not loaded."),
    ).toBeInTheDocument();
    expect(screen.queryByText(/^Path:/)).toBeNull();
  });

  it("shows the path and the entry count of a valid table", () => {
    // Arrange / Act
    render(<OverrideStatusPanel status={OVERRIDES} />);

    // Assert
    expect(screen.getByText(`Path: ${OVERRIDES.path}`)).toBeInTheDocument();
    expect(screen.getByText("Override entries loaded: 2")).toBeInTheDocument();
    expect(screen.queryByLabelText("Override table errors")).toBeNull();
  });

  it("states that no table is present", () => {
    // Arrange
    const status = { ...OVERRIDES, present: false, entry_count: 0 };

    // Act
    render(<OverrideStatusPanel status={status} />);

    // Assert
    expect(
      screen.getByText("No override table is present."),
    ).toBeInTheDocument();
  });

  it("lists the validation errors of a table that is not valid", () => {
    // Arrange
    const status = {
      ...OVERRIDES,
      valid: false,
      entry_count: 0,
      errors: ["entries[0].price: not a decimal string", "entries[1]: no unit"],
    };

    // Act
    render(<OverrideStatusPanel status={status} />);

    // Assert
    const errors = within(screen.getByLabelText("Override table errors"))
      .getAllByRole("listitem")
      .map((element) => element.textContent);
    expect(
      screen.getByText("The override table is not valid and is not used."),
    ).toBeInTheDocument();
    expect(errors).toEqual(status.errors);
  });
});
