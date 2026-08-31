import { useTranslation } from "react-i18next";

import { LANGUAGES } from "@/i18n";
import { cn } from "@/lib/cn";

/**
 * Switching language, which exists on the first screen because D7 makes both
 * languages a product requirement rather than a later refinement.
 *
 * A row of buttons and not a `<select>`: two options do not need a menu, and a
 * pressed button says which one is current without anything having to be read
 * out.
 */
export function LanguageChoice() {
  const { i18n, t } = useTranslation();

  return (
    <div className="flex gap-1" role="group" aria-label={t("language.label")}>
      {LANGUAGES.map((language) => (
        <button
          key={language}
          type="button"
          aria-pressed={i18n.language === language}
          onClick={() => void i18n.changeLanguage(language)}
          className={cn(
            "min-h-11 rounded-lg px-3 text-sm",
            "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900",
            i18n.language === language
              ? "bg-slate-900 text-white"
              : "text-slate-600 hover:bg-slate-100",
          )}
        >
          {t(`language.${language}`)}
        </button>
      ))}
    </div>
  );
}
