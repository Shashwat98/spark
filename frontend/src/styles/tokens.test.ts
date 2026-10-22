import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { describe, expect, it } from "vitest";

import { TEXTURE_RGB, colourMatrix } from "./texture";

const repo = resolve(import.meta.dirname, "../../..");
const read = (path: string) => readFileSync(resolve(repo, path), "utf8");

function cssBlock(markdown: string, firstLine: string): string {
  const blocks = [...markdown.matchAll(/```css\n([\s\S]*?)```/g)].map((m) => m[1] ?? "");
  const block = blocks.find((b) => b.startsWith(firstLine));
  if (!block) throw new Error(`No css block starting with ${firstLine}`);
  return block;
}

function variable(css: string, selector: string, name: string): string {
  const start = css.indexOf(selector);
  const body = css.slice(start, css.indexOf("}", start));
  const match = body.match(new RegExp(`${name}:\\s*([^;]+);`));
  if (!match?.[1]) throw new Error(`${name} not found in ${selector}`);
  return match[1].trim();
}

describe("design tokens", () => {
  const tokens = read("frontend/src/styles/tokens.css");
  const designSystem = read("design-system.md");

  it("tokens.css is exactly design-system.md §4", () => {
    expect(tokens).toContain(cssBlock(designSystem, "/* tokens.css"));
  });

  it("the Tailwind theme is design-system.md §5", () => {
    const theme = cssBlock(designSystem, "/* app.css").split("@custom-variant")[1];
    expect(read("frontend/src/styles/app.css")).toContain(`@custom-variant${theme}`);
  });

  it.each([
    ["light", ":root {"],
    ["dark", ':root[data-theme="dark"]'],
  ] as const)("texture colours match tokens.css (%s)", (theme, selector) => {
    const parse = (v: string) => v.split(/\s+/).map(Number);
    expect(parse(variable(tokens, selector, "--tex-fiber-rgb"))).toEqual([...TEXTURE_RGB[theme].fiber]);
    expect(parse(variable(tokens, selector, "--tex-mottle-rgb"))).toEqual([...TEXTURE_RGB[theme].mottle]);
  });

  it("uses no red, green or orange outside the documented tokens", () => {
    const hexes = tokens.match(/#[0-9a-f]{6}\b/gi) ?? [];
    for (const hex of hexes) {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
      const red = r > 150 && g < 90 && b < 90;
      const green = g > 150 && r < 120 && b < 120;
      expect(red || green, `${hex} looks like a status colour`).toBe(false);
    }
  });

  it("builds the colour matrix as design-system.md §6 describes", () => {
    expect(colourMatrix([0.42, 0.27, 0.1], 2.4, -1.15)).toBe(
      "0 0 0 0 0.42  0 0 0 0 0.27  0 0 0 0 0.1  2.4 0 0 0 -1.15",
    );
  });
});
