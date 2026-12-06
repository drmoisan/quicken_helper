/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { FamilyProfileEditor } from "../../../../desktop/renderer/settings/FamilyProfileEditor";
import { PROFILE } from "./settings-fixtures";

afterEach(() => {
  cleanup();
  jest.resetAllMocks();
});

/** Render the editor over the fixture profile and return the save mock. */
function renderEditor(busy = false): jest.Mock {
  const onSave = jest.fn();
  render(<FamilyProfileEditor profile={PROFILE} busy={busy} onSave={onSave} />);
  return onSave;
}

/** Return the Save button. */
function saveButton(): HTMLElement {
  return screen.getByRole("button", { name: "Save profile" });
}

describe("FamilyProfileEditor", () => {
  it("shows the stored rows and saves the converted params", () => {
    // Arrange
    const onSave = renderEditor();

    // Act
    fireEvent.click(saveButton());

    // Assert
    expect(screen.getByLabelText("Label of child 1")).toHaveValue("child-1");
    expect(screen.getByLabelText("Gender of child 2")).toHaveValue("male");
    expect(screen.getByLabelText("Month of celebration date 1")).toHaveValue(
      "9",
    );
    expect(onSave).toHaveBeenCalledWith({ profile: PROFILE });
  });

  it("adds and removes child rows", () => {
    // Arrange
    renderEditor();

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Add child" }));
    const added = screen.getByLabelText("Label of child 3");
    fireEvent.click(screen.getByRole("button", { name: "Remove child 1" }));

    // Assert
    expect(added).toHaveValue("child-3");
    expect(screen.getByLabelText("Label of child 1")).toHaveValue("child-2");
    expect(screen.queryByLabelText("Label of child 3")).not.toBeInTheDocument();
  });

  it("adds and removes celebration-date rows", () => {
    // Arrange
    renderEditor();

    // Act
    fireEvent.click(
      screen.getByRole("button", { name: "Add celebration date" }),
    );
    fireEvent.change(screen.getByLabelText("Month of celebration date 2"), {
      target: { value: "12" },
    });
    fireEvent.change(screen.getByLabelText("Day of celebration date 2"), {
      target: { value: "25" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Remove celebration date 1" }),
    );

    // Assert
    expect(screen.getByLabelText("Month of celebration date 1")).toHaveValue(
      "12",
    );
    expect(screen.getByLabelText("Day of celebration date 1")).toHaveValue(
      "25",
    );
    expect(saveButton()).toBeEnabled();
  });

  it("disables Save while a label or date check fails", () => {
    // Arrange
    renderEditor();

    // Act
    fireEvent.change(screen.getByLabelText("Label of child 1"), {
      target: { value: "first" },
    });
    fireEvent.change(screen.getByLabelText("Birth date of child 2"), {
      target: { value: "2019-02-30" },
    });

    // Assert
    expect(saveButton()).toBeDisabled();
    expect(
      screen.getByText("children[0].label must look like child-1."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("children[1].birth_date must be a YYYY-MM-DD date."),
    ).toBeInTheDocument();
  });

  it("changes the gender and treats an unknown value as unspecified", () => {
    // Arrange
    const onSave = renderEditor();
    const select = screen.getByLabelText("Gender of child 1");

    // Act
    fireEvent.change(select, { target: { value: "unspecified" } });
    fireEvent.change(select, { target: { value: "other" } });
    fireEvent.click(saveButton());

    // Assert
    expect(onSave).toHaveBeenCalledWith({
      profile: {
        ...PROFILE,
        children: [
          { label: "child-1", gender: "unspecified", birth_date: "2016-03-14" },
          PROFILE.children[1],
        ],
      },
    });
  });

  it("disables Save while busy", () => {
    // Arrange / Act
    renderEditor(true);

    // Assert
    expect(saveButton()).toBeDisabled();
  });
});
