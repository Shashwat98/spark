import { describe, expect, it } from "vitest";

import { parseThemeChoice, resolveTheme } from "./theme";

describe("theme", () => {
  it.each([
    ["light", "light"],
    ["dark", "dark"],
    ["system", "system"],
    [null, "system"],
    ["sepia", "system"],
  ] as const)("parses %s as %s", (stored, choice) => {
    expect(parseThemeChoice(stored)).toBe(choice);
  });

  it.each([
    ["system", true, "dark"],
    ["system", false, "light"],
    ["light", true, "light"],
    ["dark", false, "dark"],
  ] as const)("resolves %s (system dark: %s) to %s", (choice, systemDark, theme) => {
    expect(resolveTheme(choice, systemDark)).toBe(theme);
  });
});
