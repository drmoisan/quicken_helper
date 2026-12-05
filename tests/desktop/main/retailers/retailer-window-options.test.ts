import {
  buildRetailerWindowOptions,
  createRetailerNavigationGuard,
  denyPermissionCheck,
  denyPermissionRequest,
  denyRetailerWindowOpen,
  isAllowedRetailerNavigation,
} from "../../../../desktop/main/retailers/retailer-window-options";
import {
  SYNTHETIC_HOST,
  syntheticProfile,
} from "../../support/synthetic-retailer-profile";

describe("retailer-window-options", () => {
  it("options have the fixed security values and no preload key", () => {
    // Arrange
    const session = { partition: "persist:retailer-synthetic" };

    // Act
    const options = buildRetailerWindowOptions(session);

    // Assert
    expect(options).toEqual({
      show: false,
      webPreferences: {
        contextIsolation: true,
        nodeIntegration: false,
        sandbox: true,
        webSecurity: true,
        devTools: false,
        session,
      },
    });
    expect(Object.keys(options.webPreferences)).not.toContain("preload");
    expect(options.webPreferences.session).toBe(session);
  });

  it("permission handlers deny every permission", () => {
    // Arrange
    const permissions = [
      "media",
      "geolocation",
      "notifications",
      "clipboard-read",
    ];
    const granted: boolean[] = [];

    // Act
    for (const permission of permissions) {
      denyPermissionRequest({}, permission, (value) => {
        granted.push(value);
      });
    }
    const checks = permissions.map(() => denyPermissionCheck());

    // Assert
    expect(granted).toEqual([false, false, false, false]);
    expect(checks).toEqual([false, false, false, false]);
  });

  it("navigation guard allows an allowlisted https URL", () => {
    // Arrange
    const blocked: number[] = [];
    const guard = createRetailerNavigationGuard(syntheticProfile(), () => {
      blocked.push(1);
    });
    const event = { preventDefault: jest.fn() };

    // Act
    guard(event, `https://${SYNTHETIC_HOST}/orders?page=2`);

    // Assert
    expect(event.preventDefault).not.toHaveBeenCalled();
    expect(blocked).toEqual([]);
    expect(
      isAllowedRetailerNavigation(
        `https://${SYNTHETIC_HOST}/login`,
        syntheticProfile(),
      ),
    ).toBe(true);
  });

  it.each([
    ["non-https", `http://${SYNTHETIC_HOST}/orders`],
    ["foreign host", "https://other.invalid/orders"],
    ["unparseable string", "not a url"],
  ])("navigation guard blocks (%s)", (_name, url) => {
    // Arrange
    const blocked: number[] = [];
    const guard = createRetailerNavigationGuard(syntheticProfile(), () => {
      blocked.push(1);
    });
    const event = { preventDefault: jest.fn() };

    // Act
    guard(event, url);

    // Assert
    expect(event.preventDefault).toHaveBeenCalledTimes(1);
    expect(blocked).toEqual([1]);
  });

  it("window-open handler denies every URL", () => {
    // Arrange
    const urls = [`https://${SYNTHETIC_HOST}/orders`, "https://other.invalid/"];

    // Act
    const actions = urls.map(() => denyRetailerWindowOpen());

    // Assert
    expect(actions).toEqual([{ action: "deny" }, { action: "deny" }]);
  });
});
