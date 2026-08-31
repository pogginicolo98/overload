import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";

import { initialiseI18n } from "@/i18n";

import { server } from "./msw";

initialiseI18n("en");

// onUnhandledRequest: "error" so that a request nobody wrote a handler for
// fails the test instead of quietly reaching the real network.
beforeAll(() => {
  server.listen({ onUnhandledRequest: "error" });
});

afterEach(() => {
  cleanup();
  server.resetHandlers();
});

afterAll(() => {
  server.close();
});
