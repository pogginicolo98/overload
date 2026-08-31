/// <reference types="vitest/config" />
import { fileURLToPath } from "node:url";

import tailwind from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "OVERLOAD_");

  return {
    plugins: [react(), tailwind()],
    resolve: {
      alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
    },
    server: {
      proxy: {
        // D54: the browser must see one origin, or SameSite, the csrftoken
        // cookie and the X-CSRFToken header behave differently here than they
        // will in production — and that is the mechanism least worth having two
        // behaviours of.
        //
        // changeOrigin stays off, which is the default and is load-bearing.
        // Rewriting the Host header to the target would make Django compare an
        // Origin of localhost:5173 against a host of 127.0.0.1:8000 and refuse
        // every write as a CSRF failure.
        "/api": {
          target: env.OVERLOAD_API_ORIGIN ?? "http://127.0.0.1:8000",
        },
      },
    },
    build: {
      // Read by scripts/check-bundle-size.mjs to find what the entry actually
      // loads, rather than guessing from file names (D32).
      manifest: true,
    },
    test: {
      environment: "jsdom",
      globals: false,
      setupFiles: ["./src/test/setup.ts"],
      css: false,
    },
  };
});
