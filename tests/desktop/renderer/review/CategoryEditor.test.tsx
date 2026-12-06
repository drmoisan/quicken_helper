/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { CategoryEditor } from "../../../../desktop/renderer/review/CategoryEditor";

/** The category input of the editor for `Example Widget`. */
function input(): HTMLInputElement {
  return screen.getByRole<HTMLInputElement>("textbox", {
    name: "Category for Example Widget",
  });
}

/** The Save button of the editor for `Example Widget`. */
function saveButton(): HTMLElement {
  return screen.getByRole("button", {
    name: "Save category for Example Widget",
  });
}

describe("CategoryEditor", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("starts with the item's category", () => {
    // Arrange
    const onSave = jest.fn();

    // Act
    render(
      <CategoryEditor
        description="Example Widget"
        category="Household"
        disabled={false}
        onSave={onSave}
      />,
    );

    // Assert
    expect(input().value).toBe("Household");
    expect(saveButton()).toBeEnabled();
  });

  it("starts empty with Save disabled for an item without a category", () => {
    // Arrange
    const onSave = jest.fn();

    // Act
    render(
      <CategoryEditor
        description="Example Widget"
        category={null}
        disabled={false}
        onSave={onSave}
      />,
    );

    // Assert
    expect(input().value).toBe("");
    expect(saveButton()).toBeDisabled();
  });

  it("saves the entered category without surrounding whitespace", () => {
    // Arrange
    const onSave = jest.fn();
    render(
      <CategoryEditor
        description="Example Widget"
        category={null}
        disabled={false}
        onSave={onSave}
      />,
    );
    fireEvent.change(input(), { target: { value: "  Garden  " } });

    // Act
    fireEvent.click(saveButton());

    // Assert
    expect(onSave).toHaveBeenCalledWith("Garden");
  });

  it("keeps Save disabled for a whitespace-only category", () => {
    // Arrange
    const onSave = jest.fn();
    render(
      <CategoryEditor
        description="Example Widget"
        category="Household"
        disabled={false}
        onSave={onSave}
      />,
    );

    // Act
    fireEvent.change(input(), { target: { value: "   " } });

    // Assert
    expect(saveButton()).toBeDisabled();
  });

  it("disables the input and Save when disabled", () => {
    // Arrange
    const onSave = jest.fn();

    // Act
    render(
      <CategoryEditor
        description="Example Widget"
        category="Household"
        disabled
        onSave={onSave}
      />,
    );

    // Assert
    expect(input()).toBeDisabled();
    expect(saveButton()).toBeDisabled();
  });
});
