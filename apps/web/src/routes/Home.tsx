import { useTranslation } from "react-i18next";

import { LanguageChoice } from "@/components/LanguageChoice";
import { Button } from "@/components/ui/button";
import type { CurrentUser } from "@/auth/session";
import { useSignOut } from "@/auth/session";

/**
 * Somewhere to land after signing in.
 *
 * Deliberately almost empty: it exists so that the session can be shown to
 * survive a reload, and the product's actual screens wait for the models they
 * need. What it does prove is that `display_name` falls back to the handle,
 * which is a decision taken on the server (D19) and read here.
 */
export function Home({ user }: { user: CurrentUser }) {
  const { t } = useTranslation();
  const signOut = useSignOut();

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-sm flex-col justify-center gap-6 p-4">
      <div className="flex items-baseline justify-between">
        <h1 className="text-2xl font-semibold">
          {t("home.greeting", { name: user.display_name || user.username })}
        </h1>
        <LanguageChoice />
      </div>
      <Button onClick={() => signOut.mutate()} disabled={signOut.isPending}>
        {t("home.signOut")}
      </Button>
    </main>
  );
}
