import {
  BUSY_MESSAGE,
  INITIAL_SETTINGS_STATE,
  IO_ERROR_MESSAGE,
  PROFILE_SAVED_MESSAGE,
  RELOAD_ACCEPTED_MESSAGE,
  RELOAD_REJECTED_MESSAGE,
  STORAGE_UNAVAILABLE_MESSAGE,
  describeSettingsError,
  isStorageUnavailable,
  settingsReducer,
  type SettingsState,
} from "../../../../desktop/renderer/settings/settingsState";
import {
  ACTIVE,
  INVALID,
  OLDER,
  PROFILE,
  PROFILE_GET,
  RELOAD_REJECTED,
  STATUS,
  VALID,
} from "./settings-fixtures";

/** Return the state after the mount calls succeeded. */
function loadedState(): SettingsState {
  return settingsReducer(INITIAL_SETTINGS_STATE, {
    type: "loaded",
    status: STATUS,
    versions: [ACTIVE],
    profile: PROFILE_GET,
  });
}

describe("describeSettingsError", () => {
  it.each([
    [{ code: -32007, message: "busy" }, BUSY_MESSAGE],
    [{ code: -32003, message: "io_error" }, IO_ERROR_MESSAGE],
    [
      {
        code: -32602,
        message: "invalid_params",
        data: { param: "profile.children[1].birth_date", reason: "bad date" },
      },
      "Invalid value at profile.children[1].birth_date: bad date",
    ],
    [
      { code: -32602, message: "invalid_params", data: "x" },
      "Invalid value: invalid_params",
    ],
    [
      { code: -32602, message: "invalid_params", data: { param: 3 } },
      "Invalid value: invalid_params",
    ],
    [
      { code: -32603, message: "internal_error" },
      "Request failed (code -32603): internal_error",
    ],
    [
      { code: -32002, message: "invalid_state", data: { required: "storage" } },
      STORAGE_UNAVAILABLE_MESSAGE,
    ],
    [
      {
        code: -32002,
        message: "invalid_state",
        data: { required: "excel_loaded" },
      },
      "Request failed (code -32002): invalid_state",
    ],
  ])("describes %j as %s", (error, expected) => {
    // Arrange / Act
    const text = describeSettingsError(error);

    // Assert
    expect(text).toBe(expected);
  });
});

describe("isStorageUnavailable", () => {
  it.each([
    [
      "storage",
      { code: -32002, message: "invalid_state", data: { required: "storage" } },
      true,
    ],
    [
      "another requirement",
      { code: -32002, message: "invalid_state", data: { required: "qif" } },
      false,
    ],
    [
      "non-object data",
      { code: -32002, message: "invalid_state", data: "storage" },
      false,
    ],
    [
      "another code",
      { code: -32003, message: "io_error", data: { required: "storage" } },
      false,
    ],
  ])("classifies %s as %s", (_label, error, expected) => {
    // Arrange / Act
    const result = isStorageUnavailable(error);

    // Assert
    expect(result).toBe(expected);
  });
});

describe("settingsReducer", () => {
  it("loads the profile without the definition on definitionUnavailable", () => {
    // Arrange / Act
    const state = settingsReducer(INITIAL_SETTINGS_STATE, {
      type: "definitionUnavailable",
      profile: PROFILE_GET,
      error: {
        code: -32002,
        message: "invalid_state",
        data: { required: "storage" },
      },
    });

    // Assert
    expect(state.phase).toBe("loaded");
    expect(state.status).toBeNull();
    expect(state.versions).toEqual([]);
    expect(state.profile).toBe(PROFILE);
    expect(state.profileValidation).toBe(VALID);
    expect(state.message).toBe(STORAGE_UNAVAILABLE_MESSAGE);
  });

  it("starts loading with no data", () => {
    // Assert
    expect(INITIAL_SETTINGS_STATE.phase).toBe("loading");
    expect(INITIAL_SETTINGS_STATE.status).toBeNull();
  });

  it("stores the mount results on loaded", () => {
    // Arrange / Act
    const state = loadedState();

    // Assert
    expect(state.phase).toBe("loaded");
    expect(state.status).toBe(STATUS);
    expect(state.versions).toEqual([ACTIVE]);
    expect(state.profile).toBe(PROFILE);
    expect(state.profileValidation).toBe(VALID);
  });

  it("marks a request in flight and clears the message on started", () => {
    // Arrange
    const failed = settingsReducer(loadedState(), {
      type: "failed",
      error: { code: -32007, message: "busy" },
    });

    // Act
    const state = settingsReducer(failed, { type: "started" });

    // Assert
    expect(state.busy).toBe(true);
    expect(state.message).toBeNull();
  });

  it("keeps the active version and shows the issues on a rejected reload", () => {
    // Arrange
    const started = settingsReducer(loadedState(), { type: "started" });

    // Act
    const state = settingsReducer(started, {
      type: "reloaded",
      result: RELOAD_REJECTED,
    });

    // Assert
    expect(state.busy).toBe(false);
    expect(state.reloadMessage).toBe(RELOAD_REJECTED_MESSAGE);
    expect(state.status?.last_validation.issues).toEqual(INVALID.issues);
    expect(state.status?.active).toEqual(ACTIVE);
    expect(state.status?.last_validation).toEqual(INVALID);
  });

  it("replaces the active version on an accepted reload", () => {
    // Arrange
    const rejected = settingsReducer(loadedState(), {
      type: "reloaded",
      result: RELOAD_REJECTED,
    });

    // Act
    const state = settingsReducer(rejected, {
      type: "reloaded",
      result: { accepted: true, active: OLDER, validation: VALID },
    });

    // Assert
    expect(state.reloadMessage).toBe(RELOAD_ACCEPTED_MESSAGE);
    expect(state.status?.active).toEqual(OLDER);
  });

  it("leaves a missing status missing on reload", () => {
    // Arrange / Act
    const state = settingsReducer(INITIAL_SETTINGS_STATE, {
      type: "reloaded",
      result: RELOAD_REJECTED,
    });

    // Assert
    expect(state.status).toBeNull();
  });

  it("replaces the version list on versionsLoaded", () => {
    // Arrange / Act
    const state = settingsReducer(loadedState(), {
      type: "versionsLoaded",
      versions: [ACTIVE, OLDER],
    });

    // Assert
    expect(state.versions).toEqual([ACTIVE, OLDER]);
  });

  it("stores the saved profile and the saved message on profileSaved", () => {
    // Arrange
    const saved = { ...PROFILE, celebration_dates: [] };

    // Act
    const state = settingsReducer(loadedState(), {
      type: "profileSaved",
      profile: saved,
    });

    // Assert
    expect(state.profile).toBe(saved);
    expect(state.profileValidation).toEqual(VALID);
    expect(state.message).toBe(PROFILE_SAVED_MESSAGE);
  });

  it("moves to the error phase when a mount call fails", () => {
    // Arrange / Act
    const state = settingsReducer(INITIAL_SETTINGS_STATE, {
      type: "failed",
      error: { code: -32003, message: "io_error" },
    });

    // Assert
    expect(state.phase).toBe("error");
    expect(state.message).toBe(IO_ERROR_MESSAGE);
  });

  it("stays loaded when a later call fails", () => {
    // Arrange / Act
    const state = settingsReducer(loadedState(), {
      type: "failed",
      error: { code: -32007, message: "busy" },
    });

    // Assert
    expect(state.phase).toBe("loaded");
    expect(state.busy).toBe(false);
    expect(state.message).toBe(BUSY_MESSAGE);
  });
});
