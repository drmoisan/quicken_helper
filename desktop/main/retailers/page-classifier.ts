/**
 * Pure classification of a retailer main-frame page (spec `### Page classification`).
 * Precedence is challenge, then login, then order history, then unknown.
 */
import type { PageKind } from "../../shared/retailer-sync/sync-state";
import { parseUrl, type RetailerProfile } from "./retailer-profile";

/** The signals of one settled main-frame navigation. */
export interface PageSignals {
  /** The main-frame URL. */
  readonly url: string;
  /** The HTTP status of the main document, or null when unknown. */
  readonly documentStatus: number | null;
  /** The statuses of responses that matched a capture rule on this page. */
  readonly captureStatuses: readonly number[];
}

const CHALLENGE_STATUSES: ReadonlySet<number> = new Set([403, 429]);
const LOGIN_STATUS = 401;

/** Return true when any pattern matches the path. */
function matchesAny(patterns: readonly RegExp[], path: string): boolean {
  return patterns.some((pattern) => pattern.test(path));
}

/**
 * Classify a page from its URL and statuses.
 *
 * @param input The page signals.
 * @param profile The retailer profile.
 * @returns `challenge`, `login`, `order_history`, or `unknown`.
 */
export function classifyPage(
  input: PageSignals,
  profile: RetailerProfile,
): PageKind {
  const parsed = parseUrl(input.url);
  const path = parsed?.pathname ?? "";
  const statusChallenge =
    (input.documentStatus !== null &&
      CHALLENGE_STATUSES.has(input.documentStatus)) ||
    input.captureStatuses.some((status) => CHALLENGE_STATUSES.has(status));
  // The checks run in precedence order: a challenge outranks a login, and a login
  // outranks order history, because the user must act before any capture is useful.
  if (matchesAny(profile.challengePathPatterns, path) || statusChallenge) {
    return "challenge";
  }
  if (
    matchesAny(profile.loginPathPatterns, path) ||
    input.captureStatuses.includes(LOGIN_STATUS)
  ) {
    return "login";
  }
  const allowedHost =
    parsed !== null && profile.hosts.includes(parsed.hostname);
  if (allowedHost && matchesAny(profile.orderHistoryPathPatterns, path)) {
    return "order_history";
  }
  return "unknown";
}
