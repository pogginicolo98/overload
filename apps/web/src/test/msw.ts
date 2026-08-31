/**
 * The fake network.
 *
 * MSW intercepts at the network layer, which is why D46 chose it: the wrapper,
 * the query cache and the error handling all run for real, and the only thing
 * replaced is the server. It is also what makes failure testable — a refusal or
 * a dropped connection is a handler rather than a mock of our own code.
 */
import { setupServer } from "msw/node";

export const server = setupServer();

/**
 * An absolute URL for a handler to match.
 *
 * Under Node, a handler written as a relative path matches nothing: there is no
 * document to resolve it against, so the request escapes MSW and tries the real
 * network — which fails as `ECONNREFUSED` and, once the client has turned that
 * into a code, looks exactly like a gym with no signal. The client sends to
 * `location.origin`, so handlers are written against the same one.
 */
export function url(path: string): string {
  return `${location.origin}${path}`;
}
