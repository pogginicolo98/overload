import { describe, expect, it } from "vitest";

import english from "./locales/en.json";
import { FALLBACK_LANGUAGE, preferredLanguage } from "./index";
import italian from "./locales/it.json";

function keysOf(catalogue: unknown, prefix = ""): string[] {
  if (catalogue === null || typeof catalogue !== "object") return [prefix];
  return Object.entries(catalogue).flatMap(([key, value]) =>
    keysOf(value, prefix ? `${prefix}.${key}` : key),
  );
}

describe("the catalogues", () => {
  it("carry exactly the same keys", () => {
    // The D7 failure this guards: the strings that get missed are the ones
    // nobody looks at, and a missing Italian key renders as the key itself —
    // visible to whoever reads Italian, which is nobody running the suite.
    expect(keysOf(italian).sort()).toEqual(keysOf(english).sort());
  });

  it("have a translation for every error code the client can be shown", () => {
    // Every one of these is a `code` the API can return, and an untranslated
    // one puts a machine identifier on the screen.
    const codes = keysOf(english)
      .filter((key) => key.startsWith("errors."))
      .map((key) => key.slice("errors.".length));

    expect(codes).toEqual(
      expect.arrayContaining([
        "invalid_credentials",
        "throttled",
        "validation_failed",
        "not_authenticated",
        "network_error",
        "unexpected_error",
      ]),
    );
  });
});

describe("choosing a language", () => {
  it("takes the first one the browser asks for that we have", () => {
    expect(preferredLanguage(["it-IT", "en-GB"])).toBe("it");
    expect(preferredLanguage(["en-GB", "it-IT"])).toBe("en");
  });

  it("ignores a language we do not have", () => {
    expect(preferredLanguage(["de-DE", "it"])).toBe("it");
  });

  it("falls back rather than showing nothing", () => {
    expect(preferredLanguage([])).toBe(FALLBACK_LANGUAGE);
    expect(preferredLanguage(["de-DE"])).toBe(FALLBACK_LANGUAGE);
  });
});
