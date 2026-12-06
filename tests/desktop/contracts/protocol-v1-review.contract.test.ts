import { readFileSync } from "node:fs";

import { isJsonObject } from "../../../desktop/shared/protocol/json-rpc";
import {
  FLAG_REASONS,
  SPLIT_MODES,
} from "../../../desktop/shared/protocol/v1-review";

// Contract tests pin the review enumerations of the hand-written protocol types to the
// committed v1 schemas (issue 68, SB27). They read committed files through literal paths
// relative to the repository root and write nothing.

/**
 * Return the `$defs` object of a parsed schema document.
 *
 * @param text The schema file text.
 * @returns The `$defs` object.
 */
function schemaDefs(text: string): Record<string, unknown> {
  const parsed: unknown = JSON.parse(text);
  if (!isJsonObject(parsed) || !isJsonObject(parsed.$defs)) {
    throw new Error("The schema has no $defs object.");
  }
  return parsed.$defs;
}

/**
 * Return the `enum` array of one definition.
 *
 * @param definition The definition value.
 * @returns The enumeration values.
 */
function enumOf(definition: unknown): unknown[] {
  if (!isJsonObject(definition) || !Array.isArray(definition.enum)) {
    throw new Error("The definition has no enum array.");
  }
  return definition.enum;
}

const reviewDefs = schemaDefs(
  readFileSync("contracts/sidecar-protocol/v1/review.schema.json", "utf8"),
);
const commonDefs = schemaDefs(
  readFileSync("contracts/sidecar-protocol/v1/common.schema.json", "utf8"),
);

describe("protocol v1 review contract", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("flag_reason enum equals FLAG_REASONS", () => {
    // Arrange
    const definition = reviewDefs.flag_reason;

    // Act
    const values = enumOf(definition);

    // Assert
    expect(values).toEqual([...FLAG_REASONS]);
  });

  it("split_mode enum equals SPLIT_MODES", () => {
    // Arrange
    const reference = reviewDefs.split_mode;

    // Act
    const values = enumOf(commonDefs.splits_mode);

    // Assert
    expect(reference).toEqual({
      $ref: "common.schema.json#/$defs/splits_mode",
    });
    expect(values).toEqual([...SPLIT_MODES]);
  });
});
