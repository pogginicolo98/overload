/**
 * What the browser must have before it can render, read from Vite's manifest.
 *
 * The entry chunk, its stylesheet, and the chunks it imports statically —
 * which is what Vite writes into `dist/.vite/manifest.json`, so nothing here
 * has to guess from file names. Anything loaded on demand is deliberately left
 * out. The budget (D32) measures this set, and the service worker check (D29)
 * requires it to be precached.
 */
import { readFile } from "node:fs/promises";

export const DIST = new URL("../dist/", import.meta.url);

export async function initialFiles() {
  const manifest = JSON.parse(
    await readFile(new URL(".vite/manifest.json", DIST), "utf8"),
  );
  const entry = Object.values(manifest).find((chunk) => chunk.isEntry);
  if (!entry) throw new Error("No entry chunk in dist/.vite/manifest.json.");

  const files = new Set();
  const visit = (chunk) => {
    if (!chunk || files.has(chunk.file)) return;
    files.add(chunk.file);
    for (const css of chunk.css ?? []) files.add(css);
    // Static imports are modulepreloaded, so the browser fetches them before
    // it can render. Dynamic imports are not, and are not counted.
    for (const imported of chunk.imports ?? []) visit(manifest[imported]);
  };
  visit(entry);
  return [...files];
}
