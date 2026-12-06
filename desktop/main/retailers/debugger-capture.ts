/**
 * Passive capture over the DevTools protocol (spec D1): the adapter enables the network
 * domain of a retailer window's debugger, reads a response body only after an allowlisted
 * response finished loading, and reports statuses and a detach to its sink. It composes
 * no request of its own; `Network.getResponseBody` reads a body the page already loaded.
 */
import { isJsonObject } from "../../shared/protocol/json-rpc";
import type { DebuggerLike, Logger } from "../ports";
import {
  buildCapture,
  findRuleForUrl,
  matchCaptureRule,
  type CaptureEnvelope,
} from "./capture-filter";
import type { CaptureRule, RetailerProfile } from "./retailer-profile";

/** Receives the results of the capture. */
export interface CaptureSink {
  /** An allowlisted body was read. */
  onCapture(capture: CaptureEnvelope): void;
  /** The HTTP status of a main-frame document response. */
  onDocumentStatus(status: number): void;
  /** The status of a response whose host and path match a capture rule. */
  onRuleStatus(ruleId: string, status: number): void;
  /** A body read ended, with or without a capture. */
  onBodyFinished(): void;
  /** The debugger detached while the capture was active. */
  onDetach(): void;
}

/** A running capture of one retailer window. */
export interface DebuggerCapture {
  /** Attach and enable the network domain; resolves false when attaching failed. */
  start(): Promise<boolean>;
  /** Stop reporting and detach. */
  stop(): void;
  /** The accepted responses whose body has not been read yet. */
  readonly pendingBodyCount: number;
}

/** The DevTools protocol version requested at attach. */
const PROTOCOL_VERSION = "1.3";

/** Read one key of an unknown protocol object. */
function field(value: unknown, key: string): unknown {
  return isJsonObject(value)
    ? new Map(Object.entries(value)).get(key)
    : undefined;
}

/** Read the response fields of a `Network.responseReceived` message. */
function readResponse(params: unknown): {
  requestId: string;
  type: unknown;
  url: string;
  status: number;
  mimeType: string;
} | null {
  const requestId = field(params, "requestId");
  const response = field(params, "response");
  const url = field(response, "url");
  const status = field(response, "status");
  const mimeType = field(response, "mimeType");
  if (
    typeof requestId !== "string" ||
    typeof url !== "string" ||
    typeof status !== "number" ||
    typeof mimeType !== "string"
  ) {
    return null;
  }
  return { requestId, type: field(params, "type"), url, status, mimeType };
}

/** Decode the body text of a `Network.getResponseBody` result, or return null. */
function readBody(result: unknown): string | null {
  const body = field(result, "body");
  if (typeof body !== "string") {
    return null;
  }
  return field(result, "base64Encoded") === true
    ? Buffer.from(body, "base64").toString("utf8")
    : body;
}

/**
 * Create the capture of one retailer window. Listeners are registered once; reports are
 * delivered only between `start` and `stop`.
 *
 * @param debuggerPort The window's `webContents.debugger`.
 * @param profile The retailer profile holding the capture rules.
 * @param sink Receives captures, statuses, and the detach.
 * @param logger Receives rule identifiers and counts only; never a URL or a body.
 * @returns The capture.
 */
export function createDebuggerCapture(
  debuggerPort: DebuggerLike,
  profile: RetailerProfile,
  sink: CaptureSink,
  logger?: Logger,
): DebuggerCapture {
  let active = false;
  // Accepted responses waiting for their body, keyed by request identifier.
  const accepted = new Map<string, CaptureRule>();
  let reading = 0;

  const readAcceptedBody = async (
    requestId: string,
    rule: CaptureRule,
  ): Promise<void> => {
    reading += 1;
    try {
      const result = await debuggerPort.sendCommand("Network.getResponseBody", {
        requestId,
      });
      const body = readBody(result);
      if (active && body !== null) {
        sink.onCapture(buildCapture(rule, body));
      }
    } catch {
      // The page discarded the body before it was read; the rule identifier is logged
      // and the capture is skipped, never retried.
      logger?.warn("Retailer capture body unavailable.", { rule: rule.id });
    } finally {
      reading -= 1;
      if (active) {
        sink.onBodyFinished();
      }
    }
  };

  const onResponseReceived = (params: unknown): void => {
    const response = readResponse(params);
    if (response === null) {
      return;
    }
    if (response.type === "Document") {
      sink.onDocumentStatus(response.status);
    }
    const urlRule = findRuleForUrl(response.url, profile);
    if (urlRule !== null) {
      sink.onRuleStatus(urlRule.id, response.status);
    }
    const rule = matchCaptureRule(response, profile);
    if (rule !== null) {
      accepted.set(response.requestId, rule);
    }
  };

  debuggerPort.on("message", (_event, method, params) => {
    if (!active) {
      return;
    }
    const requestId = field(params, "requestId");
    // Routing: a response opens a candidate, its loading end reads the body, and a
    // loading failure drops the candidate without a read.
    if (method === "Network.responseReceived") {
      onResponseReceived(params);
    } else if (typeof requestId === "string" && accepted.has(requestId)) {
      const rule = accepted.get(requestId);
      accepted.delete(requestId);
      if (method === "Network.loadingFinished" && rule !== undefined) {
        void readAcceptedBody(requestId, rule);
      }
    }
  });

  debuggerPort.on("detach", () => {
    if (active) {
      active = false;
      accepted.clear();
      sink.onDetach();
    }
  });

  return {
    start: async () => {
      try {
        if (!debuggerPort.isAttached()) {
          debuggerPort.attach(PROTOCOL_VERSION);
        }
        active = true;
        await debuggerPort.sendCommand("Network.enable");
        return true;
      } catch {
        // Attaching fails when another debugger holds the window (risk K5).
        active = false;
        logger?.warn("Retailer debugger could not attach.");
        return false;
      }
    },
    stop: () => {
      active = false;
      accepted.clear();
      if (debuggerPort.isAttached()) {
        debuggerPort.detach();
      }
    },
    get pendingBodyCount() {
      return accepted.size + reading;
    },
  };
}
