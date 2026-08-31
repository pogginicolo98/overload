import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "@/App";
import { initialiseI18n } from "@/i18n";

import "./index.css";

initialiseI18n();

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // The cache is not persisted yet. D29 puts it in IndexedDB along with the
      // write queue, and both belong to the first screen that has something
      // worth not losing — a login page has nothing to queue.
      retry: false,
      refetchOnWindowFocus: false,
    },
  },
});

const root = document.getElementById("root");
if (!root) throw new Error("index.html is missing its root element.");

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
);
