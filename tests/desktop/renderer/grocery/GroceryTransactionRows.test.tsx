/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";

import {
  GroceryTransactionRows,
  type GroceryTransactionRowsProps,
} from "../../../../desktop/renderer/grocery/GroceryTransactionRows";
import { TRANSACTION_MISMATCH, TRANSACTION_OK } from "./groceryFixtures";

/** The correction handler type of the component. */
type OnCorrect = GroceryTransactionRowsProps["onCorrect"];

afterEach(() => {
  cleanup();
  jest.resetAllMocks();
});

/** A correction handler that records its calls. */
function recorder(): jest.MockedFunction<OnCorrect> {
  return jest.fn<ReturnType<OnCorrect>, Parameters<OnCorrect>>();
}

describe("GroceryTransactionRows", () => {
  it("states that no transaction is stored for an empty report", () => {
    // Arrange / Act
    render(
      <GroceryTransactionRows
        transactions={[]}
        correctionDisabled={false}
        onCorrect={recorder()}
      />,
    );

    // Assert
    expect(
      screen.getByText("No analyzed grocery transactions are stored."),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText("Grocery transactions")).toBeNull();
  });

  it("expands and collapses each row independently", () => {
    // Arrange
    render(
      <GroceryTransactionRows
        transactions={[TRANSACTION_OK, TRANSACTION_MISMATCH]}
        correctionDisabled={false}
        onCorrect={recorder()}
      />,
    );
    const first = screen.getByRole("button", {
      name: "2026-01-05 Synthetic Grocer",
    });
    const second = screen.getByRole("button", {
      name: "2026-01-12 Example Market",
    });

    // Act
    fireEvent.click(first);
    fireEvent.click(second);
    const bothOpen = screen.getAllByRole("button", { expanded: true }).length;
    fireEvent.click(first);

    // Assert
    expect(bothOpen).toBe(2);
    expect(first).toHaveAttribute("aria-expanded", "false");
    expect(second).toHaveAttribute("aria-expanded", "true");
    expect(
      screen.queryByLabelText("Items of 2026-01-05 Synthetic Grocer"),
    ).toBeNull();
    expect(
      screen.getByLabelText("Items of 2026-01-12 Example Market"),
    ).toHaveTextContent("Whole Milk 1 gal Classification: necessary");
  });

  it("calls onCorrect with the other classification of the item", () => {
    // Arrange
    const onCorrect = recorder();
    render(
      <GroceryTransactionRows
        transactions={[TRANSACTION_OK]}
        correctionDisabled={false}
        onCorrect={onCorrect}
      />,
    );
    fireEvent.click(
      screen.getByRole("button", { name: "2026-01-05 Synthetic Grocer" }),
    );

    // Act
    fireEvent.click(
      screen.getByRole("button", {
        name: "Mark Large Eggs 12 ct as discretionary",
      }),
    );
    fireEvent.click(
      screen.getByRole("button", {
        name: "Mark Seasonal Snack Mix as necessary",
      }),
    );

    // Assert
    expect(onCorrect.mock.calls).toEqual([
      ["Large Eggs 12 ct", "discretionary"],
      ["Seasonal Snack Mix", "necessary"],
    ]);
  });

  it("disables the correction controls when corrections are disabled", () => {
    // Arrange
    render(
      <GroceryTransactionRows
        transactions={[TRANSACTION_OK]}
        correctionDisabled
        onCorrect={recorder()}
      />,
    );

    // Act
    fireEvent.click(
      screen.getByRole("button", { name: "2026-01-05 Synthetic Grocer" }),
    );

    // Assert
    expect(
      screen.getByRole("button", {
        name: "Mark Large Eggs 12 ct as discretionary",
      }),
    ).toBeDisabled();
  });
});
