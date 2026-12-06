/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import { DefinitionStatusPanel } from "../../../../desktop/renderer/settings/DefinitionStatusPanel";
import { ACTIVE, INVALID, OLDER, STATUS } from "./settings-fixtures";

afterEach(() => {
  cleanup();
  jest.resetAllMocks();
});

describe("DefinitionStatusPanel", () => {
  it("shows the active version, the working copy path, and the versions", () => {
    // Arrange / Act
    render(
      <DefinitionStatusPanel
        status={STATUS}
        versions={[ACTIVE, OLDER]}
        reloadMessage={null}
        busy={false}
        onReload={jest.fn()}
      />,
    );

    // Assert
    expect(
      screen.getByText("working_copy", { selector: "dd" }),
    ).toBeInTheDocument();
    expect(screen.getByText("82", { selector: "dd" })).toBeInTheDocument();
    expect(screen.getByText("18", { selector: "dd" })).toBeInTheDocument();
    expect(
      screen.getByText(STATUS.working_copy_path, { selector: "dd" }),
    ).toBeInTheDocument();
    expect(screen.getByText("The working copy is valid.")).toBeInTheDocument();
    const rows = screen.getAllByRole("row");
    expect(rows).toHaveLength(3);
    expect(screen.getByText(OLDER.content_hash)).toBeInTheDocument();
  });

  it("lists the validation issues and the reload message", () => {
    // Arrange / Act
    render(
      <DefinitionStatusPanel
        status={{ ...STATUS, last_validation: INVALID }}
        versions={[]}
        reloadMessage="Rejected."
        busy={false}
        onReload={jest.fn()}
      />,
    );

    // Assert
    const issue = INVALID.issues[0];
    expect(
      screen.getByText(
        `${String(issue?.code)} at ${String(issue?.element_path)}: ${String(issue?.reason)}`,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Rejected.")).toBeInTheDocument();
    expect(
      screen.queryByText("The working copy is valid."),
    ).not.toBeInTheDocument();
  });

  it("calls onReload and disables Reload while busy", () => {
    // Arrange
    const onReload = jest.fn();
    const { rerender } = render(
      <DefinitionStatusPanel
        status={STATUS}
        versions={[]}
        reloadMessage={null}
        busy={false}
        onReload={onReload}
      />,
    );

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Reload definition" }));
    rerender(
      <DefinitionStatusPanel
        status={STATUS}
        versions={[]}
        reloadMessage={null}
        busy
        onReload={onReload}
      />,
    );

    // Assert
    expect(onReload).toHaveBeenCalledTimes(1);
    expect(
      screen.getByRole("button", { name: "Reload definition" }),
    ).toBeDisabled();
  });
});
