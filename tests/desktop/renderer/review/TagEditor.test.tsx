/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { TagEditor } from "../../../../desktop/renderer/review/TagEditor";

/** The tag input of the editor for split 2. */
function input(): HTMLInputElement {
  return screen.getByRole<HTMLInputElement>("textbox", {
    name: "Tag for split 2",
  });
}

/** The Set button of the editor for split 2. */
function setButton(): HTMLElement {
  return screen.getByRole("button", { name: "Set tag for split 2" });
}

describe("TagEditor", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("starts with the split's tag", () => {
    // Arrange
    const onSave = jest.fn();

    // Act
    render(
      <TagEditor position={2} tag="Gift" disabled={false} onSave={onSave} />,
    );

    // Assert
    expect(input().value).toBe("Gift");
    expect(setButton()).toBeEnabled();
  });

  it("sends the entered tag as typed", () => {
    // Arrange
    const onSave = jest.fn();
    render(<TagEditor position={2} tag="" disabled={false} onSave={onSave} />);
    fireEvent.change(input(), { target: { value: " Spring " } });

    // Act
    fireEvent.click(setButton());

    // Assert
    expect(onSave).toHaveBeenCalledWith(" Spring ");
  });

  it("sends an empty tag to clear the override", () => {
    // Arrange
    const onSave = jest.fn();
    render(
      <TagEditor position={2} tag="Gift" disabled={false} onSave={onSave} />,
    );
    fireEvent.change(input(), { target: { value: "" } });

    // Act
    fireEvent.click(setButton());

    // Assert
    expect(onSave).toHaveBeenCalledWith("");
  });

  it("disables the input and Set when disabled", () => {
    // Arrange
    const onSave = jest.fn();

    // Act
    render(<TagEditor position={2} tag="Gift" disabled onSave={onSave} />);

    // Assert
    expect(input()).toBeDisabled();
    expect(setButton()).toBeDisabled();
  });
});
