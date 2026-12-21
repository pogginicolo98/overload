/// <reference types="vitest/config" />
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import tailwind from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";
import { VitePWA } from "vite-plugin-pwa";

// The palette is written down once, in assets/palette.json, and read here rather
// than repeated: tools/icons/generate.py reads the same file, and src/index.css
// mirrors it under a test. The splash screen behind the icon and the icon's own
// background have to be the same colour, or a seam shows on the way in.
const palette = JSON.parse(
  readFileSync(new URL("../../assets/palette.json", import.meta.url), "utf8"),
) as { background: string; main: string; accent: string };

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "OVERLOAD_");

  return {
    plugins: [
      react(),
      tailwind(),
      VitePWA({
        // "prompt" and not "autoUpdate", with no prompt built yet, which is the
        // conservative combination: a new service worker installs and waits,
        // then takes over the next time the application is opened. autoUpdate
        // can reload the page under somebody — and this is used mid-session,
        // between two sets, with a timer running (D31).
        registerType: "prompt",
        manifest: {
          name: "Overload",
          short_name: "Overload",
          description: "A training suite for the gym.",
          start_url: "/",
          scope: "/",
          display: "standalone",
          orientation: "portrait",
          background_color: palette.background,
          theme_color: palette.main,
          icons: [
            { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
            { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
            {
              // The same file again, declared maskable: a launcher applies its
              // own mask, and this one is a full square with the glyph well
              // inside the safe circle. Without a maskable entry Android pads
              // the icon into a white tile and the design disappears.
              src: "/icon-512.png",
              sizes: "512x512",
              type: "image/png",
              purpose: "maskable",
            },
          ],
        },
        // The icons above are precached as well (D63). This is the plugin's
        // default, written out because globPatterns below reads as if it
        // excluded them: the plugin adds them on its own, past the glob. The
        // cost is one download per install or icon change, and in exchange
        // whatever shows an icon offline finds it. favicon.ico and
        // apple-touch-icon.png are not in the manifest and stay out: a browser
        // tab and iOS's Add to Home Screen read them, not the installed app.
        includeManifestIcons: true,
        workbox: {
          // D29: the shell, and no API data. There is exactly one cache of API
          // data in this client and it belongs to TanStack Query — two caching
          // layers that do not know about each other produce the bug where
          // stale data appears and nobody can tell which layer it came from.
          // A web font would belong in here too.
          globPatterns: ["**/*.{js,css,html}"],
          navigateFallback: "/index.html",
          navigateFallbackDenylist: [/^\/api\//],
        },
        // Off in development, which is the default and worth leaving alone: a
        // service worker serving a stale shell from yesterday is among the
        // least obvious ways to lose an afternoon.
        devOptions: { enabled: false },
      }),
    ],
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
