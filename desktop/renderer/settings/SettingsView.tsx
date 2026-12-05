import { useEffect, useReducer, type JSX } from "react";

import type { ProfileSetParams } from "../../shared/protocol/v1-methods";
import { DefinitionStatusPanel } from "./DefinitionStatusPanel";
import { FamilyProfileEditor } from "./FamilyProfileEditor";
import type { SettingsApi } from "./settingsApi";
import {
  INITIAL_SETTINGS_STATE,
  settingsReducer,
  type SettingsAction,
} from "./settingsState";

/** Properties of the settings view. */
export interface SettingsViewProps {
  /** The settings port. */
  readonly api: SettingsApi;
}

/** Load the status, the versions, and the profile; dispatch the first failure. */
async function loadAll(
  api: SettingsApi,
  dispatch: (action: SettingsAction) => void,
  isCurrent: () => boolean,
): Promise<void> {
  const [status, versions, profile] = await Promise.all([
    api.definitionStatus(),
    api.listVersions(),
    api.getProfile(),
  ]);
  // A view unmounted while loading ignores the results.
  if (!isCurrent()) {
    return;
  }
  if (!status.ok) {
    dispatch({ type: "failed", error: status.error });
  } else if (!versions.ok) {
    dispatch({ type: "failed", error: versions.error });
  } else if (!profile.ok) {
    dispatch({ type: "failed", error: profile.error });
  } else {
    dispatch({
      type: "loaded",
      status: status.result,
      versions: versions.result.versions,
      profile: profile.result,
    });
  }
}

/** Reload the definition, then refresh the version list; errors are not retried. */
async function reload(
  api: SettingsApi,
  dispatch: (action: SettingsAction) => void,
): Promise<void> {
  dispatch({ type: "started" });
  const outcome = await api.reloadDefinition();
  if (!outcome.ok) {
    dispatch({ type: "failed", error: outcome.error });
    return;
  }
  dispatch({ type: "reloaded", result: outcome.result });
  const versions = await api.listVersions();
  dispatch(
    versions.ok
      ? { type: "versionsLoaded", versions: versions.result.versions }
      : { type: "failed", error: versions.error },
  );
}

/** Save the profile; errors are shown and not retried. */
async function save(
  api: SettingsApi,
  dispatch: (action: SettingsAction) => void,
  params: ProfileSetParams,
): Promise<void> {
  dispatch({ type: "started" });
  const outcome = await api.setProfile(params);
  dispatch(
    outcome.ok
      ? { type: "profileSaved", profile: outcome.result.profile }
      : { type: "failed", error: outcome.error },
  );
}

/**
 * The settings view: the category definition panel and the family profile editor. It
 * loads its data once on mount and registers no sidecar status listener.
 *
 * @param props The component properties.
 * @returns The view.
 */
export function SettingsView({ api }: SettingsViewProps): JSX.Element {
  const [state, dispatch] = useReducer(settingsReducer, INITIAL_SETTINGS_STATE);
  useEffect(() => {
    let current = true;
    void loadAll(api, dispatch, () => current);
    return () => {
      current = false;
    };
  }, [api]);
  return (
    <section aria-labelledby="settings-heading">
      <h2 id="settings-heading">Settings</h2>
      {state.phase === "loading" ? <p>Loading settings.</p> : null}
      {state.message === null ? null : <p>{state.message}</p>}
      {state.status === null ? null : (
        <DefinitionStatusPanel
          status={state.status}
          versions={state.versions}
          reloadMessage={state.reloadMessage}
          busy={state.busy}
          onReload={() => {
            void reload(api, dispatch);
          }}
        />
      )}
      {state.profile === null ? null : (
        <FamilyProfileEditor
          profile={state.profile}
          busy={state.busy}
          onSave={(params) => {
            void save(api, dispatch, params);
          }}
        />
      )}
    </section>
  );
}
