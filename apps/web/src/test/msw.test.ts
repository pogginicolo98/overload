/**
 * The harness itself: what a test is allowed to reach.
 */
import { afterEach, describe, expect, it, vi } from "vitest";

import { url } from "./msw";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("a request no handler was written for", () => {
  it("is refused by MSW instead of being sent to the network", async () => {
    // MSW reports the refusal on console.error as well; silenced, so that the
    // output of a run stays about what failed.
    vi.spyOn(console, "error").mockImplementation(() => undefined);

    const failure = await globalThis.fetch(url("/api/v1/nobody-wrote-a-handler/")).then(
      () => null,
      (error: unknown) => error,
    );

    // Looking at who refused it is the point. Under "warn", or under an option
    // name MSW no longer reads — which is what msw 3's rename did — the request
    // goes out and fails as ECONNREFUSED: a rejection too, from the network.
    expect(failure).toBeInstanceOf(TypeError);
    expect(String((failure as TypeError).cause)).toContain("[MSW]");
  });
});
