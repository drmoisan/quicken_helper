import {
  initialSyncState,
  isPausedState,
  reduceSync,
  type SyncEffect,
  type SyncEvent,
  type SyncState,
} from "../../../../desktop/shared/retailer-sync/sync-state";

// Representative states: one per state name and per field value the table branches on.
const IDLE: SyncState = initialSyncState;
const SYNCING_USER: SyncState = {
  state: "syncing",
  origin: "user",
  phase: "navigating",
  captureCount: 0,
};
const SYNCING_STARTUP: SyncState = { ...SYNCING_USER, origin: "startup" };
const SYNCING_WITH_CAPTURE: SyncState = {
  ...SYNCING_USER,
  phase: "capturing",
  captureCount: 2,
};
const LOGIN_HIDDEN_OFFERED: SyncState = {
  state: "login_required",
  origin: "startup",
  windowVisible: false,
  fillOffered: true,
  fillAttempted: false,
};
const LOGIN_VISIBLE: SyncState = {
  state: "login_required",
  origin: "user",
  windowVisible: true,
  fillOffered: true,
  fillAttempted: true,
};
const CHALLENGE_HIDDEN: SyncState = {
  state: "challenge_shown",
  origin: "startup",
  windowVisible: false,
};
const CHALLENGE_VISIBLE: SyncState = {
  state: "challenge_shown",
  origin: "user",
  windowVisible: true,
};
const ERROR_STATE: SyncState = { state: "error", reason: "load_failed" };

const STATE_SAMPLES: readonly (readonly [string, SyncState])[] = [
  ["idle", IDLE],
  ["syncing user", SYNCING_USER],
  ["syncing startup", SYNCING_STARTUP],
  ["syncing with captures", SYNCING_WITH_CAPTURE],
  ["login hidden", LOGIN_HIDDEN_OFFERED],
  ["login visible", LOGIN_VISIBLE],
  ["challenge hidden", CHALLENGE_HIDDEN],
  ["challenge visible", CHALLENGE_VISIBLE],
  ["error", ERROR_STATE],
];

// One sample per event and per page kind; the key names the event in the table.
const EVENT_SAMPLES: readonly (readonly [string, SyncEvent])[] = [
  ["sync_requested", { type: "sync_requested", origin: "user" }],
  [
    "page_classified:order_history",
    { type: "page_classified", kind: "order_history" },
  ],
  [
    "page_classified:login",
    { type: "page_classified", kind: "login", fillOffered: true },
  ],
  ["page_classified:challenge", { type: "page_classified", kind: "challenge" }],
  ["page_classified:unknown", { type: "page_classified", kind: "unknown" }],
  ["capture_accepted", { type: "capture_accepted" }],
  ["capture_limit_exceeded", { type: "capture_limit_exceeded" }],
  ["page_settled:next", { type: "page_settled", hasNext: true }],
  ["page_settled:last", { type: "page_settled", hasNext: false }],
  ["settle_timeout", { type: "settle_timeout" }],
  ["submit_started", { type: "submit_started" }],
  ["submit_busy", { type: "submit_busy" }],
  [
    "submit_succeeded",
    {
      type: "submit_succeeded",
      result: { orders_created: 2, orders_updated: 1 },
      at: "2026-01-15T10:00:00.000Z",
    },
  ],
  ["submit_failed", { type: "submit_failed", reason: "unknown_shape" }],
  ["debugger_detached", { type: "debugger_detached" }],
  ["load_failed", { type: "load_failed" }],
  ["navigation_blocked", { type: "navigation_blocked" }],
  ["window_closed", { type: "window_closed" }],
  ["cancel_requested", { type: "cancel_requested" }],
  ["show_window_requested", { type: "show_window_requested" }],
];

const SYNCING_EVENTS = [
  "page_classified:order_history",
  "page_classified:login",
  "page_classified:challenge",
  "page_classified:unknown",
  "capture_accepted",
  "capture_limit_exceeded",
  "page_settled:next",
  "page_settled:last",
  "settle_timeout",
  "submit_started",
  "submit_busy",
  "submit_succeeded",
  "submit_failed",
  "navigation_blocked",
  "window_closed",
  "debugger_detached",
  "load_failed",
  "cancel_requested",
];

/** Return true when the transition table lists the pair of a state and an event key. */
function isListed(state: SyncState, eventKey: string): boolean {
  switch (state.state) {
    case "idle":
    case "error":
      return eventKey === "sync_requested";
    case "syncing":
      return SYNCING_EVENTS.includes(eventKey);
    case "login_required":
    case "challenge_shown": {
      const ownKind =
        state.state === "login_required"
          ? "page_classified:login"
          : "page_classified:challenge";
      const pausedEvents = [
        "page_classified:order_history",
        "page_classified:login",
        "page_classified:challenge",
        "page_classified:unknown",
        "debugger_detached",
        "load_failed",
        "cancel_requested",
        "window_closed",
      ].filter((key) => key !== ownKind);
      // challenge_shown and unknown share the challenge_shown target.
      const unknownIsOwn =
        state.state === "challenge_shown" &&
        eventKey === "page_classified:unknown";
      const showListed =
        eventKey === "show_window_requested" && !state.windowVisible;
      return (pausedEvents.includes(eventKey) && !unknownIsOwn) || showListed;
    }
  }
}

const UNLISTED_PAIRS = STATE_SAMPLES.flatMap(([stateName, state]) =>
  EVENT_SAMPLES.filter(([eventKey]) => !isListed(state, eventKey)).map(
    ([eventKey, event]) =>
      [`${stateName} + ${eventKey}`, state, event] as const,
  ),
);

const PUBLISH: SyncEffect = { type: "publish_status" };
const SHOW: SyncEffect = { type: "show_window" };
const HIDE: SyncEffect = { type: "hide_window" };
const FILL: SyncEffect = { type: "fill_login" };

/** Look up an event sample by its key. */
function eventOf(key: string): SyncEvent {
  const found = EVENT_SAMPLES.find(([eventKey]) => eventKey === key);
  if (found === undefined) {
    throw new Error(`No event sample ${key}`);
  }
  return found[1];
}

// Each listed row of the transition table with its expected state and effects.
const LISTED_ROWS: readonly (readonly [
  string,
  SyncState,
  string,
  SyncState,
  readonly SyncEffect[],
])[] = [
  [
    "idle",
    IDLE,
    "sync_requested",
    { state: "syncing", origin: "user", phase: "navigating", captureCount: 0 },
    [{ type: "load_url", target: "start" }, PUBLISH],
  ],
  [
    "error",
    ERROR_STATE,
    "sync_requested",
    { state: "syncing", origin: "user", phase: "navigating", captureCount: 0 },
    [{ type: "load_url", target: "start" }, PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "page_classified:order_history",
    { ...SYNCING_USER, phase: "capturing" },
    [PUBLISH],
  ],
  [
    "syncing user",
    SYNCING_USER,
    "page_classified:login",
    {
      state: "login_required",
      origin: "user",
      windowVisible: true,
      fillOffered: true,
      fillAttempted: true,
    },
    [SHOW, FILL, PUBLISH],
  ],
  [
    "syncing user",
    SYNCING_USER,
    "page_classified:challenge",
    { state: "challenge_shown", origin: "user", windowVisible: true },
    [SHOW, PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "capture_accepted",
    { ...SYNCING_USER, captureCount: 1 },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "capture_limit_exceeded",
    { state: "error", reason: "capture_limit_exceeded" },
    [PUBLISH],
  ],
  [
    "syncing with captures",
    SYNCING_WITH_CAPTURE,
    "page_settled:next",
    { ...SYNCING_WITH_CAPTURE, phase: "navigating" },
    [{ type: "load_url", target: "next" }, PUBLISH],
  ],
  [
    "syncing with captures",
    SYNCING_WITH_CAPTURE,
    "page_settled:last",
    { ...SYNCING_WITH_CAPTURE, phase: "submitting" },
    [{ type: "submit" }, PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "settle_timeout",
    { state: "error", reason: "no_expected_payload" },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "submit_busy",
    { ...SYNCING_USER, phase: "waiting_for_sidecar" },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "submit_started",
    { ...SYNCING_USER, phase: "submitting" },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "submit_succeeded",
    {
      state: "idle",
      lastOutcome: "succeeded",
      lastSyncedAt: "2026-01-15T10:00:00.000Z",
      ordersImported: 3,
    },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "submit_failed",
    { state: "error", reason: "unknown_shape" },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "navigation_blocked",
    { state: "error", reason: "navigation_blocked" },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "window_closed",
    { state: "error", reason: "window_closed" },
    [PUBLISH],
  ],
  [
    "syncing",
    SYNCING_USER,
    "debugger_detached",
    { state: "error", reason: "debugger_detached" },
    [HIDE, PUBLISH],
  ],
  [
    "login hidden",
    LOGIN_HIDDEN_OFFERED,
    "load_failed",
    { state: "error", reason: "load_failed" },
    [HIDE, PUBLISH],
  ],
  [
    "challenge visible",
    CHALLENGE_VISIBLE,
    "cancel_requested",
    {
      state: "idle",
      lastOutcome: "cancelled",
      lastSyncedAt: null,
      ordersImported: null,
    },
    [HIDE, PUBLISH],
  ],
  [
    "login visible",
    LOGIN_VISIBLE,
    "page_classified:order_history",
    { state: "syncing", origin: "user", phase: "capturing", captureCount: 0 },
    [HIDE, PUBLISH],
  ],
  [
    "login visible",
    LOGIN_VISIBLE,
    "page_classified:unknown",
    { state: "challenge_shown", origin: "user", windowVisible: true },
    [PUBLISH],
  ],
  [
    "challenge visible",
    CHALLENGE_VISIBLE,
    "page_classified:login",
    {
      state: "login_required",
      origin: "user",
      windowVisible: true,
      fillOffered: true,
      fillAttempted: true,
    },
    [FILL, PUBLISH],
  ],
  [
    "challenge hidden",
    CHALLENGE_HIDDEN,
    "show_window_requested",
    { ...CHALLENGE_HIDDEN, windowVisible: true },
    [SHOW, PUBLISH],
  ],
  [
    "login hidden",
    LOGIN_HIDDEN_OFFERED,
    "window_closed",
    {
      state: "idle",
      lastOutcome: "cancelled",
      lastSyncedAt: null,
      ordersImported: null,
    },
    [PUBLISH],
  ],
];

describe("reduceSync", () => {
  it.each(LISTED_ROWS)(
    "listed transition yields the table state and effects (%s + %s)",
    (_name, state, eventKey, expectedState, expectedEffects) => {
      // Arrange
      const event = eventOf(eventKey);

      // Act
      const result = reduceSync(state, event);

      // Assert
      expect(result.state).toEqual(expectedState);
      expect(result.effects).toEqual(expectedEffects);
    },
  );

  it("unlisted pair returns the unchanged state and no effect", () => {
    // Arrange: every pair of the state-by-event product that the table does not list.
    expect(UNLISTED_PAIRS.length).toBeGreaterThan(50);

    // Act and Assert
    for (const [name, state, event] of UNLISTED_PAIRS) {
      const result = reduceSync(state, event);
      expect({
        name,
        same: result.state === state,
        effects: result.effects,
      }).toEqual({ name, same: true, effects: [] });
    }
  });

  it("every state change emits publish_status", () => {
    // Arrange: the full product of sample states and events.
    const pairs = STATE_SAMPLES.flatMap(([, state]) =>
      EVENT_SAMPLES.map(([, event]) => [state, event] as const),
    );

    // Act
    const results = pairs.map(([state, event]) => ({
      state,
      result: reduceSync(state, event),
    }));

    // Assert: a changed state ends with publish_status; an unchanged one never has it.
    for (const { state, result } of results) {
      const published = result.effects.some(
        (effect) => effect.type === "publish_status",
      );
      expect(published).toBe(result.state !== state);
      if (published) {
        expect(result.effects.at(-1)).toEqual(PUBLISH);
      }
    }
  });

  it("user origin shows the window on login, challenge, and unknown", () => {
    // Arrange
    const kinds = ["login", "challenge", "unknown"] as const;

    // Act
    const results = kinds.map((kind) =>
      reduceSync(SYNCING_USER, { type: "page_classified", kind }),
    );

    // Assert
    expect(results.map((result) => result.state.state)).toEqual([
      "login_required",
      "challenge_shown",
      "challenge_shown",
    ]);
    for (const result of results) {
      expect(result.effects).toContainEqual(SHOW);
      expect(result.state).toMatchObject({ windowVisible: true });
    }
  });

  it("startup origin pauses without show_window", () => {
    // Arrange
    const kinds = ["login", "challenge", "unknown"] as const;

    // Act
    const results = kinds.map((kind) =>
      reduceSync(SYNCING_STARTUP, {
        type: "page_classified",
        kind,
        fillOffered: true,
      }),
    );

    // Assert: hidden paused states, no window and no fill.
    expect(results.map((result) => result.state.state)).toEqual([
      "login_required",
      "challenge_shown",
      "challenge_shown",
    ]);
    for (const result of results) {
      expect(result.effects).toEqual([PUBLISH]);
      expect(result.state).toMatchObject({ windowVisible: false });
    }
    expect(results[0]?.state).toMatchObject({
      fillOffered: true,
      fillAttempted: false,
    });
  });

  it("show_window_requested sets windowVisible and offers the fill once", () => {
    // Arrange
    const show: SyncEvent = { type: "show_window_requested" };

    // Act
    const first = reduceSync(LOGIN_HIDDEN_OFFERED, show);
    const second = reduceSync(first.state, show);
    const notOffered = reduceSync(
      { ...LOGIN_HIDDEN_OFFERED, fillOffered: false },
      show,
    );

    // Assert
    expect(first.state).toMatchObject({
      windowVisible: true,
      fillAttempted: true,
    });
    expect(first.effects).toEqual([SHOW, FILL, PUBLISH]);
    expect(second.state).toBe(first.state);
    expect(second.effects).toEqual([]);
    expect(notOffered.effects).toEqual([SHOW, PUBLISH]);
    expect(notOffered.state).toMatchObject({ fillAttempted: false });
  });

  it("only order_history resumes a paused state", () => {
    // Arrange
    const paused = [
      LOGIN_HIDDEN_OFFERED,
      LOGIN_VISIBLE,
      CHALLENGE_HIDDEN,
      CHALLENGE_VISIBLE,
    ];

    // Act
    const resumedBy = paused.map((state) =>
      EVENT_SAMPLES.filter(
        ([, event]) => reduceSync(state, event).state.state === "syncing",
      ).map(([key]) => key),
    );

    // Assert
    for (const keys of resumedBy) {
      expect(keys).toEqual(["page_classified:order_history"]);
    }
    expect(paused.every(isPausedState)).toBe(true);
    expect(isPausedState(SYNCING_USER)).toBe(false);
  });

  it("settle with zero captures is no_expected_payload and with captures submits", () => {
    // Arrange
    const last: SyncEvent = { type: "page_settled", hasNext: false };
    const timeout: SyncEvent = { type: "settle_timeout" };

    // Act
    const emptyLast = reduceSync(SYNCING_USER, last);
    const emptyTimeout = reduceSync(SYNCING_USER, timeout);
    const fullLast = reduceSync(SYNCING_WITH_CAPTURE, last);
    const fullTimeout = reduceSync(SYNCING_WITH_CAPTURE, timeout);

    // Assert
    expect(emptyLast.state).toEqual({
      state: "error",
      reason: "no_expected_payload",
    });
    expect(emptyTimeout.state).toEqual(emptyLast.state);
    expect(fullLast.state).toMatchObject({ phase: "submitting" });
    expect(fullLast.effects).toContainEqual({ type: "submit" });
    expect(fullTimeout.effects).toContainEqual({ type: "submit" });
  });

  it("submit_busy waits and submit_failed maps the reason", () => {
    // Arrange
    const submitting: SyncState = {
      ...SYNCING_WITH_CAPTURE,
      phase: "submitting",
    };

    // Act
    const busy = reduceSync(submitting, { type: "submit_busy" });
    const unknownShape = reduceSync(busy.state, {
      type: "submit_failed",
      reason: "unknown_shape",
    });
    const unavailable = reduceSync(busy.state, {
      type: "submit_failed",
      reason: "sidecar_unavailable",
    });

    // Assert
    expect(busy.state).toMatchObject({ phase: "waiting_for_sidecar" });
    expect(busy.effects).toEqual([PUBLISH]);
    expect(unknownShape.state).toEqual({
      state: "error",
      reason: "unknown_shape",
    });
    expect(unavailable.state).toEqual({
      state: "error",
      reason: "sidecar_unavailable",
    });
  });

  it("sync_requested restarts from error and cancel yields idle cancelled with hide_window", () => {
    // Arrange
    const request: SyncEvent = { type: "sync_requested", origin: "startup" };

    // Act
    const restarted = reduceSync(ERROR_STATE, request);
    const cancelled = reduceSync(restarted.state, { type: "cancel_requested" });

    // Assert
    expect(restarted.state).toEqual({
      state: "syncing",
      origin: "startup",
      phase: "navigating",
      captureCount: 0,
    });
    expect(cancelled.state).toMatchObject({
      state: "idle",
      lastOutcome: "cancelled",
    });
    expect(cancelled.effects).toEqual([HIDE, PUBLISH]);
  });

  it("window_closed in a paused state is idle cancelled", () => {
    // Arrange
    const paused = [LOGIN_VISIBLE, CHALLENGE_HIDDEN];

    // Act
    const results = paused.map((state) =>
      reduceSync(state, { type: "window_closed" }),
    );

    // Assert
    for (const result of results) {
      expect(result.state).toEqual({
        state: "idle",
        lastOutcome: "cancelled",
        lastSyncedAt: null,
        ordersImported: null,
      });
      expect(result.effects).toEqual([PUBLISH]);
    }
  });
});
