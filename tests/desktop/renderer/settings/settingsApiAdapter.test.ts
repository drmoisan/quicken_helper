import type { SettingsApi } from "../../../../desktop/renderer/settings/settingsApi";
import { createSettingsApiAdapter } from "../../../../desktop/renderer/settings/settingsApiAdapter";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import {
  ACTIVE,
  INVALID,
  PROFILE,
  PROFILE_GET,
  RELOAD_REJECTED,
  STATUS,
  VALID,
} from "./settings-fixtures";

afterEach(() => {
  jest.resetAllMocks();
});

describe("createSettingsApiAdapter", () => {
  it.each([
    [
      "categories.definition.status",
      STATUS,
      (api: SettingsApi) => api.definitionStatus(),
    ],
    [
      "categories.definition.reload",
      RELOAD_REJECTED,
      (api: SettingsApi) => api.reloadDefinition(),
    ],
    [
      "categories.definition.validation",
      INVALID,
      (api: SettingsApi) => api.definitionValidation(),
    ],
    [
      "categories.versions.list",
      { versions: [ACTIVE] },
      (api: SettingsApi) => api.listVersions(),
    ],
    [
      "categories.profile.get",
      PROFILE_GET,
      (api: SettingsApi) => api.getProfile(),
    ],
  ] as const)(
    "calls %s with empty params and returns a well-formed result",
    async (method, result, send) => {
      // Arrange
      const bridge = new FakeQuickenHelperApi();
      bridge.invoke.mockResolvedValueOnce({ ok: true, result });
      const api = createSettingsApiAdapter(bridge);

      // Act
      const outcome = await send(api);

      // Assert
      expect(bridge.invoke).toHaveBeenCalledWith(method, {});
      expect(outcome).toEqual({ ok: true, result });
    },
  );

  it("setProfile sends the profile params and returns the stored profile", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockResolvedValueOnce({
      ok: true,
      result: { profile: PROFILE },
    });
    const api = createSettingsApiAdapter(bridge);

    // Act
    const outcome = await api.setProfile({ profile: PROFILE });

    // Assert
    expect(bridge.invoke).toHaveBeenCalledWith("categories.profile.set", {
      profile: PROFILE,
    });
    expect(outcome).toEqual({ ok: true, result: { profile: PROFILE } });
  });

  it("passes a failed outcome through unchanged", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    const error = { code: -32007, message: "busy" };
    bridge.invoke.mockResolvedValueOnce({ ok: false, error });
    const api = createSettingsApiAdapter(bridge);

    // Act
    const outcome = await api.definitionStatus();

    // Assert
    expect(outcome).toEqual({ ok: false, error });
  });

  it("maps a rejected invocation to internal error -32603", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockRejectedValueOnce(new Error("closed"));
    const api = createSettingsApiAdapter(bridge);

    // Act
    const outcome = await api.getProfile();

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: {
        code: -32603,
        message: "The settings request could not be sent.",
      },
    });
  });

  it.each([
    ["a non-object result", null],
    ["a missing member", { working_copy_path: "p", last_validation: VALID }],
    [
      "a wrong member type",
      { active: ACTIVE, working_copy_path: 7, last_validation: VALID },
    ],
    [
      "an issue list that is not an array",
      {
        active: ACTIVE,
        working_copy_path: "p",
        last_validation: { valid: true, issues: {} },
      },
    ],
    [
      "a malformed issue",
      {
        active: ACTIVE,
        working_copy_path: "p",
        last_validation: { valid: false, issues: [{ code: 1 }] },
      },
    ],
  ])("maps %s to internal error -32603", async (_name, result) => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockResolvedValueOnce({ ok: true, result });
    const api = createSettingsApiAdapter(bridge);

    // Act
    const outcome = await api.definitionStatus();

    // Assert
    expect(outcome).toEqual({
      ok: false,
      error: {
        code: -32603,
        message: "Unexpected result from categories.definition.status.",
      },
    });
  });

  it("rejects a profile whose celebration dates are malformed", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockResolvedValueOnce({
      ok: true,
      result: { profile: { ...PROFILE, celebration_dates: [{ month: "9" }] } },
    });
    const api = createSettingsApiAdapter(bridge);

    // Act
    const outcome = await api.setProfile({ profile: PROFILE });

    // Assert
    expect(outcome.ok).toBe(false);
  });
});
