/**
 * The offline shell of D29, as a check rather than an intention.
 *
 * What the service worker precaches is decided by vite-plugin-pwa and Workbox,
 * from the configuration in vite.config.ts and a glob over dist/. A release of
 * either that read that configuration differently would not fail the build: it
 * would ship a service worker with a shorter list, and the application would
 * stop opening without a connection — the one case nobody tries by hand.
 *
 * So this reads the list out of the built service worker and requires the
 * shell in it: the page, the web manifest, and everything the entry needs to
 * render, which is the same set the budget measures.
 */
import { readFile } from "node:fs/promises";
import { argv, exit } from "node:process";

import { DIST, initialFiles } from "./initial-files.mjs";

/** Workbox writes the precache list as a literal of `{url:"…",revision:…}`. */
function precachedUrls(serviceWorker) {
  return new Set(
    [...serviceWorker.matchAll(/\burl:"([^"]+)"/g)].map((match) => match[1]),
  );
}

const precached = precachedUrls(await readFile(new URL("sw.js", DIST), "utf8"));

// An empty list means this script can no longer read it, not that the shell is
// missing — and a check that quietly finds nothing to check is the failure it
// exists to prevent, so it stops here rather than passing.
if (precached.size === 0) {
  console.error(
    "Found no precache list in dist/sw.js. Workbox may have changed how it " +
      "writes one: read the file and update precachedUrls().",
  );
  exit(1);
}

const shell = ["index.html", "manifest.webmanifest", ...(await initialFiles())];
const missing = shell.filter((file) => !precached.has(file));

if (missing.length > 0) {
  console.error(
    "The service worker does not precache the application shell:\n" +
      missing.map((file) => `  missing  ${file}\n`).join("") +
      "Without these the application cannot open offline (D29). Check the " +
      "workbox options in vite.config.ts against the release notes of " +
      "vite-plugin-pwa.",
  );
  exit(1);
}

console.log(
  `  ${precached.size} files precached, the shell of ${shell.length} among them`,
);
if (argv.includes("--verbose")) {
  for (const file of [...precached].sort()) console.log(`    ${file}`);
}
