import { createElement, type ReactElement } from "react";

import {
  ORDER_SOURCES,
  validateOrderSources,
  type OrderSourceEntry,
} from "../../../../desktop/renderer/orders/sources";

/** A panel component that renders an empty paragraph. */
function Panel(): ReactElement {
  return createElement("p");
}

/** Build a registry entry with the given id and label. */
function entry(id: string, label = "Example export"): OrderSourceEntry {
  return { id, label, Panel };
}

describe("order source registry", () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.resetAllMocks();
  });

  it("ORDER_SOURCES is a validated registry", () => {
    // Act
    const validated = validateOrderSources(ORDER_SOURCES);

    // Assert
    expect(validated).toBe(ORDER_SOURCES);
  });

  it("ORDER_SOURCES ships the Amazon, Target, Walmart, and receipt sources", () => {
    // Act
    const shipped = ORDER_SOURCES.map((source) => source.id);

    // Assert
    expect(shipped).toEqual(["amazon", "target", "walmart", "receipt"]);
  });

  it("returns valid entries unchanged", () => {
    // Arrange
    const entries = [entry("example-export"), entry("second-source-2")];

    // Act
    const validated = validateOrderSources(entries);

    // Assert
    expect(validated).toBe(entries);
  });

  it("rejects an empty id", () => {
    // Act
    const act = (): unknown => validateOrderSources([entry("")]);

    // Assert
    expect(act).toThrow('Order source id "" is empty.');
  });

  it("rejects a non-kebab-case id", () => {
    // Act
    const act = (): unknown => validateOrderSources([entry("Example_Export")]);

    // Assert
    expect(act).toThrow(
      'Order source id "Example_Export" is not lowercase kebab-case.',
    );
  });

  it("rejects an empty label", () => {
    // Act
    const act = (): unknown =>
      validateOrderSources([entry("example-export", " ")]);

    // Assert
    expect(act).toThrow('Order source "example-export" has an empty label.');
  });

  it("rejects a duplicate id", () => {
    // Act
    const act = (): unknown =>
      validateOrderSources([entry("example-export"), entry("example-export")]);

    // Assert
    expect(act).toThrow(
      'Order source id "example-export" is registered twice.',
    );
  });
});
