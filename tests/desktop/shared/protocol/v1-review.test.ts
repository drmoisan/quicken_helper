import {
  FLAG_REASONS,
  REVIEW_METHOD_NAME_RECORD,
  SPLIT_MODES,
} from "../../../../desktop/shared/protocol/v1-review";

describe("v1-review", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("FLAG_REASONS lists the thirteen SB12 codes", () => {
    // Arrange
    const expected = [
      "order_unreconciled",
      "charge_mismatch",
      "multi_charge_unreconciled",
      "tax_inconsistent",
      "sub_cent_amount",
      "missing_category",
      "zero_amount",
      "deposit_unlinked",
      "charge_items_unknown",
      "fee_kinds_unknown",
      "category_field_too_long",
      "item_low_confidence",
      "item_review",
    ];

    // Act
    const actual = [...FLAG_REASONS];

    // Assert
    expect(actual).toEqual(expected);
  });

  it("SPLIT_MODES lists per_category_tag and per_item", () => {
    // Arrange
    const expected = ["per_category_tag", "per_item"];

    // Act
    const actual = [...SPLIT_MODES];

    // Assert
    expect(actual).toEqual(expected);
  });

  it("REVIEW_METHOD_NAME_RECORD keys are the seven review methods", () => {
    // Arrange
    const expected = [
      "review.items.set_category",
      "review.rows.approve",
      "review.rows.approve_unflagged",
      "review.rows.list",
      "review.settings.set_split_mode",
      "review.splits.build",
      "review.splits.set_tag",
    ];

    // Act
    const actual = Object.keys(REVIEW_METHOD_NAME_RECORD).sort();

    // Assert
    expect(actual).toEqual(expected);
  });
});
