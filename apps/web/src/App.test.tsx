/**
 * The whole slice, end to end against a fake network: a cold start, signing in,
 * staying signed in, and signing out.
 */
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { server, url } from "@/test/msw";
import { render } from "@/test/render";

import { App } from "./App";

const ALEX = {
  id: "01a04ddd-a470-74ad-bb0a-1eac2285013c",
  username: "alex",
  display_name: "Alex Doe",
  email: null,
  pending_email: null,
  locale: "en",
  units: "metric",
  default_rest_seconds: 90,
  show_rir: true,
  body_weight: null,
  body_weight_follows_weigh_ins: true,
  created_at: "2026-08-30T09:00:00Z",
};

function currentUserIs(user: unknown) {
  server.use(
    http.get(url("/api/v1/me/"), () =>
      user === null
        ? HttpResponse.json({ code: "not_authenticated", detail: "" }, { status: 401 })
        : HttpResponse.json(user),
    ),
  );
}

describe("a cold start", () => {
  it("shows the sign-in form when nobody is signed in", async () => {
    // The 401 is an answer, not a failure: it is what every first request gets,
    // and it is also what sets the CSRF cookie that makes signing in possible.
    currentUserIs(null);
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("shows the account when the session is still good", async () => {
    // The session outliving a reload is the point of D18's long cookie.
    currentUserIs(ALEX);
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Hello, Alex Doe" }),
    ).toBeInTheDocument();
  });

  it("greets somebody with no display name by their handle", async () => {
    // Empty means "show the username", which is a decision taken on the server
    // (D19) and read here rather than reimplemented.
    currentUserIs({ ...ALEX, display_name: "" });
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Hello, alex" }),
    ).toBeInTheDocument();
  });

  it("says something a person can act on when the request fails", async () => {
    // Not a blank screen, and not the server's sentence.
    server.use(
      http.get(url("/api/v1/me/"), () =>
        HttpResponse.text("<html>500</html>", { status: 500 }),
      ),
    );
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Something went wrong. Try again.",
    );
  });
});

describe("signing in", () => {
  it("lands on the account without asking the server who it is again", async () => {
    // The sign-in response *is* the current user, so it is written into the
    // cache. A second GET /me/ here would be a round trip for something already
    // in hand — and MSW is set to fail on an unhandled request, so if the code
    // did make one this test would say so.
    currentUserIs(null);
    server.use(http.post(url("/api/v1/auth/sign-in/"), () => HttpResponse.json(ALEX)));
    render(<App />);

    await userEvent.type(await screen.findByLabelText("Username or email"), "alex");
    await userEvent.type(screen.getByLabelText("Password"), "a-passphrase");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", { name: "Hello, Alex Doe" }),
    ).toBeInTheDocument();
  });

  it("stays on the form when the credentials are refused", async () => {
    currentUserIs(null);
    server.use(
      http.post(url("/api/v1/auth/sign-in/"), () =>
        HttpResponse.json({ code: "invalid_credentials", detail: "" }, { status: 401 }),
      ),
    );
    render(<App />);

    await userEvent.type(await screen.findByLabelText("Username or email"), "alex");
    await userEvent.type(screen.getByLabelText("Password"), "wrong");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Those details do not match an account.",
    );
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });
});

describe("signing out", () => {
  it("returns to the form", async () => {
    // A stateful fake, so that /me/ answers the way the server would once the
    // session is gone. A handler that kept returning the account would let an
    // implementation which needs a refetch to notice pass this test.
    let session: typeof ALEX | null = ALEX;
    server.use(
      http.get(url("/api/v1/me/"), () =>
        session === null
          ? HttpResponse.json(
              { code: "not_authenticated", detail: "" },
              { status: 401 },
            )
          : HttpResponse.json(session),
      ),
      http.post(url("/api/v1/auth/sign-out/"), () => {
        session = null;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    render(<App />);

    await userEvent.click(await screen.findByRole("button", { name: "Sign out" }));

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });
});
