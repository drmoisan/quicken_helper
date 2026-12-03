/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import type { DescribedError } from "../../../../desktop/renderer/merge/errorMessages";
import {
  TaskStatusBar,
  type TaskStatusBarProps,
} from "../../../../desktop/renderer/merge/TaskStatusBar";

const baseProps: TaskStatusBarProps = {
  label: "Transaction status",
  statusLines: [],
  alert: null,
  running: true,
  fraction: null,
  message: "",
  onCancel: () => undefined,
};

describe("TaskStatusBar", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("determinate progress", () => {
    // Arrange
    const props = { ...baseProps, fraction: 0.426, message: "Parsing" };

    // Act
    render(<TaskStatusBar {...props} />);

    // Assert
    const bar = screen.getByRole("progressbar", { name: "Task progress" });
    expect(bar).toHaveAttribute("aria-valuenow", "43");
    expect(screen.getByText("Parsing")).toBeInTheDocument();
  });

  it("indeterminate progress", () => {
    // Arrange
    const props = { ...baseProps, fraction: null };

    // Act
    render(<TaskStatusBar {...props} />);

    // Assert
    expect(screen.getByRole("progressbar")).not.toHaveAttribute(
      "aria-valuenow",
    );
  });

  it("cancel calls onCancel while running", () => {
    // Arrange
    const onCancel = jest.fn();
    const { rerender } = render(
      <TaskStatusBar {...baseProps} onCancel={onCancel} />,
    );

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    rerender(
      <TaskStatusBar
        {...baseProps}
        running={false}
        statusLines={["Done.", "Second line."]}
        onCancel={onCancel}
      />,
    );

    // Assert
    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("button", { name: "Cancel" })).toBeNull();
    expect(screen.queryByRole("progressbar")).toBeNull();
    expect(
      screen.getByRole("region", { name: "Transaction status" }),
    ).toHaveTextContent("Done.Second line.");
  });

  it.each<[DescribedError, string]>([
    [{ severity: "fatal", text: "Mismatch." }, "Fatal error: Mismatch."],
    [{ severity: "error", text: "io_error" }, "Error: io_error"],
    [
      { severity: "warning", text: "Another operation is running." },
      "Warning: Another operation is running.",
    ],
    [{ severity: "info", text: "Cancelled." }, "Note: Cancelled."],
  ])("alert region shows severity and text (%o)", (alert, expected) => {
    // Arrange
    const props = { ...baseProps, running: false, alert };

    // Act
    render(<TaskStatusBar {...props} />);

    // Assert
    const region = screen.getByRole("alert");
    expect(region).toHaveTextContent(expected);
    expect(region).toHaveAttribute("data-severity", alert.severity);
  });
});
