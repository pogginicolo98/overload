/**
 * The translation layer, present from the first string rather than added later.
 *
 * D7: retrofitting this means a pass over every component ever written, and in
 * practice the strings that get missed are the ones nobody looks at. English is
 * the source language, Italian a catalogue beside it.
 */
import i18next from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";
import it from "./locales/it.json";

export const LANGUAGES = ["en", "it"] as const;
export type Language = (typeof LANGUAGES)[number];

export const FALLBACK_LANGUAGE: Language = "en";

/** The browser's preference, if it is one of ours. */
export function preferredLanguage(
  requested: readonly string[] = navigator.languages,
): Language {
  for (const tag of requested) {
    const base = tag.split("-")[0];
    if (LANGUAGES.includes(base as Language)) return base as Language;
  }
  return FALLBACK_LANGUAGE;
}

export function initialiseI18n(language: Language = preferredLanguage()): void {
  void i18next.use(initReactI18next).init({
    resources: { en: { translation: en }, it: { translation: it } },
    lng: language,
    fallbackLng: FALLBACK_LANGUAGE,
    interpolation: {
      // React escapes what it renders, so escaping here would double-escape an
      // apostrophe and put &#39; on the screen.
      escapeValue: false,
    },
  });
}

export { i18next };
