import { useState, type JSX } from "react";

import type { SyncRetailer } from "../../../shared/protocol/v1-methods";
import type { RetailerSyncApi } from "./useRetailerSync";

/** Properties of StoredLoginForm. */
export interface StoredLoginFormProps {
  readonly api: Pick<RetailerSyncApi, "invoke">;
  readonly retailer: SyncRetailer;
  /** The display label of the retailer, for the accessible names of the fields. */
  readonly label: string;
  /** The `store_password` setting of the retailer from `orders.sync.status`. */
  readonly storePassword: boolean;
  /** Called after a store or clear call resolved, so the panel re-reads the setting. */
  readonly onChanged: () => void;
}

/**
 * The stored-login form of one retailer (spec decision D3): a user name and a password
 * field, `Store login` (`orders.sync.set_login`) and `Clear login`
 * (`orders.sync.clear_login`), and the current option state. The password input is emptied
 * when the call resolves, and the stored password is never read back.
 *
 * @param props The form properties.
 * @returns The form.
 */
export function StoredLoginForm({
  api,
  retailer,
  label,
  storePassword,
  onChanged,
}: StoredLoginFormProps): JSX.Element {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  // Run one call; the password input is emptied whatever the outcome.
  const run = (
    method: "orders.sync.set_login" | "orders.sync.clear_login",
    params: unknown,
  ): void => {
    setBusy(true);
    void api
      .invoke(method, params)
      .catch(() => ({ ok: false }) as const)
      .then((outcome) => {
        setPassword("");
        setBusy(false);
        setFailed(!outcome.ok);
        onChanged();
        return undefined;
      });
  };

  const canStore = !busy && username !== "" && password !== "";

  return (
    // The form has two text fields and no submit button, so the browser never submits it.
    <form aria-label={`${label} stored login`}>
      <p>{`Stored login: ${storePassword ? "on" : "off"}`}</p>
      <label>
        {`${label} user name`}
        <input
          type="text"
          autoComplete="off"
          value={username}
          onChange={(event) => {
            setUsername(event.target.value);
          }}
        />
      </label>
      <label>
        {`${label} password`}
        <input
          type="password"
          autoComplete="off"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
        />
      </label>
      <button
        type="button"
        disabled={!canStore}
        onClick={() => {
          run("orders.sync.set_login", { retailer, username, password });
        }}
      >
        Store login
      </button>
      <button
        type="button"
        disabled={busy}
        onClick={() => {
          setUsername("");
          run("orders.sync.clear_login", { retailer });
        }}
      >
        Clear login
      </button>
      {failed ? (
        <p role="alert">The stored login could not be changed.</p>
      ) : null}
    </form>
  );
}
