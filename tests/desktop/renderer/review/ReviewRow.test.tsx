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

import type { ReviewRow as ReviewRowData } from "../../../../desktop/shared/protocol/v1-review";
import {
  NO_CATEGORY_TEXT,
  ReviewRow,
  rowSummaryText,
} from "../../../../desktop/renderer/review/ReviewRow";
import { OMITTED_AMOUNT_TEXT } from "../../../../desktop/renderer/review/reviewFormat";
import { item, row, split } from "./reviewViewFixtures";

/** The callbacks passed to a rendered ReviewRow. */
interface RowCallbacks {
  readonly onToggle: jest.Mock;
  readonly onApprove: jest.Mock;
  readonly onSetCategory: jest.Mock;
  readonly onSetTag: jest.Mock;
}

/** Render one ReviewRow inside a list with recording callbacks. */
function renderRow(
  data: ReviewRowData,
  options: { readonly expanded?: boolean; readonly disabled?: boolean } = {},
): RowCallbacks {
  const callbacks = {
    onToggle: jest.fn(),
    onApprove: jest.fn(),
    onSetCategory: jest.fn(),
    onSetTag: jest.fn(),
  };
  render(
    <ul>
      <ReviewRow
        row={data}
        expanded={options.expanded ?? false}
        disabled={options.disabled ?? false}
        {...callbacks}
      />
    </ul>,
  );
  return callbacks;
}

/** A row with a tagged split, a second split, and one flagged item without a category. */
const detailedRow = row("txn-0001", {
  review_state: "flagged",
  flag_reasons: ["missing_category", "item_low_confidence"],
  splits: [
    split({ position: 0, tag: "Gift" }),
    split({
      position: 1,
      category: "Garden",
      memo: "Example Seeds",
      amount: "-1.00",
    }),
  ],
  items: [
    item(),
    item({
      item_key: "item-0002",
      description: "Example Seeds",
      category: null,
      amount: null,
      flags: ["missing_category"],
    }),
  ],
});

describe("ReviewRow", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    cleanup();
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("writes the summary with the date when present and without it otherwise", () => {
    // Arrange
    const dated = row("txn-0001");
    const undated = row("txn-0002", { date: null, review_state: "approved" });

    // Act
    const texts = [rowSummaryText(dated), rowSummaryText(undated)];

    // Assert
    expect(texts).toEqual([
      "2025-03-04 Example Store -42.10, Pending",
      "Example Store -42.10, Approved",
    ]);
  });

  it("shows the summary and flags but no splits or items when collapsed", () => {
    // Arrange
    const data = detailedRow;

    // Act
    renderRow(data);

    // Assert
    const entry = within(
      screen.getByRole("listitem", { name: "Transaction txn-0001" }),
    );
    expect(
      entry.getByText("2025-03-04 Example Store -42.10, Flagged"),
    ).toBeVisible();
    expect(
      entry.getByText(
        "Flags: Item without a category, Low-confidence category",
      ),
    ).toBeVisible();
    expect(entry.getByRole("button", { name: "Expand" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
    expect(entry.queryByRole("list", { name: "Splits" })).toBeNull();
    expect(entry.queryByRole("list", { name: "Items" })).toBeNull();
  });

  it("shows no flag line for an unflagged row", () => {
    // Arrange
    const data = row("txn-0001");

    // Act
    renderRow(data);

    // Assert
    expect(screen.queryByText(/^Flags:/)).toBeNull();
  });

  it("shows every split and item keyed by position and item key when expanded", () => {
    // Arrange
    const data = detailedRow;

    // Act
    renderRow(data, { expanded: true });

    // Assert
    expect(screen.getByRole("button", { name: "Collapse" })).toHaveAttribute(
      "aria-expanded",
      "true",
    );
    const splits = screen.getByRole("list", { name: "Splits" });
    expect(
      Array.from(splits.querySelectorAll("p"), (line) => line.textContent),
    ).toEqual([
      "Household/Gift: Example Widget -42.10",
      "Garden: Example Seeds -1.00",
    ]);
    const items = screen.getByRole("list", { name: "Items" });
    expect(
      Array.from(items.querySelectorAll("p"), (line) => line.textContent),
    ).toEqual([
      "Example Widget: Household 42.10",
      `Example Seeds: ${NO_CATEGORY_TEXT} ${OMITTED_AMOUNT_TEXT}`,
      "Flags: Item without a category",
    ]);
  });

  it("passes the transaction key to the toggle and approve callbacks", () => {
    // Arrange
    const callbacks = renderRow(detailedRow);

    // Act
    fireEvent.click(screen.getByRole("button", { name: "Expand" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));

    // Assert
    expect(callbacks.onToggle).toHaveBeenCalledWith("txn-0001");
    expect(callbacks.onApprove).toHaveBeenCalledWith("txn-0001");
  });

  it("passes the transaction key, item key, and category to the category callback", () => {
    // Arrange
    const callbacks = renderRow(detailedRow, { expanded: true });
    fireEvent.change(
      screen.getByRole("textbox", { name: "Category for Example Seeds" }),
      { target: { value: "Garden" } },
    );

    // Act
    fireEvent.click(
      screen.getByRole("button", { name: "Save category for Example Seeds" }),
    );

    // Assert
    expect(callbacks.onSetCategory).toHaveBeenCalledWith(
      "txn-0001",
      "item-0002",
      "Garden",
    );
  });

  it("passes the transaction key, position, and tag to the tag callback", () => {
    // Arrange
    const callbacks = renderRow(detailedRow, { expanded: true });
    fireEvent.change(screen.getByRole("textbox", { name: "Tag for split 1" }), {
      target: { value: "Spring" },
    });

    // Act
    fireEvent.click(
      screen.getByRole("button", { name: "Set tag for split 1" }),
    );

    // Assert
    expect(callbacks.onSetTag).toHaveBeenCalledWith("txn-0001", 1, "Spring");
  });

  it("disables Approve and every editor but not Expand when disabled", () => {
    // Arrange
    const data = detailedRow;

    // Act
    renderRow(data, { expanded: true, disabled: true });

    // Assert
    expect(screen.getByRole("button", { name: "Collapse" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Approve" })).toBeDisabled();
    expect(
      screen.getByRole("textbox", { name: "Tag for split 0" }),
    ).toBeDisabled();
    expect(
      screen.getByRole("textbox", { name: "Category for Example Widget" }),
    ).toBeDisabled();
  });
});
