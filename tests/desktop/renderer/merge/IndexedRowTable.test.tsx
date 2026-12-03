/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";

import { IndexedRowTable } from "../../../../desktop/renderer/merge/IndexedRowTable";
import { rowAt } from "./fakeMergeApi";

const columns = ["Date", "Amount", "Payee"];
const sameCells = ["2024-01-10", "-30.00", "Grocer Mart"];

describe("IndexedRowTable", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("renders value-equal rows as distinct rows", () => {
    // Arrange
    const rows = [
      { index: 0, cells: sameCells },
      { index: 1, cells: sameCells },
    ];

    // Act
    render(
      <IndexedRowTable
        caption="Unmatched QIF"
        columns={columns}
        rows={rows}
        selectedIndex={null}
        onSelect={jest.fn()}
      />,
    );

    // Assert
    const table = screen.getByRole("table", { name: "Unmatched QIF" });
    const bodyRows = within(table).getAllByRole("row").slice(1);
    expect(bodyRows).toHaveLength(2);
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((header) => header.textContent),
    ).toEqual(columns);
    expect(
      within(rowAt(bodyRows, 1))
        .getAllByRole("cell")
        .map((cell) => cell.textContent),
    ).toEqual(sameCells);
  });

  it("marks only the selected row aria-selected", () => {
    // Arrange
    const rows = [
      { index: 4, cells: sameCells },
      { index: 7, cells: sameCells },
    ];

    // Act
    render(
      <IndexedRowTable
        caption="Pairs"
        columns={columns}
        rows={rows}
        selectedIndex={7}
        onSelect={jest.fn()}
      />,
    );

    // Assert
    const bodyRows = screen.getAllByRole("row").slice(1);
    expect(bodyRows[0]).toHaveAttribute("aria-selected", "false");
    expect(bodyRows[1]).toHaveAttribute("aria-selected", "true");
  });

  it("click and keyboard select report the row index", () => {
    // Arrange
    const onSelect = jest.fn();
    const rows = [
      { index: 3, cells: sameCells },
      { index: 9, cells: sameCells },
    ];
    render(
      <IndexedRowTable
        caption="Excel"
        columns={columns}
        rows={rows}
        selectedIndex={null}
        onSelect={onSelect}
      />,
    );
    const bodyRows = screen.getAllByRole("row").slice(1);
    const first = rowAt(bodyRows, 0);
    const second = rowAt(bodyRows, 1);

    // Act
    fireEvent.click(second);
    fireEvent.keyDown(first, { key: "Enter" });
    fireEvent.keyDown(second, { key: " " });
    fireEvent.keyDown(second, { key: "a" });

    // Assert
    expect(onSelect.mock.calls).toEqual([[9], [3], [9]]);
  });

  it("renders the empty state", () => {
    // Arrange
    const rows: { index: number; cells: string[] }[] = [];

    // Act
    render(
      <IndexedRowTable
        caption="Empty"
        columns={columns}
        rows={rows}
        selectedIndex={null}
        onSelect={jest.fn()}
      />,
    );

    // Assert
    expect(screen.getByRole("cell")).toHaveTextContent("No rows.");
    expect(screen.getByRole("cell")).toHaveAttribute("colspan", "3");
  });
});
