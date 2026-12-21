// @vitest-environment node
/**
 * The lint configuration, held to what D46 chose ESLint for.
 *
 * The accessibility rules are the reason this client lints with ESLint rather
 * than a faster tool, and eslint-plugin-jsx-a11y does not declare the ESLint
 * this project runs (D62). A plugin that stopped working would not fail a lint
 * run: it would simply report nothing, which looks the same as a clean file.
 * So this lints a file of known mistakes, and requires each of them reported.
 */
import { fileURLToPath } from "node:url";

import { ESLint } from "eslint";
import { describe, expect, it } from "vitest";

const WEB = fileURLToPath(new URL("../..", import.meta.url));
const FIXTURE = fileURLToPath(new URL("fixtures/a11y-mistakes.tsx", import.meta.url));

/** One rule per mistake in the fixture, in the order they appear there. */
const EXPECTED = [
  "jsx-a11y/alt-text",
  "jsx-a11y/click-events-have-key-events",
  "jsx-a11y/no-static-element-interactions",
  "jsx-a11y/anchor-is-valid",
  "jsx-a11y/label-has-associated-control",
];

describe("the accessibility rules", () => {
  it("report every mistake in the fixture", { timeout: 30_000 }, async () => {
    // ignore: false, because eslint.config.js keeps the fixture out of every
    // other lint run.
    const eslint = new ESLint({ cwd: WEB, ignore: false });
    const [result] = await eslint.lintFiles([FIXTURE]);
    const messages = result?.messages ?? [];

    // A file that could not be parsed reports one fatal message and no rules,
    // and would otherwise read as a plugin that found nothing.
    expect(messages.filter((message) => message.fatal)).toEqual([]);

    const reported = new Set(messages.map((message) => message.ruleId));
    for (const rule of EXPECTED) expect(reported).toContain(rule);
  });
});
