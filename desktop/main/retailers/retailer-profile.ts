/**
 * The retailer profile: the data that tells the sync engine where a retailer's order
 * history lives and which responses to capture (spec `## Terms`, decisions D1, D5, D13).
 * Profile values are implementation-time assumptions; this module holds the type, the
 * validation every shipped profile must pass, and the pure template helpers.
 */
import { isJsonObject } from "../../shared/protocol/json-rpc";
import type { SyncRetailer } from "../../shared/protocol/v1-methods";

/** The body kind of a capture, as the sidecar's `captures[].kind` names it. */
export type CaptureKind = "json" | "html";

/** One allowlisted response shape whose body the debugger may read. */
export interface CaptureRule {
  /** The rule identifier the sidecar's retailer keys module expects. */
  readonly id: string;
  readonly kind: CaptureKind;
  /** The exact response host. */
  readonly host: string;
  /** Matched against the response URL path. */
  readonly pathPattern: RegExp;
}

/** The sync data of one retailer. */
export interface RetailerProfile {
  readonly retailer: SyncRetailer;
  /** The persistent Electron session partition of the retailer. */
  readonly partition: string;
  /** Hosts a retailer window may navigate to and capture from. */
  readonly hosts: readonly string[];
  /** The order-history page loaded when a sync starts. */
  readonly startUrl: string;
  /** A detail-page template holding `{orderId}`, or null when list pages suffice. */
  readonly detailUrlTemplate: string | null;
  /** The capture rule whose bodies list the order identifiers for the template. */
  readonly identifierRule: string | null;
  /** Read candidate order identifiers from one body of `identifierRule` (pure). */
  readonly readOrderIdentifiers: (body: string) => readonly string[];
  readonly captureRules: readonly CaptureRule[];
  readonly loginPathPatterns: readonly RegExp[];
  readonly challengePathPatterns: readonly RegExp[];
  readonly orderHistoryPathPatterns: readonly RegExp[];
}

/** The placeholder of an order identifier in a URL template. */
export const ORDER_ID_PLACEHOLDER = "{orderId}";

// D13: an identifier read from a capture fills a template only in this form.
const ORDER_ID_PATTERN = /^[A-Za-z0-9-]{1,64}$/;

/**
 * Return the MIME type a response of the given capture kind must carry.
 *
 * @param kind The capture kind.
 * @returns `application/json` or `text/html`.
 */
export function mimeTypeOfKind(kind: CaptureKind): string {
  return kind === "json" ? "application/json" : "text/html";
}

/** Parse a URL with the WHATWG URL class, or return null when it cannot be parsed. */
export function parseUrl(url: string): URL | null {
  return URL.canParse(url) ? new URL(url) : null;
}

/**
 * Return true when `url` is an `https:` URL whose host is in the profile allowlist.
 *
 * @param url The URL text.
 * @param profile The retailer profile.
 * @returns Whether the URL is an allowlisted `https:` URL.
 */
export function isAllowlistedHttpsUrl(
  url: string,
  profile: RetailerProfile,
): boolean {
  const parsed = parseUrl(url);
  return (
    parsed !== null &&
    parsed.protocol === "https:" &&
    profile.hosts.includes(parsed.hostname)
  );
}

/**
 * Validate a profile: the start URL and the template are `https:` with an allowlisted
 * host, and every capture rule host is allowlisted.
 *
 * @param profile The profile to validate.
 * @returns The problems found; an empty list means the profile is valid.
 */
export function validateProfile(profile: RetailerProfile): readonly string[] {
  const problems: string[] = [];
  if (!isAllowlistedHttpsUrl(profile.startUrl, profile)) {
    problems.push("startUrl is not an allowlisted https URL");
  }
  const template = profile.detailUrlTemplate;
  // A template is checked with a valid sample identifier, because the placeholder
  // itself is not a valid URL path segment for every parser.
  if (
    template !== null &&
    (!template.includes(ORDER_ID_PLACEHOLDER) ||
      !isAllowlistedHttpsUrl(
        template.replace(ORDER_ID_PLACEHOLDER, "A1"),
        profile,
      ))
  ) {
    problems.push("detailUrlTemplate is not an allowlisted https template");
  }
  // Every capture rule must read from an allowlisted host.
  for (const rule of profile.captureRules) {
    if (!profile.hosts.includes(rule.host)) {
      problems.push(
        `capture rule ${rule.id} names a host outside the allowlist`,
      );
    }
  }
  return problems;
}

/**
 * Fill a URL template with an order identifier read from a capture (D13).
 *
 * @param template The template holding `{orderId}`.
 * @param orderId The candidate identifier.
 * @returns The URL, or null when the identifier does not match `^[A-Za-z0-9-]{1,64}$`.
 */
export function fillTemplate(template: string, orderId: string): string | null {
  return ORDER_ID_PATTERN.test(orderId)
    ? template.replace(ORDER_ID_PLACEHOLDER, orderId)
    : null;
}

/**
 * Read the string values of `idKey` from the objects of the list under `containerKey`
 * of a JSON body. Values of another type and a body that is not such a document give
 * no identifier; validation happens in `fillTemplate`.
 *
 * @param body The capture body.
 * @param containerKey The top-level key of the order list.
 * @param idKey The identifier key of each order object.
 * @returns The candidate identifiers in list order.
 */
export function readIdentifiersFromJsonList(
  body: string,
  containerKey: string,
  idKey: string,
): readonly string[] {
  let document: unknown;
  try {
    document = JSON.parse(body);
  } catch {
    // A body that is not JSON lists no identifier; the sidecar reports its shape.
    return [];
  }
  if (!isJsonObject(document)) {
    return [];
  }
  const list = new Map(Object.entries(document)).get(containerKey);
  if (!Array.isArray(list)) {
    return [];
  }
  const identifiers: string[] = [];
  // Keep only string identifiers of object entries.
  for (const entry of list) {
    const value: unknown = isJsonObject(entry)
      ? new Map(Object.entries(entry)).get(idKey)
      : undefined;
    if (typeof value === "string") {
      identifiers.push(value);
    }
  }
  return identifiers;
}
