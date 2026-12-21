/**
 * The offline shell of D29, and the icons of D63, as a check rather than an
 * intention.
 *
 * What the service worker precaches is decided by vite-plugin-pwa and Workbox,
 * from the configuration in vite.config.ts and a glob over dist/. A release of
 * either that read that configuration differently would not fail the build: it
 * would ship a service worker with a shorter list, and the application would
 * stop opening without a connection — the one case nobody tries by hand.
 *
 * So this reads the list out of the built service worker and requires in it
 * the shell — the page, the web manifest, and everything the entry needs to
 * render, which is the same set the budget measures — and every icon the built
 * manifest declares.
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

/**
 * The manifest's icons, written the way the precache list writes a file:
 * relative to the root, where the manifest and the service worker both sit.
 * Resolved as URLs, so that "/icon.png" and "icon.png" name the same file.
 */
function iconFiles(manifest) {
  const root = "https://overload.invalid/";
  return new Set(
    (manifest.icons ?? []).map((icon) => new URL(icon.src, root).pathname.slice(1)),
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

const icons = iconFiles(
  JSON.parse(await readFile(new URL("manifest.webmanifest", DIST), "utf8")),
);

// The same reasoning as the empty list above: no icon to require is no check.
if (icons.size === 0) {
  console.error(
    "Found no icons in dist/manifest.webmanifest, so there are none to " +
      "require in the precache — and an application without one cannot be " +
      "installed. Check the manifest in vite.config.ts.",
  );
  exit(1);
}

const missingIcons = [...icons].filter((file) => !precached.has(file));

if (missingIcons.length > 0) {
  console.error(
    "The service worker does not precache the manifest's icons:\n" +
      missingIcons.map((file) => `  missing  ${file}\n`).join("") +
      "They are precached on purpose (D63). Check includeManifestIcons in " +
      "vite.config.ts against the release notes of vite-plugin-pwa.",
  );
  exit(1);
}

console.log(
  `  ${precached.size} files precached: the shell of ${shell.length} and ` +
    `${icons.size} icons among them`,
);
if (argv.includes("--verbose")) {
  for (const file of [...precached].sort()) console.log(`    ${file}`);
}
