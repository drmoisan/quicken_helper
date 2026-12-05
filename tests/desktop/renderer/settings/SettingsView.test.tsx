/**
 * @jest-environment jsdom
 */
import "@testing-library/jest-dom";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";

import { SettingsView } from "../../../../desktop/renderer/settings/SettingsView";
import {
  BUSY_MESSAGE,
  IO_ERROR_MESSAGE,
  PROFILE_SAVED_MESSAGE,
  RELOAD_REJECTED_MESSAGE,
  STORAGE_UNAVAILABLE_MESSAGE,
} from "../../../../desktop/renderer/settings/settingsState";
import {
  ACTIVE,
  INVALID,
  OLDER,
  RELOAD_REJECTED,
  failed,
  fakeSettingsApi,
  ok,
  type FakeSettingsApi,
} from "./settings-fixtures";

afterEach(() => {
  cleanup();
  jest.resetAllMocks();
});

/** Render the view over `api` and let the mount calls settle. */
async function renderView(api: FakeSettingsApi): Promise<void> {
  render(<SettingsView api={api} />);
  await act(async () => {
    await Promise.resolve();
  });
}

/** Click a button by name and let the resulting calls settle. */
async function click(name: string): Promise<void> {
  await act(async () => {
    fireEvent.click(screen.getByRole("button", { name }));
    await Promise.resolve();
  });
}

describe("SettingsView", () => {
  it("calls status, versions, and profile once on mount and renders them", async () => {
    // Arrange
    const api = fakeSettingsApi();

    // Act
    await renderView(api);

    // Assert
    expect(api.definitionStatus).toHaveBeenCalledTimes(1);
    expect(api.listVersions).toHaveBeenCalledTimes(1);
    expect(api.getProfile).toHaveBeenCalledTimes(1);
    expect(api.reloadDefinition).not.toHaveBeenCalled();
    expect(screen.getByText(OLDER.content_hash)).toBeInTheDocument();
    expect(screen.getByLabelText("Label of child 2")).toHaveValue("child-2");
    expect(screen.queryByText("Loading settings.")).not.toBeInTheDocument();
  });

  it("shows the loading text until the mount calls finish", () => {
    // Arrange
    const api = fakeSettingsApi();

    // Act
    render(<SettingsView api={api} />);

    // Assert
    expect(screen.getByText("Loading settings.")).toBeInTheDocument();
  });

  it.each([
    [
      "status",
      (api: FakeSettingsApi) => {
        api.definitionStatus.mockReturnValueOnce(failed(-32003, "io_error"));
      },
    ],
    [
      "versions",
      (api: FakeSettingsApi) => {
        api.listVersions.mockReturnValueOnce(failed(-32003, "io_error"));
      },
    ],
    [
      "profile",
      (api: FakeSettingsApi) => {
        api.getProfile.mockReturnValueOnce(failed(-32003, "io_error"));
      },
    ],
  ])("shows the I/O message when the %s call fails", async (_name, arrange) => {
    // Arrange
    const api = fakeSettingsApi();
    arrange(api);

    // Act
    await renderView(api);

    // Assert
    expect(screen.getByText(IO_ERROR_MESSAGE)).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Reload definition" }),
    ).not.toBeInTheDocument();
  });

  it.each([
    [
      "status",
      (api: FakeSettingsApi) => {
        api.definitionStatus.mockReturnValueOnce(
          failed(-32002, "invalid_state", { required: "storage" }),
        );
      },
    ],
    [
      "versions",
      (api: FakeSettingsApi) => {
        api.listVersions.mockReturnValueOnce(
          failed(-32002, "invalid_state", { required: "storage" }),
        );
      },
    ],
    [
      "status and versions",
      (api: FakeSettingsApi) => {
        api.definitionStatus.mockReturnValueOnce(
          failed(-32002, "invalid_state", { required: "storage" }),
        );
        api.listVersions.mockReturnValueOnce(
          failed(-32002, "invalid_state", { required: "storage" }),
        );
      },
    ],
  ])(
    "renders the profile editor and the storage message when the %s call answers -32002",
    async (_name, arrange) => {
      // Arrange
      const api = fakeSettingsApi();
      arrange(api);

      // Act
      await renderView(api);

      // Assert
      expect(screen.getByText(STORAGE_UNAVAILABLE_MESSAGE)).toBeInTheDocument();
      expect(screen.getByLabelText("Label of child 2")).toHaveValue("child-2");
      expect(
        screen.queryByRole("button", { name: "Reload definition" }),
      ).not.toBeInTheDocument();
    },
  );

  it("saves the profile while storage is not ready", async () => {
    // Arrange
    const api = fakeSettingsApi();
    api.definitionStatus.mockReturnValueOnce(
      failed(-32002, "invalid_state", { required: "storage" }),
    );
    await renderView(api);

    // Act
    await click("Save profile");

    // Assert
    expect(api.setProfile).toHaveBeenCalledTimes(1);
    expect(screen.getByText(PROFILE_SAVED_MESSAGE)).toBeInTheDocument();
  });

  it("shows the storage message without the editor when the profile call also fails", async () => {
    // Arrange
    const api = fakeSettingsApi();
    api.definitionStatus.mockReturnValueOnce(
      failed(-32002, "invalid_state", { required: "storage" }),
    );
    api.getProfile.mockReturnValueOnce(failed(-32003, "io_error"));

    // Act
    await renderView(api);

    // Assert
    expect(screen.getByText(STORAGE_UNAVAILABLE_MESSAGE)).toBeInTheDocument();
    expect(screen.queryByLabelText("Label of child 2")).not.toBeInTheDocument();
    expect(screen.queryByText("Loading settings.")).not.toBeInTheDocument();
  });

  it("ignores results that arrive after unmount", async () => {
    // Arrange
    const api = fakeSettingsApi();
    const { unmount } = render(<SettingsView api={api} />);

    // Act
    unmount();
    await act(async () => {
      await Promise.resolve();
    });

    // Assert
    expect(api.definitionStatus).toHaveBeenCalledTimes(1);
  });

  it("shows the rejection, the issues, and the unchanged version, then refreshes versions", async () => {
    // Arrange
    const api = fakeSettingsApi();
    api.reloadDefinition.mockReturnValueOnce(ok(RELOAD_REJECTED));
    await renderView(api);

    // Act
    await click("Reload definition");

    // Assert
    expect(screen.getByText(RELOAD_REJECTED_MESSAGE)).toBeInTheDocument();
    const issue = INVALID.issues[0];
    expect(
      screen.getByText(
        `${String(issue?.code)} at ${String(issue?.element_path)}: ${String(issue?.reason)}`,
      ),
    ).toBeInTheDocument();
    expect(screen.getAllByText(ACTIVE.content_hash).length).toBeGreaterThan(0);
    expect(api.listVersions).toHaveBeenCalledTimes(2);
  });

  it("shows the accepted message after an accepted reload", async () => {
    // Arrange
    const api = fakeSettingsApi();
    await renderView(api);

    // Act
    await click("Reload definition");

    // Assert
    expect(
      screen.getByText("The definition was reloaded."),
    ).toBeInTheDocument();
    expect(api.listVersions).toHaveBeenCalledTimes(2);
  });

  it("shows the busy message on -32007 and does not retry", async () => {
    // Arrange
    const api = fakeSettingsApi();
    api.reloadDefinition.mockReturnValueOnce(failed(-32007, "busy"));
    await renderView(api);

    // Act
    await click("Reload definition");

    // Assert
    expect(screen.getByText(BUSY_MESSAGE)).toBeInTheDocument();
    expect(api.reloadDefinition).toHaveBeenCalledTimes(1);
    expect(api.listVersions).toHaveBeenCalledTimes(1);
  });

  it("shows a failed version refresh after a reload", async () => {
    // Arrange
    const api = fakeSettingsApi();
    await renderView(api);
    api.listVersions.mockReturnValueOnce(failed(-32003, "io_error"));

    // Act
    await click("Reload definition");

    // Assert
    expect(screen.getByText(IO_ERROR_MESSAGE)).toBeInTheDocument();
  });

  it("saves the profile and shows the saved message", async () => {
    // Arrange
    const api = fakeSettingsApi();
    await renderView(api);

    // Act
    await click("Save profile");

    // Assert
    expect(api.setProfile).toHaveBeenCalledTimes(1);
    expect(screen.getByText(PROFILE_SAVED_MESSAGE)).toBeInTheDocument();
  });

  it("shows the failing path on -32602", async () => {
    // Arrange
    const api = fakeSettingsApi();
    api.setProfile.mockReturnValueOnce(
      failed(-32602, "invalid_params", {
        param: "profile.children[1].birth_date",
        reason: "birth date is in the future",
      }),
    );
    await renderView(api);

    // Act
    await click("Save profile");

    // Assert
    expect(
      screen.getByText(
        "Invalid value at profile.children[1].birth_date: birth date is in the future",
      ),
    ).toBeInTheDocument();
  });

  it("shows the I/O message on -32003 from save", async () => {
    // Arrange
    const api = fakeSettingsApi();
    api.setProfile.mockReturnValueOnce(failed(-32003, "io_error"));
    await renderView(api);

    // Act
    await click("Save profile");

    // Assert
    expect(screen.getByText(IO_ERROR_MESSAGE)).toBeInTheDocument();
    expect(api.setProfile).toHaveBeenCalledTimes(1);
  });
});
