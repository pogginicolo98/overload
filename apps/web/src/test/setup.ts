import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterAll, afterEach, beforeAll } from "vitest";

import { initialiseI18n } from "@/i18n";

import { server } from "./msw";

initialiseI18n("en");

// onUnhandledFrame: "error" so that a request nobody wrote a handler for fails
// the test instead of quietly reaching the real network. msw 3 renamed it from
// onUnhandledRequest, and an unknown option is ignored at run time, falling back
// to a warning: msw.test.ts is what notices if that ever happens again.
beforeAll(() => {
  server.listen({ onUnhandledFrame: "error" });
});

afterEach(() => {
  cleanup();
  server.resetHandlers();
});

afterAll(() => {
  server.close();
});
