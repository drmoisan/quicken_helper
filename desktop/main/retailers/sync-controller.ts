/**
 * The sync controller of one retailer (spec `### Controller rules`). It owns the retailer's
 * state value, applies `reduceSync`, and executes the effects through ports: navigation
 * of the hidden window, the debugger capture, the stored-login fill, and the submission.
 * It raises `page_settled` when the main frame stopped loading and every accepted body was
 * read, and runs a settle timer only while a page of a sync is loading. In a paused state
 * it performs no navigation, input, or retry. Its logs hold the retailer and state names.
 */
import type { Clock } from "../../shared/clock";
import type { JsonRpcNotification } from "../../shared/protocol/json-rpc";
import type { RetailerSyncStatus } from "../../shared/retailer-sync/sync-command";
import {
  initialSyncState,
  isPausedState,
  reduceSync,
  type SyncEffect,
  type SyncEvent,
  type SyncState,
} from "../../shared/retailer-sync/sync-state";
import type { RequestSender } from "../json-rpc-client";
import type { Logger, RetailerWindowLike, TimerHandle, Timers } from "../ports";
import { CaptureBuffer, type CaptureEnvelope } from "./capture-filter";
import {
  createDebuggerCapture,
  type CaptureSink,
  type DebuggerCapture,
} from "./debugger-capture";
import { runLoginFill } from "./login-fill";
import { classifyPage } from "./page-classifier";
import { fillTemplate, type RetailerProfile } from "./retailer-profile";
import { submitCaptures } from "./submit-queue";

/** Milliseconds a page of a sync may take to settle before `settle_timeout`. */
export const SETTLE_TIMEOUT_MS = 30_000;

/** Collaborators of one retailer's controller. */
export interface SyncControllerDeps {
  readonly profile: RetailerProfile;
  readonly window: RetailerWindowLike;
  readonly sender: RequestSender;
  readonly onNotification: (
    listener: (notification: JsonRpcNotification) => void,
  ) => () => void;
  readonly timers: Timers;
  readonly clock: Clock;
  readonly logger: Logger;
  /** Sends a changed status to the renderer. */
  readonly publish: (status: RetailerSyncStatus) => void;
  /** Whether a stored login is available for the fill. */
  readonly isFillOffered: () => boolean;
}

/** The controller of one retailer. */
export interface SyncController {
  /** Apply one event and execute its effects. */
  dispatch(event: SyncEvent): void;
  /** The current status object. */
  readonly status: RetailerSyncStatus;
  /** Report that the main frame of the retailer window stopped loading. */
  pageStoppedLoading(): void;
}

/** The phases in which a page of a sync is loading or capturing. */
function isLoadingPage(state: SyncState): boolean {
  return (
    state.state === "syncing" &&
    (state.phase === "navigating" || state.phase === "capturing")
  );
}

/**
 * Create the controller of one retailer.
 *
 * @param deps The profile, window, sidecar access, timers, clock, logger, and publisher.
 * @returns The controller.
 */
export function createSyncController(deps: SyncControllerDeps): SyncController {
  const { profile, window: retailerWindow, logger } = deps;
  const retailer = profile.retailer;
  let state: SyncState = initialSyncState;
  const buffer = new CaptureBuffer();
  // Detail pages still to load, and the identifiers already queued, for this sync only.
  let pendingUrls: string[] = [];
  const queuedIdentifiers = new Set<string>();
  let pageStopped = false;
  let documentStatus: number | null = null;
  let ruleStatuses: number[] = [];
  let settleTimer: TimerHandle | null = null;

  const statusOf = (current: SyncState): RetailerSyncStatus => ({
    ...current,
    retailer,
  });

  /** Queue the detail pages named by an identifier capture (D13). */
  const queueDetailPages = (capture: CaptureEnvelope): void => {
    const template = profile.detailUrlTemplate;
    if (template === null || capture.rule !== profile.identifierRule) {
      return;
    }
    // Each new identifier fills the template once; a rejected value is dropped and is
    // never logged or loaded.
    for (const identifier of profile.readOrderIdentifiers(capture.body)) {
      const url = fillTemplate(template, identifier);
      if (url === null) {
        logger.warn("Rejected an order identifier.", { retailer });
      } else if (!queuedIdentifiers.has(identifier)) {
        queuedIdentifiers.add(identifier);
        pendingUrls.push(url);
      }
    }
  };

  // A capture that arrives in a paused state (the order-history page the user's login
  // leads to) is held in the buffer and counted after the resume; a limit hit while
  // paused is reported after the resume, because the reducer ignores it in a paused state.
  let limitExceededWhilePaused = false;

  const sink: CaptureSink = {
    // The capture reports nothing in idle or error: `dispatch` stops it on entering
    // either state, and `startSync` clears the buffer before it starts again.
    onCapture: (capture) => {
      if (!buffer.fits(capture)) {
        if (isPausedState(state)) {
          limitExceededWhilePaused = true;
        } else {
          dispatch({ type: "capture_limit_exceeded" });
        }
        return;
      }
      buffer.add(capture);
      queueDetailPages(capture);
      if (state.state === "syncing") {
        dispatch({ type: "capture_accepted" });
      }
    },
    onDocumentStatus: (status) => {
      documentStatus = status;
    },
    onRuleStatus: (_ruleId, status) => {
      ruleStatuses.push(status);
    },
    onBodyFinished: () => {
      trySettle();
    },
    onDetach: () => {
      dispatch({ type: "debugger_detached" });
    },
  };
  const capture: DebuggerCapture = createDebuggerCapture(
    retailerWindow.webContents.debugger,
    profile,
    sink,
    logger,
  );

  /**
   * After a resume, count every buffered capture again (the reducer restarts the count
   * at 0) and report a limit that was reached while paused.
   */
  function resumeCounts(): void {
    if (limitExceededWhilePaused) {
      limitExceededWhilePaused = false;
      dispatch({ type: "capture_limit_exceeded" });
      return;
    }
    // One event per buffered capture keeps the reducer count equal to the buffer size.
    for (let index = 0; index < buffer.size; index += 1) {
      dispatch({ type: "capture_accepted" });
    }
  }

  /** Raise `page_settled` once the page stopped loading and every body was read. */
  function trySettle(): void {
    if (!isLoadingPage(state) || !pageStopped || capture.pendingBodyCount > 0) {
      return;
    }
    pageStopped = false;
    dispatch({ type: "page_settled", hasNext: pendingUrls.length > 0 });
  }

  /** Keep the settle timer running exactly while a page of a sync is loading. */
  function syncSettleTimer(restart: boolean): void {
    if (settleTimer !== null && (restart || !isLoadingPage(state))) {
      settleTimer.cancel();
      settleTimer = null;
    }
    if (settleTimer === null && isLoadingPage(state)) {
      // Every dispatch that leaves a loading phase cancels this timer, so it fires only
      // while a page is still loading.
      settleTimer = deps.timers.schedule(() => {
        settleTimer = null;
        dispatch({ type: "settle_timeout" });
      }, SETTLE_TIMEOUT_MS);
    }
  }

  /** Load one URL of the sync and report a failed load. */
  function load(url: string): void {
    pageStopped = false;
    documentStatus = null;
    ruleStatuses = [];
    syncSettleTimer(true);
    retailerWindow.webContents.loadURL(url).catch(() => {
      dispatch({ type: "load_failed" });
    });
  }

  /** Reset the per-sync data, attach the debugger, and load the start URL. */
  async function startSync(): Promise<void> {
    buffer.clear();
    limitExceededWhilePaused = false;
    pendingUrls = [];
    queuedIdentifiers.clear();
    const attached = await capture.start();
    if (!attached) {
      dispatch({ type: "debugger_detached" });
      return;
    }
    if (state.state === "syncing") {
      load(profile.startUrl);
    }
  }

  /** Send the buffered captures. */
  function submit(): void {
    void submitCaptures({
      sender: deps.sender,
      onNotification: deps.onNotification,
      timers: deps.timers,
      logger,
      dispatch,
      params: {
        retailer,
        captured_at: deps.clock.now().toISOString(),
        captures: buffer.captures,
      },
    });
  }

  /** Execute one effect through its port. */
  function execute(effect: SyncEffect): void {
    // Routing table: navigation effects load a URL, window effects show or hide the
    // retailer window, `fill_login` runs the stored-login fill, `submit` sends the
    // captures, and `publish_status` sends the status to the renderer.
    switch (effect.type) {
      case "load_url":
        if (effect.target === "start") {
          void startSync();
        } else {
          // `page_settled` reported `hasNext` only when a detail page is queued, so
          // this takes exactly one URL off the queue and loads it.
          pendingUrls.splice(0, 1).forEach(load);
        }
        return;
      case "show_window":
        retailerWindow.show();
        return;
      case "hide_window":
        retailerWindow.hide();
        return;
      case "fill_login":
        void runLoginFill({
          retailer,
          profile,
          window: retailerWindow,
          sender: deps.sender,
          getState: () => state,
          logger,
        });
        return;
      case "submit":
        submit();
        return;
      case "publish_status":
        deps.publish(statusOf(state));
        return;
    }
  }

  function dispatch(event: SyncEvent): void {
    const previous = state;
    const result = reduceSync(state, event);
    state = result.state;
    if (state.state !== previous.state) {
      logger.info("Retailer sync state changed.", {
        retailer,
        from: previous.state,
        to: state.state,
      });
    }
    // A sync that ended detaches the debugger, so nothing is read outside a sync.
    if (
      (state.state === "idle" || state.state === "error") &&
      previous.state !== state.state
    ) {
      capture.stop();
    }
    syncSettleTimer(false);
    for (const effect of result.effects) {
      execute(effect);
    }
  }

  return {
    dispatch,
    get status() {
      return statusOf(state);
    },
    pageStoppedLoading: () => {
      if (state.state === "idle" || state.state === "error") {
        return;
      }
      pageStopped = true;
      const wasPaused = isPausedState(state);
      const kind = classifyPage(
        {
          url: retailerWindow.webContents.getURL(),
          documentStatus,
          captureStatuses: ruleStatuses,
        },
        profile,
      );
      // The statuses belong to the page just classified; the next page starts empty.
      documentStatus = null;
      ruleStatuses = [];
      dispatch({
        type: "page_classified",
        kind,
        fillOffered: deps.isFillOffered(),
      });
      if (wasPaused && state.state === "syncing") {
        resumeCounts();
      }
      trySettle();
    },
  };
}
