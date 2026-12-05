/**
 * The retailer sync state machine (spec `## Sync State Machine`). The reducer is a pure
 * function of a state and an event; it reads no timer, clock, or Electron value. The
 * controller in `desktop/main` executes the returned effects through its ports.
 */

/** Who started a sync: the user's `Sync now` action or the start-up routine. */
export type SyncOrigin = "startup" | "user";

/** The step a running sync is in. */
export type SyncPhase =
  "navigating" | "capturing" | "submitting" | "waiting_for_sidecar";

/** How the last sync of a retailer ended, as shown in `idle`. */
export type SyncLastOutcome = "none" | "succeeded" | "cancelled";

/** Why a sync ended in `error`. */
export type SyncErrorReason =
  | "no_expected_payload"
  | "unknown_shape"
  | "debugger_detached"
  | "navigation_blocked"
  | "load_failed"
  | "sidecar_unavailable"
  | "window_closed"
  | "capture_limit_exceeded";

/** Why a submission failed; -32004 is `unknown_shape`, any other failure is unavailable. */
export type SubmitFailureReason = "unknown_shape" | "sidecar_unavailable";

/** The result of `classifyPage` for one main-frame navigation. */
export type PageKind = "order_history" | "login" | "challenge" | "unknown";

/** No sync is running. */
export interface IdleState {
  readonly state: "idle";
  readonly lastOutcome: SyncLastOutcome;
  readonly lastSyncedAt: string | null;
  readonly ordersImported: number | null;
}

/** A sync is navigating, capturing, or submitting. */
export interface SyncingState {
  readonly state: "syncing";
  readonly origin: SyncOrigin;
  readonly phase: SyncPhase;
  readonly captureCount: number;
}

/** The retailer shows a login page; the sync is paused. */
export interface LoginRequiredState {
  readonly state: "login_required";
  readonly origin: SyncOrigin;
  readonly windowVisible: boolean;
  readonly fillOffered: boolean;
  readonly fillAttempted: boolean;
}

/** The retailer shows a challenge or an unknown page; the sync is paused. */
export interface ChallengeShownState {
  readonly state: "challenge_shown";
  readonly origin: SyncOrigin;
  readonly windowVisible: boolean;
}

/** The last sync failed. */
export interface ErrorState {
  readonly state: "error";
  readonly reason: SyncErrorReason;
}

/** The sync state of one retailer. */
export type SyncState =
  | IdleState
  | SyncingState
  | LoginRequiredState
  | ChallengeShownState
  | ErrorState;

/** A paused state: the user must act in the retailer window. */
export type PausedState = LoginRequiredState | ChallengeShownState;

/** The counts of a successful submission that the reducer reads. */
export interface SubmitResultCounts {
  readonly orders_created: number;
  readonly orders_updated: number;
}

/** An input to the reducer. */
export type SyncEvent =
  | { readonly type: "sync_requested"; readonly origin: SyncOrigin }
  | {
      readonly type: "page_classified";
      readonly kind: PageKind;
      /** Whether a stored login is available for the fill; absent means false. */
      readonly fillOffered?: boolean;
    }
  | { readonly type: "capture_accepted" }
  | { readonly type: "capture_limit_exceeded" }
  | { readonly type: "page_settled"; readonly hasNext: boolean }
  | { readonly type: "settle_timeout" }
  | { readonly type: "submit_started" }
  | { readonly type: "submit_busy" }
  | {
      readonly type: "submit_succeeded";
      readonly result: SubmitResultCounts;
      readonly at: string;
    }
  | { readonly type: "submit_failed"; readonly reason: SubmitFailureReason }
  | { readonly type: "debugger_detached" }
  | { readonly type: "load_failed" }
  | { readonly type: "navigation_blocked" }
  | { readonly type: "window_closed" }
  | { readonly type: "cancel_requested" }
  | { readonly type: "show_window_requested" };

/** The name of a reducer event. */
export type SyncEventType = SyncEvent["type"];

/** An action the controller performs for a transition. */
export type SyncEffect =
  | { readonly type: "load_url"; readonly target: "start" | "next" }
  | { readonly type: "show_window" }
  | { readonly type: "hide_window" }
  | { readonly type: "fill_login" }
  | { readonly type: "submit" }
  | { readonly type: "publish_status" };

/** The reducer output. */
export interface SyncTransition {
  readonly state: SyncState;
  readonly effects: readonly SyncEffect[];
}

/** The state of every retailer after a restart. */
export const initialSyncState: SyncState = {
  state: "idle",
  lastOutcome: "none",
  lastSyncedAt: null,
  ordersImported: null,
};

const SHOW_WINDOW: SyncEffect = { type: "show_window" };
const HIDE_WINDOW: SyncEffect = { type: "hide_window" };
const FILL_LOGIN: SyncEffect = { type: "fill_login" };
const PUBLISH_STATUS: SyncEffect = { type: "publish_status" };

/**
 * Return true when `state` is a paused state.
 *
 * @param state The state to test.
 * @returns Whether the state is `login_required` or `challenge_shown`.
 */
export function isPausedState(state: SyncState): state is PausedState {
  return state.state === "login_required" || state.state === "challenge_shown";
}

/** Return true when two states hold the same name and field values. */
function sameState(left: SyncState, right: SyncState): boolean {
  const leftEntries = Object.entries(left);
  const rightRecord = new Map(Object.entries(right));
  return (
    leftEntries.length === rightRecord.size &&
    leftEntries.every(
      ([key, value]) => rightRecord.has(key) && rightRecord.get(key) === value,
    )
  );
}

/**
 * Build a transition; `publish_status` is appended only when the state changed, and an
 * unchanged state keeps its object identity.
 */
function transition(
  previous: SyncState,
  next: SyncState,
  effects: readonly SyncEffect[] = [],
): SyncTransition {
  if (sameState(previous, next)) {
    return { state: previous, effects };
  }
  return { state: next, effects: [...effects, PUBLISH_STATUS] };
}

/** The unlisted-pair result: the same state object and no effect. */
function unchanged(state: SyncState): SyncTransition {
  return { state, effects: [] };
}

/** Build `idle(cancelled)`. */
function cancelledIdle(): IdleState {
  return {
    state: "idle",
    lastOutcome: "cancelled",
    lastSyncedAt: null,
    ordersImported: null,
  };
}

/** Build `login_required`, attempting the fill only when visible and offered. */
function loginRequired(
  origin: SyncOrigin,
  windowVisible: boolean,
  fillOffered: boolean,
): LoginRequiredState {
  return {
    state: "login_required",
    origin,
    windowVisible,
    fillOffered,
    fillAttempted: windowVisible && fillOffered,
  };
}

/** Handle the page settling or the settle timer firing at the end of a page. */
function settleLastPage(state: SyncingState): SyncTransition {
  if (state.captureCount >= 1) {
    return transition(state, { ...state, phase: "submitting" }, [
      { type: "submit" },
    ]);
  }
  return transition(state, { state: "error", reason: "no_expected_payload" });
}

/** Handle a page classification while syncing. */
function classifyWhileSyncing(
  state: SyncingState,
  kind: PageKind,
  fillOffered: boolean,
): SyncTransition {
  const userOrigin = state.origin === "user";
  // Only a user-started sync shows the retailer window when the user must act (D2).
  const showEffects = userOrigin ? [SHOW_WINDOW] : [];
  if (kind === "order_history") {
    return transition(state, { ...state, phase: "capturing" });
  }
  if (kind === "login") {
    const next = loginRequired(state.origin, userOrigin, fillOffered);
    const fillEffects = next.fillAttempted ? [FILL_LOGIN] : [];
    return transition(state, next, [...showEffects, ...fillEffects]);
  }
  return transition(
    state,
    {
      state: "challenge_shown",
      origin: state.origin,
      windowVisible: userOrigin,
    },
    showEffects,
  );
}

/** Reduce an event in `syncing`. */
function reduceSyncing(state: SyncingState, event: SyncEvent): SyncTransition {
  switch (event.type) {
    case "page_classified":
      return classifyWhileSyncing(
        state,
        event.kind,
        event.fillOffered === true,
      );
    case "capture_accepted":
      return transition(state, {
        ...state,
        captureCount: state.captureCount + 1,
      });
    case "capture_limit_exceeded":
      return transition(state, {
        state: "error",
        reason: "capture_limit_exceeded",
      });
    case "page_settled":
      return event.hasNext
        ? transition(state, { ...state, phase: "navigating" }, [
            { type: "load_url", target: "next" },
          ])
        : settleLastPage(state);
    case "settle_timeout":
      return settleLastPage(state);
    case "submit_busy":
      return transition(state, { ...state, phase: "waiting_for_sidecar" });
    case "submit_started":
      return transition(state, { ...state, phase: "submitting" });
    case "submit_succeeded":
      return transition(state, {
        state: "idle",
        lastOutcome: "succeeded",
        lastSyncedAt: event.at,
        ordersImported:
          event.result.orders_created + event.result.orders_updated,
      });
    case "submit_failed":
      return transition(state, { state: "error", reason: event.reason });
    case "navigation_blocked":
      return transition(state, {
        state: "error",
        reason: "navigation_blocked",
      });
    case "window_closed":
      return transition(state, { state: "error", reason: "window_closed" });
    default:
      return reduceActiveCommon(state, event);
  }
}

/** Reduce the events shared by `syncing` and the paused states. */
function reduceActiveCommon(
  state: SyncingState | PausedState,
  event: SyncEvent,
): SyncTransition {
  switch (event.type) {
    case "debugger_detached":
      return transition(
        state,
        { state: "error", reason: "debugger_detached" },
        [HIDE_WINDOW],
      );
    case "load_failed":
      return transition(state, { state: "error", reason: "load_failed" }, [
        HIDE_WINDOW,
      ]);
    case "cancel_requested":
      return transition(state, cancelledIdle(), [HIDE_WINDOW]);
    default:
      return unchanged(state);
  }
}

/** Handle a page classification in a paused state. */
function classifyWhilePaused(
  state: PausedState,
  kind: PageKind,
  fillOffered: boolean,
): SyncTransition {
  if (kind === "order_history") {
    // The only resume path: the page reached order history through the user's action.
    return transition(
      state,
      {
        state: "syncing",
        origin: state.origin,
        phase: "capturing",
        captureCount: 0,
      },
      [HIDE_WINDOW],
    );
  }
  if (state.state === "login_required" && kind !== "login") {
    return transition(state, {
      state: "challenge_shown",
      origin: state.origin,
      windowVisible: state.windowVisible,
    });
  }
  if (state.state === "challenge_shown" && kind === "login") {
    const next = loginRequired(state.origin, state.windowVisible, fillOffered);
    return transition(state, next, next.fillAttempted ? [FILL_LOGIN] : []);
  }
  return unchanged(state);
}

/** Show a hidden paused window; in `login_required` with an offered fill, attempt it. */
function showPausedWindow(state: PausedState): SyncTransition {
  if (state.windowVisible) {
    return unchanged(state);
  }
  if (state.state === "challenge_shown") {
    return transition(state, { ...state, windowVisible: true }, [SHOW_WINDOW]);
  }
  const next: LoginRequiredState = {
    ...state,
    windowVisible: true,
    fillAttempted: state.fillOffered,
  };
  return transition(
    state,
    next,
    next.fillAttempted ? [SHOW_WINDOW, FILL_LOGIN] : [SHOW_WINDOW],
  );
}

/** Reduce an event in a paused state. */
function reducePaused(state: PausedState, event: SyncEvent): SyncTransition {
  switch (event.type) {
    case "page_classified":
      return classifyWhilePaused(state, event.kind, event.fillOffered === true);
    case "show_window_requested":
      return showPausedWindow(state);
    case "window_closed":
      return transition(state, cancelledIdle());
    default:
      return reduceActiveCommon(state, event);
  }
}

/**
 * Apply one event to one retailer's sync state (spec `### Transitions`).
 *
 * A pair of state and event that the transition table does not list returns the same
 * state object and no effect. Every transition that changes the state emits
 * `publish_status` as its last effect.
 *
 * @param state The current state.
 * @param event The event to apply.
 * @returns The next state and the effects the controller performs.
 */
export function reduceSync(state: SyncState, event: SyncEvent): SyncTransition {
  switch (state.state) {
    case "idle":
    case "error":
      return event.type === "sync_requested"
        ? transition(
            state,
            {
              state: "syncing",
              origin: event.origin,
              phase: "navigating",
              captureCount: 0,
            },
            [{ type: "load_url", target: "start" }],
          )
        : unchanged(state);
    case "syncing":
      return reduceSyncing(state, event);
    case "login_required":
    case "challenge_shown":
      return reducePaused(state, event);
  }
}
