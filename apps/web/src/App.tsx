import { useTranslation } from "react-i18next";

import { errorKeys, useCurrentUser } from "@/auth/session";
import { Home } from "@/routes/Home";
import { SignIn } from "@/routes/SignIn";

/**
 * Which of the two screens this client has.
 *
 * No router yet, deliberately. React Router is chosen (D46) and arrives with
 * the second address worth having one for; today the whole question is whether
 * anybody is signed in, and a route table for that would be a table with one
 * row and a redirect.
 */
export function App() {
  const { t } = useTranslation();
  const currentUser = useCurrentUser();

  if (currentUser.isPending) {
    // Deliberately not a spinner: this is one conditional request and it either
    // answers or fails, and a spinner that flashes for eighty milliseconds is
    // worse than nothing.
    return null;
  }

  if (currentUser.isError) {
    return (
      <main className="mx-auto flex min-h-dvh w-full max-w-sm items-center p-4">
        <p role="alert" className="text-red-700">
          {t(errorKeys(currentUser.error))}
        </p>
      </main>
    );
  }

  return currentUser.data ? <Home user={currentUser.data} /> : <SignIn />;
}
