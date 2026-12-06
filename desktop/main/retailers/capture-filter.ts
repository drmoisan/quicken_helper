/**
 * The capture allowlist (spec D1, D12): a response body is read only when the response
 * matches a capture rule of the profile on host, path pattern, status 200, and the MIME
 * type of the rule's body kind. The buffer enforces the per-submission limits before any
 * submit is sent.
 */
import {
  mimeTypeOfKind,
  parseUrl,
  type CaptureKind,
  type CaptureRule,
  type RetailerProfile,
} from "./retailer-profile";

/** The response fields the filter reads, from `Network.responseReceived`. */
export interface ResponseInfo {
  readonly url: string;
  readonly status: number;
  readonly mimeType: string;
}

/** One accepted body as the sidecar receives it: no URL, header, or cookie value. */
export interface CaptureEnvelope {
  readonly kind: CaptureKind;
  readonly rule: string;
  readonly body: string;
}

/** The largest number of captures in one submission. */
export const MAX_CAPTURES = 200;

/** The largest capture body, in characters (4 MiB). */
export const MAX_BODY_CHARACTERS = 4 * 1024 * 1024;

/** Raised when a capture would exceed a per-submission limit (D12). */
export class CaptureLimitExceededError extends Error {
  /** The reason code the sync state machine reports. */
  readonly reason = "capture_limit_exceeded";

  constructor(detail: string) {
    super(`Capture limit exceeded: ${detail}.`);
    this.name = "CaptureLimitExceededError";
  }
}

/**
 * Return the capture rule whose host and path pattern match the response URL, whatever
 * the status and MIME type; the statuses of such responses feed page classification.
 *
 * @param url The response URL.
 * @param profile The retailer profile.
 * @returns The rule, or null when the URL matches none.
 */
export function findRuleForUrl(
  url: string,
  profile: RetailerProfile,
): CaptureRule | null {
  const parsed = parseUrl(url);
  if (parsed?.protocol !== "https:") {
    return null;
  }
  return (
    profile.captureRules.find(
      (rule) =>
        rule.host === parsed.hostname && rule.pathPattern.test(parsed.pathname),
    ) ?? null
  );
}

/**
 * Return the capture rule that accepts the response, or null.
 *
 * @param response The response URL, status, and MIME type.
 * @param profile The retailer profile.
 * @returns The rule when host, path, status 200, and MIME type all match.
 */
export function matchCaptureRule(
  response: ResponseInfo,
  profile: RetailerProfile,
): CaptureRule | null {
  const rule = findRuleForUrl(response.url, profile);
  // The MIME type is compared without parameters such as a charset.
  const mimeType = response.mimeType
    .split(";", 1)
    .join("")
    .trim()
    .toLowerCase();
  if (
    rule === null ||
    response.status !== 200 ||
    mimeType !== mimeTypeOfKind(rule.kind)
  ) {
    return null;
  }
  return rule;
}

/**
 * Build the envelope of an accepted body.
 *
 * @param rule The accepting rule.
 * @param body The response body text.
 * @returns Exactly `{kind, rule, body}`.
 */
export function buildCapture(rule: CaptureRule, body: string): CaptureEnvelope {
  return { kind: rule.kind, rule: rule.id, body };
}

/** The captures of one sync, bounded by the D12 limits. */
export class CaptureBuffer {
  private readonly items: CaptureEnvelope[] = [];

  /** The captures accepted so far, in arrival order. */
  get captures(): readonly CaptureEnvelope[] {
    return [...this.items];
  }

  /** The number of captures accepted so far. */
  get size(): number {
    return this.items.length;
  }

  /**
   * Whether one more capture fits within both D12 limits.
   *
   * @param capture The envelope.
   * @returns False when the body or the count would be above its limit.
   */
  fits(capture: CaptureEnvelope): boolean {
    return (
      capture.body.length <= MAX_BODY_CHARACTERS &&
      this.items.length < MAX_CAPTURES
    );
  }

  /**
   * Add one capture.
   *
   * @param capture The envelope.
   * @throws {CaptureLimitExceededError} When the body or the count is above its limit.
   */
  add(capture: CaptureEnvelope): void {
    if (capture.body.length > MAX_BODY_CHARACTERS) {
      throw new CaptureLimitExceededError("body above the per-capture cap");
    }
    if (this.items.length >= MAX_CAPTURES) {
      throw new CaptureLimitExceededError("too many captures");
    }
    this.items.push(capture);
  }

  /** Remove every capture. */
  clear(): void {
    this.items.length = 0;
  }
}
