import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render as renderWithoutProviders } from "@testing-library/react";
import type { ReactElement } from "react";

import { i18next } from "@/i18n";

/**
 * Render a component with the providers the application gives it.
 *
 * A fresh QueryClient per test, or one test's cached user is the next test's
 * starting state — which is the sort of coupling that makes a suite pass in one
 * order and fail in another.
 */
export function render(
  ui: ReactElement,
  { language = "en" }: { language?: string } = {},
) {
  void i18next.changeLanguage(language);

  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });

  return renderWithoutProviders(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>,
  );
}
