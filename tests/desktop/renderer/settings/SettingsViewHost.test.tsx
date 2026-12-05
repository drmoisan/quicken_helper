/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import { act, cleanup, render, screen } from "@testing-library/react";

import { SettingsViewHost } from "../../../../desktop/renderer/settings/SettingsViewHost";
import { FakeQuickenHelperApi } from "../../support/fake-quicken-helper-api";
import { PROFILE_GET, STATUS } from "./settings-fixtures";

afterEach(() => {
  cleanup();
  Reflect.deleteProperty(window, "quickenHelper");
  jest.resetAllMocks();
});

describe("SettingsViewHost", () => {
  it("renders nothing outside the desktop shell", () => {
    // Arrange / Act
    const { container } = render(<SettingsViewHost />);

    // Assert
    expect(container).toBeEmptyDOMElement();
  });

  it("renders the settings view over the bridge without a status listener", async () => {
    // Arrange
    const bridge = new FakeQuickenHelperApi();
    bridge.invoke.mockImplementation((method: string) => {
      // Answer each mount call with its fixture result.
      if (method === "categories.definition.status") {
        return Promise.resolve({ ok: true, result: STATUS });
      }
      if (method === "categories.versions.list") {
        return Promise.resolve({ ok: true, result: { versions: [] } });
      }
      return Promise.resolve({ ok: true, result: PROFILE_GET });
    });
    Reflect.set(window, "quickenHelper", bridge);

    // Act
    render(<SettingsViewHost />);
    await act(async () => {
      await Promise.resolve();
    });

    // Assert
    expect(
      screen.getByRole("heading", { name: "Settings" }),
    ).toBeInTheDocument();
    expect(screen.getByText(STATUS.working_copy_path)).toBeInTheDocument();
    expect(bridge.invoke).toHaveBeenCalledTimes(3);
    expect(bridge.statusListeners.size).toBe(0);
  });
});
