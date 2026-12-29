// @vitest-environment node

import { expect, test } from "vitest";
import { readFileSync } from "node:fs";

import { contrast } from "./contrast";

const css = readFileSync(new URL("../src/tokens.css", import.meta.url), "utf8");

const tokenRows = [...css.matchAll(/\{([^}]+)\}/g)].map(([, block]) =>
  Object.fromEntries(
    [...block.matchAll(/--([\w-]+):\s*(#[\da-f]{6});/gi)].map(
      ([, name, color]) => [name, color],
    ),
  ),
);

const semanticColors = [
  "accent",
  "muted-accent",
  "critical",
  "high",
  "medium",
  "low",
  "info",
];
const themes = [
  { name: "dark", tokens: tokenRows[0] },
  { name: "light", tokens: { ...tokenRows[0], ...tokenRows[1] } },
];

test.each(themes)(
  "$name text, label-on-fill, and focus pairs meet AA",
  ({ tokens }) => {
    for (const token of ["primary", ...semanticColors]) {
      const label =
        token === "high" || token === "medium" ? "on-dark-fill" : "white";
      expect(
        contrast(tokens[label], tokens[`${token}-fill`]),
        `${label} / ${token}-fill`,
      ).toBeGreaterThanOrEqual(4.5);
    }
    for (const background of ["bg", "surface"]) {
      for (const foreground of [
        "text",
        ...semanticColors.map((token) => `${token}-text`),
      ]) {
        expect(
          contrast(tokens[foreground], tokens[background]),
          `${foreground} / ${background}`,
        ).toBeGreaterThanOrEqual(4.5);
      }
      expect(
        contrast(tokens["accent-text"], tokens[background]),
        `focus / ${background}`,
      ).toBeGreaterThanOrEqual(3);
    }
  },
);
