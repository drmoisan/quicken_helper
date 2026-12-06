import { ORDER_SOURCES } from "../../../../desktop/renderer/orders/sources";
import {
  TARGET_SOURCE_LABEL,
  TargetSyncPanel,
} from "../../../../desktop/renderer/orders/target/TargetSyncPanel";
import {
  WALMART_SOURCE_LABEL,
  WalmartSyncPanel,
} from "../../../../desktop/renderer/orders/walmart/WalmartSyncPanel";

describe("order source registry retailer entries", () => {
  afterEach(() => {
    jest.resetAllMocks();
  });

  it("registry holds the Target and Walmart entries from their own component files", () => {
    // Arrange
    const byId = (id: string) => ORDER_SOURCES.find((entry) => entry.id === id);

    // Act
    const target = byId("target");
    const walmart = byId("walmart");

    // Assert
    expect(target).toEqual({
      id: "target",
      label: TARGET_SOURCE_LABEL,
      Panel: TargetSyncPanel,
    });
    expect(walmart).toEqual({
      id: "walmart",
      label: WALMART_SOURCE_LABEL,
      Panel: WalmartSyncPanel,
    });
  });
});
