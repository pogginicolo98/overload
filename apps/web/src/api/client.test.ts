/**
 * The one place that talks to the network, and the three things it knows.
 */
import { HttpResponse, http } from "msw";
import { beforeEach, describe, expect, it } from "vitest";

import { server, url } from "@/test/msw";

import { ApiError, api, unwrap } from "./client";

function clearCookies() {
  for (const entry of document.cookie.split("; ")) {
    const name = entry.split("=")[0];
    if (name) document.cookie = `${name}=; Max-Age=0; path=/`;
  }
}

beforeEach(clearCookies);

describe("the CSRF token", () => {
  it("is sent on a write, taken from the cookie Django set", async () => {
    document.cookie = "csrftoken=a-token; path=/";
    let seen: string | null = null;
    server.use(
      http.post(url("/api/v1/auth/sign-out/"), ({ request }) => {
        seen = request.headers.get("X-CSRFToken");
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await unwrap(api.POST("/api/v1/auth/sign-out/", {}));

    expect(seen).toBe("a-token");
  });

  it("is not sent on a read, which needs none", async () => {
    document.cookie = "csrftoken=a-token; path=/";
    let seen: string | null = "not asked";
    server.use(
      http.get(url("/api/v1/me/"), ({ request }) => {
        seen = request.headers.get("X-CSRFToken");
        return HttpResponse.json({ username: "alex" });
      }),
    );

    await unwrap(api.GET("/api/v1/me/"));

    expect(seen).toBeNull();
  });

  it("is simply absent when there is no cookie yet", async () => {
    // A cold start before GET /me/ has answered. The request still goes, and
    // Django refuses it — which is correct, and better than this layer
    // pretending to have a token.
    server.use(
      http.post(url("/api/v1/auth/sign-out/"), ({ request }) => {
        expect(request.headers.get("X-CSRFToken")).toBeNull();
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await unwrap(api.POST("/api/v1/auth/sign-out/", {}));
  });
});

describe("a failure", () => {
  it("becomes an ApiError carrying the code the client translates", async () => {
    server.use(
      http.get(url("/api/v1/me/"), () =>
        HttpResponse.json(
          { code: "not_authenticated", detail: "for the log" },
          { status: 401 },
        ),
      ),
    );

    await expect(unwrap(api.GET("/api/v1/me/"))).rejects.toMatchObject({
      status: 401,
      code: "not_authenticated",
      detail: "for the log",
    });
  });

  it("keeps the per-field codes of a validation failure", async () => {
    // These are what a form highlights, so losing them here would mean the
    // interface could only say "something is wrong somewhere".
    server.use(
      http.post(url("/api/v1/auth/sign-in/"), () =>
        HttpResponse.json(
          {
            code: "validation_failed",
            detail: "One or more fields were not accepted.",
            fields: { password: ["blank"] },
          },
          { status: 400 },
        ),
      ),
    );

    const failure = await unwrap(
      api.POST("/api/v1/auth/sign-in/", {
        body: { username_or_email: "alex", password: "" },
      }),
    ).catch((error: unknown) => error);

    expect(failure).toBeInstanceOf(ApiError);
    expect((failure as ApiError).fields).toEqual({ password: ["blank"] });
  });

  it("does not put an unrecognised body on the screen", async () => {
    // A proxy in the way, or an unhandled exception rendered as HTML. The
    // interface needs a code it can translate, not whatever arrived.
    server.use(
      http.get(url("/api/v1/me/"), () =>
        HttpResponse.text("<html>502 Bad Gateway</html>", { status: 502 }),
      ),
    );

    await expect(unwrap(api.GET("/api/v1/me/"))).rejects.toMatchObject({
      status: 502,
      code: "unexpected_error",
    });
  });

  it("turns a request that never arrived into a code as well", async () => {
    // The gym with no signal. An exception escaping here would reach a React
    // error boundary and blank the screen, where a code is a sentence.
    server.use(http.get(url("/api/v1/me/"), () => HttpResponse.error()));

    await expect(unwrap(api.GET("/api/v1/me/"))).rejects.toMatchObject({
      code: "network_error",
    });
  });
});

describe("a success", () => {
  it("hands back the body", async () => {
    server.use(
      http.get(url("/api/v1/me/"), () => HttpResponse.json({ username: "alex" })),
    );

    await expect(unwrap(api.GET("/api/v1/me/"))).resolves.toMatchObject({
      username: "alex",
    });
  });

  it("survives a 204, which has no body on purpose", async () => {
    server.use(
      http.post(
        url("/api/v1/auth/sign-out/"),
        () => new HttpResponse(null, { status: 204 }),
      ),
    );

    await expect(
      unwrap(api.POST("/api/v1/auth/sign-out/", {})),
    ).resolves.toBeUndefined();
  });
});
