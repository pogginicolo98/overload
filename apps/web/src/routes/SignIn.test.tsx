/**
 * The credentials form: what it refuses, and what it says when the API refuses.
 */
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HttpResponse, http } from "msw";
import { describe, expect, it } from "vitest";

import { server, url } from "@/test/msw";
import { render } from "@/test/render";

import { SignIn } from "./SignIn";

function signInReturning(status: number, body: unknown) {
  server.use(
    http.post(url("/api/v1/auth/sign-in/"), () =>
      body === null
        ? new HttpResponse(null, { status })
        : HttpResponse.json(body, { status }),
    ),
  );
}

describe("what the form refuses on its own", () => {
  it("will not submit an empty form, and does not ask the server", async () => {
    // The handler is absent on purpose: MSW is set to fail the test on any
    // request nobody wrote a handler for, so this asserts that no request was
    // made without having to spy on anything.
    render(<SignIn />);

    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByText("Enter your username or your email address."),
    ).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
  });

  it("marks the field itself, not only the message", async () => {
    // A message below a field is invisible to a screen reader that has focus in
    // the field. aria-invalid and aria-describedby are what connect the two.
    render(<SignIn />);

    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    const field = await screen.findByLabelText("Username or email");
    expect(field).toHaveAttribute("aria-invalid", "true");
    expect(field).toHaveAccessibleDescription(
      "Enter your username or your email address.",
    );
  });

  it("does not treat a handle of only spaces as filled in", async () => {
    render(<SignIn />);

    await userEvent.type(screen.getByLabelText("Username or email"), "   ");
    await userEvent.type(screen.getByLabelText("Password"), "a-passphrase");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByText("Enter your username or your email address."),
    ).toBeInTheDocument();
  });
});

describe("what it sends", () => {
  it("sends the handle and the password under the names the API uses", async () => {
    let body: unknown = null;
    server.use(
      http.post(url("/api/v1/auth/sign-in/"), async ({ request }) => {
        body = await request.json();
        return HttpResponse.json({ username: "alex", display_name: "" });
      }),
    );
    render(<SignIn />);

    await userEvent.type(screen.getByLabelText("Username or email"), "alex");
    await userEvent.type(screen.getByLabelText("Password"), "a-passphrase");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await screen.findByRole("button", { name: "Sign in" });
    expect(body).toEqual({ username_or_email: "alex", password: "a-passphrase" });
  });
});

describe("what it says when the API refuses", () => {
  it.each([
    ["invalid_credentials", 401, "Those details do not match an account."],
    ["throttled", 429, "Too many attempts. Wait a moment and try again."],
    ["validation_failed", 400, "Check the fields above."],
  ])(
    "translates %s rather than showing the server's words",
    async (code, status, shown) => {
      // The API's `detail` is English for a log (§ Localization). What a person
      // reads comes from the catalogue, chosen by the code.
      signInReturning(status, { code, detail: "a sentence meant for a log" });
      render(<SignIn />);

      await userEvent.type(screen.getByLabelText("Username or email"), "alex");
      await userEvent.type(screen.getByLabelText("Password"), "wrong");
      await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

      const alert = await screen.findByRole("alert");
      expect(alert).toHaveTextContent(shown);
      expect(alert).not.toHaveTextContent("a sentence meant for a log");
    },
  );

  it("says something a person can act on when the request never arrives", async () => {
    server.use(http.post(url("/api/v1/auth/sign-in/"), () => HttpResponse.error()));
    render(<SignIn />);

    await userEvent.type(screen.getByLabelText("Username or email"), "alex");
    await userEvent.type(screen.getByLabelText("Password"), "a-passphrase");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No connection. Check your network and try again.",
    );
  });

  it("shows a code it has no translation for as a translated fallback", async () => {
    // An older client meeting a code added since (§ The API contract). It must
    // not print the identifier on the screen.
    signInReturning(418, { code: "a_code_from_the_future", detail: "" });
    render(<SignIn />);

    await userEvent.type(screen.getByLabelText("Username or email"), "alex");
    await userEvent.type(screen.getByLabelText("Password"), "a-passphrase");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Something went wrong. Try again.");
    expect(alert).not.toHaveTextContent("a_code_from_the_future");
  });
});

describe("in Italian", () => {
  it("shows every string from the Italian catalogue", async () => {
    // D7 is a product requirement rather than a later refinement, so it is
    // tested from the first screen.
    render(<SignIn />, { language: "it" });

    expect(screen.getByRole("heading", { name: "Accedi" })).toBeInTheDocument();
    expect(screen.getByLabelText("Nome utente o email")).toBeInTheDocument();

    signInReturning(401, { code: "invalid_credentials", detail: "" });
    await userEvent.type(screen.getByLabelText("Nome utente o email"), "alex");
    await userEvent.type(screen.getByLabelText("Password"), "wrong");
    await userEvent.click(screen.getByRole("button", { name: "Accedi" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Questi dati non corrispondono a nessun account.",
    );
  });
});
