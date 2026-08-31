/**
 * The palette is written down once, in assets/palette.json, because the icons
 * (tools/icons/generate.py) and the manifest (vite.config.ts) read it and
 * Tailwind cannot: `@theme` is CSS.
 *
 * So index.css mirrors it, and this compares the two. Without it the interface
 * and the application icon would drift apart by one hex digit, which is exactly
 * the kind of difference nobody notices and everybody sees.
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

/**
 * Read from disk, relative to where the test runner was started, which is this
 * application's own directory.
 *
 * Not `new URL(..., import.meta.url)`: under the runner that is an http URL,
 * because Vite serves the modules, and readFileSync refuses it. Not
 * `./index.css?raw` either: the runner is configured not to process CSS, so the
 * import resolves to nothing and the comparison silently passes against an empty
 * object — which it did, and reported as a failure only because the other side
 * was not empty.
 */
function read(relative: string): string {
  return readFileSync(join(process.cwd(), relative), "utf8");
}

const palette = JSON.parse(read("../../assets/palette.json")) as Record<string, string>;
const css = read("src/index.css");

function tokens(source: string): Record<string, string> {
  const found: Record<string, string> = {};
  for (const match of source.matchAll(/--color-([a-z-]+):\s*(#[0-9a-fA-F]{6})/g)) {
    const [, name, value] = match;
    if (name !== undefined && value !== undefined) found[name] = value.toLowerCase();
  }
  return found;
}

describe("the palette", () => {
  it("is the same in the stylesheet as in assets/palette.json", () => {
    const declared = tokens(css);
    const expected = Object.fromEntries(
      Object.entries(palette)
        .filter(([name]) => !name.startsWith("_"))
        .map(([name, value]) => [name, value.toLowerCase()]),
    );

    expect(declared).toEqual(expected);
  });
});
