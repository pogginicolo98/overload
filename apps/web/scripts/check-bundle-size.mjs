/**
 * The bundle budget of D32, as a check rather than an intention.
 *
 * A number like this never gets worse in one step: it gets worse by thirty
 * kilobytes at a time, each one individually reasonable, until the application
 * is slow for reasons nobody can point at. This is the only thing that turns the
 * budget into a fact.
 *
 * What counts is what the browser must have before it can render: the entry
 * chunk, its stylesheet, and the chunks it imports statically — which is what
 * Vite writes into the manifest, so nothing here has to guess from file names.
 * Anything loaded on demand is deliberately not counted.
 */
import { readFile } from "node:fs/promises";
import { argv, exit } from "node:process";
import { gzipSync } from "node:zlib";

// D55 raised this from D32's 200 KB. It is insurance rather than a target: the
// number that matters is measured on a phone on gym wireless, and until then the
// figure to compare against is what the login page cost, which was 131 KB.
const LIMIT_BYTES = 300 * 1024;
const DIST = new URL("../dist/", import.meta.url);

/** gzip and not brotli: Caddy serves both, and gzip is the larger of the two,
 *  so measuring it is the stricter check rather than the flattering one. */
async function compressedSize(file) {
  return gzipSync(await readFile(new URL(file, DIST))).byteLength;
}

function initialFiles(manifest) {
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

const manifest = JSON.parse(
  await readFile(new URL(".vite/manifest.json", DIST), "utf8"),
);
const files = initialFiles(manifest);
const sizes = await Promise.all(files.map(compressedSize));
const total = sizes.reduce((sum, size) => sum + size, 0);

const kib = (bytes) => `${(bytes / 1024).toFixed(1)} KiB`;
for (const [index, file] of files.entries()) {
  console.log(`  ${kib(sizes[index]).padStart(10)}  ${file}`);
}
console.log(
  `  ${kib(total).padStart(10)}  total, against a budget of ${kib(LIMIT_BYTES)}`,
);

if (total > LIMIT_BYTES) {
  console.error(
    `\nThe initial load is ${kib(total - LIMIT_BYTES)} over the budget of D32.\n` +
      "Either something loads on demand instead, or a lighter dependency does " +
      "the job, or docs/decisions.md gets a new entry raising the ceiling with " +
      "its reason (D32, D55).\n" +
      "Moving the number is allowed. Moving it silently is not.",
  );
  exit(1);
}

if (argv.includes("--verbose")) console.log("\nWithin budget.");
