import {
  FLAG_REASONS,
  SPLIT_MODES,
  type ReviewSplit,
} from "../../../../desktop/shared/protocol/v1-review";
import {
  amountText,
  approvedSummaryLine,
  buildSummaryLine,
  dateText,
  describeReviewError,
  FLAG_REASON_LABELS,
  flagReasonLabel,
  flagReasonsText,
  OMITTED_AMOUNT_TEXT,
  QIF_REQUIRED_TEXT,
  REVIEW_STATE_LABELS,
  reviewStateLabel,
  SPLIT_MODE_LABELS,
  splitCategoryText,
  splitModeLabel,
} from "../../../../desktop/renderer/review/reviewFormat";

/** Build a split with defaults; `overrides` replaces any field. */
function split(overrides: Partial<ReviewSplit> = {}): ReviewSplit {
  return {
    position: 0,
    category: "Household",
    tag: "",
    memo: "Example Widget",
    amount: "-42.10",
    item_keys: ["item-0001"],
    ...overrides,
  };
}

describe("reviewFormat", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("labels every flag reason and every split mode", () => {
    // Arrange
    const reasons = Object.keys(FLAG_REASON_LABELS).sort();
    const modes = Object.keys(SPLIT_MODE_LABELS).sort();

    // Act
    const labels = FLAG_REASONS.map((reason) => flagReasonLabel(reason));
    const modeLabels = SPLIT_MODES.map((mode) => splitModeLabel(mode));

    // Assert
    expect(reasons).toEqual([...FLAG_REASONS].sort());
    expect(modes).toEqual([...SPLIT_MODES].sort());
    expect(labels).toEqual(Object.values(FLAG_REASON_LABELS));
    expect(new Set(labels).size).toBe(FLAG_REASONS.length);
    expect(modeLabels).toEqual([
      "One split per category and tag",
      "One split per item",
    ]);
  });

  it("labels the three review states", () => {
    // Arrange
    const states = ["pending", "flagged", "approved"] as const;

    // Act
    const labels = states.map((state) => reviewStateLabel(state));

    // Assert
    expect(labels).toEqual(["Pending", "Flagged", "Approved"]);
    expect(Object.keys(REVIEW_STATE_LABELS)).toEqual([...states]);
  });

  it("shows an unknown state, flag code, or split mode as received", () => {
    // Arrange
    const code = "new_code";

    // Act
    const labels = [
      reviewStateLabel(code),
      flagReasonLabel(code),
      splitModeLabel(code),
    ];

    // Assert
    expect(labels).toEqual(["new_code", "new_code", "new_code"]);
  });

  it("returns an amount as the received string", () => {
    // Arrange
    const amount = "-42.10";

    // Act
    const text = amountText(amount);

    // Assert
    expect(text).toBe("-42.10");
  });

  it("returns the omitted-amount text for a null amount", () => {
    // Arrange
    const amount = null;

    // Act
    const text = amountText(amount);

    // Assert
    expect(text).toBe(OMITTED_AMOUNT_TEXT);
  });

  it("shows a date as received and a null date as an empty string", () => {
    // Arrange
    const dated = "2025-03-04";

    // Act
    const texts = [dateText(dated), dateText(null)];

    // Assert
    expect(texts).toEqual(["2025-03-04", ""]);
  });

  it("joins flag reason labels and returns an empty string for no reasons", () => {
    // Arrange
    const reasons = ["zero_amount", "item_review"] as const;

    // Act
    const texts = [flagReasonsText(reasons), flagReasonsText([])];

    // Assert
    expect(texts).toEqual(["Every split is zero, Category needs review", ""]);
  });

  it("writes the category alone without a tag and category/tag with one", () => {
    // Arrange
    const untagged = split();
    const tagged = split({ tag: "Gift" });

    // Act
    const texts = [splitCategoryText(untagged), splitCategoryText(tagged)];

    // Assert
    expect(texts).toEqual(["Household", "Household/Gift"]);
  });

  it("summarizes a build result and reads a missing count as zero", () => {
    // Arrange
    const complete = { built: 2, unchanged: 1, flagged: 3 };
    const partial = { built: 4, unchanged: "1" };

    // Act
    const lines = [buildSummaryLine(complete), buildSummaryLine(partial)];

    // Assert
    expect(lines).toEqual([
      "Built 2, unchanged 1, flagged 3.",
      "Built 4, unchanged 0, flagged 0.",
    ]);
  });

  it("summarizes the approve-all-unflagged count", () => {
    // Arrange
    const count = 3;

    // Act
    const line = approvedSummaryLine(count);

    // Assert
    expect(line).toBe("Approved 3 unflagged rows.");
  });

  it("asks for a loaded QIF file for -32002 with required qif_loaded", () => {
    // Arrange
    const error = {
      code: -32002,
      message: "invalid_state",
      data: { required: "qif_loaded" },
    };

    // Act
    const described = describeReviewError(error, false);

    // Assert
    expect(described).toEqual({ severity: "error", text: QIF_REQUIRED_TEXT });
  });

  it("shows the message and detail of any other -32002 error", () => {
    // Arrange
    const withDetail = {
      code: -32002,
      message: "invalid_state",
      data: { detail: "unknown transaction_key", required: 7 },
    };
    const withoutData = { code: -32002, message: "invalid_state" };

    // Act
    const described = [
      describeReviewError(withDetail, false),
      describeReviewError(withoutData, false),
    ];

    // Assert
    expect(described).toEqual([
      { severity: "error", text: "invalid_state: unknown transaction_key" },
      { severity: "error", text: "invalid_state" },
    ]);
  });

  it("describes other codes as the Merge views do", () => {
    // Arrange
    const busy = { code: -32007, message: "busy" };
    const notFound = { code: -32005, message: "task_not_found" };

    // Act
    const described = [
      describeReviewError(busy, false),
      describeReviewError(notFound, true),
    ];

    // Assert
    expect(described).toEqual([
      { severity: "warning", text: "Another operation is running." },
      null,
    ]);
  });
});
