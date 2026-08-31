/**
 * The only place in this client that talks to the network (D30).
 *
 * One place, because three cross-cutting concerns live here — the CSRF token,
 * the shape of an error, and turning a failure into something an interface can
 * act on — and a second client would be a second place any of them could be
 * forgotten. `ETag` and `If-Match` join this file with the first resource
 * write; nothing the API serves has a version yet.
 */
import createClient, { type Middleware } from "openapi-fetch";

import type { paths } from "./schema";

/**
 * A failure the API described, in the one shape § The API contract gives it.
 *
 * `code` is the part that is contract, and the only part an interface may
 * branch on. `detail` is English, meant for a log and for whoever is debugging,
 * and is never shown to anybody — the words come from the translation catalogue
 * (§ Localization).
 */
export class ApiError extends Error {
  // Written out rather than declared as constructor parameters, because
  // `erasableSyntaxOnly` forbids the shorthand: it is the one piece of
  // TypeScript that emits code rather than disappearing, so a runtime that only
  // strips types would silently produce a class with no fields.
  readonly status: number;
  readonly code: string;
  readonly detail: string;
  readonly fields: Record<string, string[]> | undefined;

  constructor(
    status: number,
    code: string,
    detail: string,
    fields?: Record<string, string[]>,
    options?: { cause?: unknown },
  ) {
    // The cause is kept rather than swallowed. Turning every thrown thing into
    // "network_error" is right for the interface and terrible for debugging: it
    // makes a misconfiguration look exactly like a gym with no signal.
    super(`${status} ${code}: ${detail}`, options);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.detail = detail;
    this.fields = fields;
  }
}

const NEEDS_CSRF_TOKEN = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function readCookie(name: string): string | undefined {
  const prefix = `${name}=`;
  for (const entry of document.cookie.split("; ")) {
    if (entry.startsWith(prefix)) return decodeURIComponent(entry.slice(prefix.length));
  }
  return undefined;
}

/**
 * Django expects the value of the `csrftoken` cookie echoed in a header (D18).
 *
 * The cookie arrives from `GET /api/v1/me/`, which sets it whether or not
 * anybody is signed in — so the 401 a cold start receives is what makes the
 * first sign-in possible.
 */
const csrfToken: Middleware = {
  onRequest({ request }) {
    if (!NEEDS_CSRF_TOKEN.has(request.method)) return undefined;
    const token = readCookie("csrftoken");
    if (token) request.headers.set("X-CSRFToken", token);
    return request;
  },
};

export const api = createClient<paths>({
  // The origin the page came from, never one configured anywhere: in
  // development the browser reaches Django through Vite's proxy and in
  // production through Caddy, and neither is something this client should know
  // about (D54).
  //
  // `location.origin` rather than a bare "/" so that the same code runs under a
  // test runner, where a relative URL has no document to resolve against and
  // every request would fail as if the network were down.
  baseUrl: location.origin,
  credentials: "same-origin",
  // Looked up on every call rather than captured once. openapi-fetch otherwise
  // keeps whatever `fetch` was when this module was imported, and anything that
  // replaces it afterwards is then ignored — a service worker installing, or
  // the test runner's interceptor starting after the imports have run, which is
  // how this was found.
  fetch: (request) => globalThis.fetch(request),
});
api.use(csrfToken);

type Result<T> = { data?: T; error?: unknown; response: Response };

function asApiError(status: number, body: unknown): ApiError {
  if (body !== null && typeof body === "object" && "code" in body) {
    const envelope = body as {
      code: unknown;
      detail?: unknown;
      fields?: Record<string, string[]>;
    };
    if (typeof envelope.code === "string") {
      return new ApiError(
        status,
        envelope.code,
        typeof envelope.detail === "string" ? envelope.detail : "",
        envelope.fields,
      );
    }
  }
  // Not our envelope: a proxy in the way, an unhandled exception rendered as
  // HTML, anything. The interface still has to say something, and what it must
  // not do is put an unknown body on the screen.
  return new ApiError(status, "unexpected_error", "");
}

/**
 * Take the data out of a response, or throw an {@link ApiError}.
 *
 * Every caller goes through this, so there is one answer to "what does a
 * failure look like" — which is what lets the interface translate a code
 * instead of inspecting a status somewhere.
 */
export async function unwrap<T>(pending: Promise<Result<T>>): Promise<T> {
  let result: Result<T>;
  try {
    result = await pending;
  } catch (cause) {
    // fetch rejects when the request never reached anybody: no signal in the
    // gym, the server down, DNS. A code rather than an exception, so the
    // interface treats it like any other failure it can translate.
    throw new ApiError(
      0,
      "network_error",
      "The request did not reach the server.",
      undefined,
      { cause },
    );
  }

  if (!result.response.ok) throw asApiError(result.response.status, result.error);
  // A 204 has no body on purpose, and the caller's type says so.
  return result.data as T;
}
